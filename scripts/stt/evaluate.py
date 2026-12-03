"""Measure what end users will actually get: accuracy AND speed on CPU.

Compares one or more models on the same test set and prints WER, CER and
real-time factor (RTF < 1.0 = faster than real time).

Run:
  python scripts/stt/evaluate.py --data data/stt/cv-ta/test --language ta \
      --models small models/ada-stt-small-ct2
  # fixed, seeded clip list (evals/*.txt, made by make_eval_lists.py) + 95% CI:
  python scripts/stt/evaluate.py --list evals/cv_test_1000.txt --language ta --models base

A set whose references are all empty (evals/nonspeech: silence, noise, hum) reports the
HALLUCINATION RATE instead: the share of clips where the model wrote anything at all.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from ada.text import normalize


def read_list(path: Path) -> tuple[Path, list[str]]:
    """evals/<name>.txt: first line '# data: <split folder>', then one file_name per line."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or not lines[0].startswith("# data:"):
        raise SystemExit(f"{path}: first line must be '# data: <split folder>'")
    data = Path(lines[0].split(":", 1)[1].strip())
    names = [ln.strip() for ln in lines[1:] if ln.strip() and not ln.startswith("#")]
    return data, names


def edit_counts(refs: list[str], preds: list[str], unit: str) -> list[tuple[int, int]]:
    """(errors, reference length) per clip after normalization, for bootstrap CIs."""
    import jiwer

    out = []
    for r, p in zip(refs, preds, strict=True):
        r, p = normalize(r), normalize(p)
        if not r:
            continue
        if unit == "char":
            m = jiwer.process_characters(r, p)
            n = len(r)
        else:
            m = jiwer.process_words(r, p)
            n = len(r.split())
        out.append((m.substitutions + m.deletions + m.insertions, n))
    return out


def sdi_rates(refs: list[str], preds: list[str], unit: str) -> dict[str, float]:
    """Substitution / deletion / insertion rates (% of reference units), pooled over clips.
    Insertions = text the model added (hallucination); deletions = speech it dropped."""
    import jiwer

    s = d = i = n = 0
    for r, p in zip(refs, preds, strict=True):
        r, p = normalize(r), normalize(p)
        if not r:
            continue
        m = jiwer.process_characters(r, p) if unit == "char" else jiwer.process_words(r, p)
        s, d, i = s + m.substitutions, d + m.deletions, i + m.insertions
        n += len(r) if unit == "char" else len(r.split())
    return {"sub": round(100 * s / n, 2), "del": round(100 * d / n, 2), "ins": round(100 * i / n, 2)}


def paired_bootstrap(a: list[tuple[int, int]], b: list[tuple[int, int]], n_boot: int = 1000,
                     seed: int = 0) -> dict[str, float]:
    """Model B minus model A on the SAME clips: error-rate difference (points) with a 95% interval
    and the share of resamples where B is better. An interval that crosses 0 = no real difference."""
    k = len(a)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        idx = [rng.randrange(k) for _ in range(k)]
        ea = sum(a[j][0] for j in idx)
        eb = sum(b[j][0] for j in idx)
        n = sum(a[j][1] for j in idx)
        diffs.append(100 * (eb - ea) / n if n else 0.0)
    diffs.sort()
    total = sum(n for _, n in a)
    return {"diff": round(100 * (sum(e for e, _ in b) - sum(e for e, _ in a)) / total, 2),
            "ci": [round(diffs[int(0.025 * n_boot)], 2), round(diffs[int(0.975 * n_boot) - 1], 2)],
            "p_better": round(sum(x < 0 for x in diffs) / n_boot, 3)}


def per_speaker(rows: list[dict], refs: list[str], preds: list[str]) -> dict[str, float]:
    """CER spread over speakers (median and worst-10% speaker), and by gender when the file name
    carries it (Kathbath: <id>-<speaker>-f.flac)."""
    by_spk: dict[str, list[tuple[int, int]]] = {}
    by_gender: dict[str, list[tuple[int, int]]] = {}
    counts = edit_counts(refs, preds, "char")
    kept = [r for r, ref in zip(rows, refs, strict=True) if normalize(ref)]
    for r, c in zip(kept, counts, strict=True):
        if r.get("speaker"):
            by_spk.setdefault(r["speaker"], []).append(c)
        stem = Path(r["file_name"]).stem
        if stem[-2:] in ("-f", "-m"):
            by_gender.setdefault(stem[-1], []).append(c)
    out: dict[str, float] = {}
    if len(by_spk) >= 5:
        rates = sorted(100 * sum(e for e, _ in v) / sum(n for _, n in v) for v in by_spk.values())
        out.update(spk_n=len(rates), spk_median=round(rates[len(rates) // 2], 2),
                   spk_p90=round(rates[int(0.9 * (len(rates) - 1))], 2), spk_max=round(rates[-1], 2))
    for g, v in sorted(by_gender.items()):
        out[f"cer_{g}"] = round(100 * sum(e for e, _ in v) / sum(n for _, n in v), 2)
    return out


def rate_with_ci(counts: list[tuple[int, int]], n_boot: int = 1000,
                 seed: int = 0) -> tuple[float, float, float]:
    """Corpus error rate (%) and a 95% bootstrap interval over clips."""
    if not counts:
        return float("nan"), float("nan"), float("nan")
    err = sum(e for e, _ in counts)
    tot = sum(n for _, n in counts)
    if n_boot <= 0:
        return 100 * err / tot, float("nan"), float("nan")
    rng = random.Random(seed)
    k = len(counts)
    boots = []
    for _ in range(n_boot):
        e = n = 0
        for _ in range(k):
            ce, cn = counts[rng.randrange(k)]
            e += ce
            n += cn
        boots.append(100 * e / n if n else 0.0)
    boots.sort()
    return 100 * err / tot, boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot) - 1]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, help="a split folder with metadata.csv")
    p.add_argument("--list", type=Path, help="evals/<name>.txt fixed clip list (instead of --data)")
    p.add_argument("--models", required=True, nargs="+", help="Whisper sizes, HF ids or CT2 folders")
    p.add_argument("--language", default=None, help="language code, e.g. ta, hi, en")
    p.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    p.add_argument("--limit", type=int, default=None,
                   help="max clips (first N rows; prefer a fixed --list)")
    p.add_argument("--beam-size", type=int, default=5)
    p.add_argument("--exclude-digits", action="store_true",
                   help="skip clips whose reference contains digits (models trained on "
                        "number-as-words data are otherwise penalised for a style difference)")
    p.add_argument("--digits-to-words", action="store_true",
                   help="Tamil: spell reference numbers out as spoken-style Tamil words before "
                        "scoring (fair for a model trained on number-as-words labels)")
    p.add_argument("--compute-type", default=None,
                   help="CTranslate2 compute type (default int8 on cpu, float16 on cuda); "
                        "float32 on cpu measures the int8 quantization loss")
    p.add_argument("--save-dir", type=Path, default=None,
                   help="write each model's transcripts here as <model>.csv, for error analysis")
    p.add_argument("--json-out", type=Path, default=None, help="append one JSON line per model")
    p.add_argument("--degrade", default=None, choices=["telephone", "noise10", "telephone_noise"],
                   help="score under a simulated condition: phone line (8 kHz, mu-law), 10 dB noise, both")
    p.add_argument("--no-ci", action="store_true", help="skip bootstrap intervals")
    p.add_argument("--no-vad", action="store_true",
                   help="decode everything (VAD off): the raw model, e.g. for hallucination tests")
    args = p.parse_args()
    if bool(args.data) == bool(args.list):
        raise SystemExit("Give exactly one of --data or --list.")

    from ada.stt.baselines import load_model

    data = args.data
    names = None
    if args.list:
        data, names = read_list(args.list)
    with open(data / "metadata.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if names is not None:
        by_name = {r["file_name"]: r for r in rows}
        missing = [n for n in names if n not in by_name]
        if missing:
            raise SystemExit(f"{len(missing)} listed clips not in {data}, e.g. {missing[:3]}")
        rows = [by_name[n] for n in names]
    if args.exclude_digits:
        rows = [r for r in rows if not any(ch.isdigit() for ch in r["transcription"])]
    if args.limit:
        rows = rows[: args.limit]
    refs = [r["transcription"] for r in rows]
    if args.digits_to_words:
        if args.language != "ta":
            raise SystemExit("--digits-to-words is Tamil only (use --language ta)")
        from ada.tamil_numbers import digits_to_words

        refs = [digits_to_words(t) for t in refs]
    nonspeech = all(not normalize(t) for t in refs)
    label = (str(args.list or data) + (f" [{args.degrade}]" if args.degrade else "")
             + (" [digits-as-words]" if args.digits_to_words else ""))
    if args.degrade:
        from faster_whisper import decode_audio

        from ada.stt.augment import degrade
    print(f"Evaluating on {len(rows)} clips from {label} ({args.device})"
          + ("  [non-speech: hallucination rate]" if nonspeech else "") + "\n")

    compute_type = args.compute_type or ("int8" if args.device == "cpu" else "float16")
    if nonspeech:
        print(f"{'model':45} {'halluc %':>9} {'RTF':>6}")
    else:
        print(f"{'model':45} {'WER %':>7} {'CER %':>7} {'CER 95% CI':>15} {'RTF':>6}")
    first_counts, first_name = None, ""
    for name in args.models:
        model = load_model(name, args.device, compute_type)
        preds, audio_s, elapsed_s = [], 0.0, 0.0
        for r in rows:
            audio = str(data / r["file_name"])
            if args.degrade:
                # Same seeded degradation for every model, so the paired comparison stays fair.
                audio = degrade(decode_audio(audio, sampling_rate=16_000), args.degrade,
                                seed=zlib.crc32(r["file_name"].encode()))
            res = model.transcribe(
                audio, language=args.language, beam_size=args.beam_size,
                vad_filter=not args.no_vad,
            )
            preds.append(res.text)
            audio_s += res.audio_seconds
            elapsed_s += res.elapsed_seconds
        rtf = elapsed_s / audio_s if audio_s else float("nan")
        result = {"set": label, "model": name, "clips": len(rows), "rtf": round(rtf, 3),
                  "vad": not args.no_vad}
        if nonspeech:
            rate = 100 * sum(bool(normalize(pr)) for pr in preds) / max(1, len(preds))
            result["hallucination_pct"] = round(rate, 2)
            print(f"{name:45} {rate:9.2f} {rtf:6.2f}", flush=True)
        else:
            w = rate_with_ci(edit_counts(refs, preds, "word"), n_boot=0 if args.no_ci else 1000)
            char_counts = edit_counts(refs, preds, "char")
            c = rate_with_ci(char_counts, n_boot=0 if args.no_ci else 1000)
            ci = "" if args.no_ci else f"{c[1]:6.2f}-{c[2]:6.2f}"
            result.update(wer=round(w[0], 2), cer=round(c[0], 2))
            if not args.no_ci:
                result.update(cer_ci=[round(c[1], 2), round(c[2], 2)])
            result["cer_sdi"] = sdi_rates(refs, preds, "char")
            result["wer_sdi"] = sdi_rates(refs, preds, "word")
            result.update(per_speaker(rows, refs, preds))
            print(f"{name:45} {w[0]:7.2f} {c[0]:7.2f} {ci:>15} {rtf:6.2f}", flush=True)
            sdi = result["cer_sdi"]
            print(f"{'':45} CER sub {sdi['sub']} / del {sdi['del']} / ins {sdi['ins']}"
                  + (f"   speakers: median {result['spk_median']} p90 {result['spk_p90']}"
                     if "spk_median" in result else "")
                  + "".join(f"  {k} {v}" for k, v in result.items() if k in ("cer_f", "cer_m")),
                  flush=True)
            if first_counts is None:
                first_counts, first_name = char_counts, name
            else:  # same clips, so a paired test is fair: is this model really different from the first?
                pb = paired_bootstrap(first_counts, char_counts)
                result["vs_first"] = {"model": first_name, **pb}
                print(f"{'':45} vs {first_name}: CER {pb['diff']:+.2f} points "
                      f"[{pb['ci'][0]:+.2f}, {pb['ci'][1]:+.2f}], better in {100 * pb['p_better']:.0f}% "
                      "of resamples" + ("  (no real difference)" if pb["ci"][0] <= 0 <= pb["ci"][1] else ""),
                      flush=True)
        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            with open(args.json_out, "a", encoding="utf-8") as f:
                f.write(json.dumps(result, ensure_ascii=False) + "\n")
        if args.save_dir:
            args.save_dir.mkdir(parents=True, exist_ok=True)
            safe = name.strip("/\\").replace("/", "__").replace("\\", "__").replace(":", "")
            with open(args.save_dir / f"{safe}.csv", "w", newline="", encoding="utf-8") as f:
                w_ = csv.writer(f)
                w_.writerow(["file_name", "reference", "prediction"])
                w_.writerows((r["file_name"], ref, pred) for r, ref, pred in zip(rows, refs, preds))


if __name__ == "__main__":
    main()
