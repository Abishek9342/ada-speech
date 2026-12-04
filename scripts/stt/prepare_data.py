"""Turn a speech dataset into the simple layout every ADA-STT script reads.

Output layout (Hugging Face "audiofolder"):

    data/stt/<name>/
        train/metadata.csv   + audio files
        dev/metadata.csv     + audio files   (only when the source has one, e.g. Common Voice)
        test/metadata.csv    + audio files

metadata.csv columns: file_name, transcription, duration (seconds), speaker
Run scripts/stt/audit_data.py on the output before training.

Supported inputs:
  --format commonvoice : an extracted Mozilla Common Voice language folder
                         (contains clips/ and train.tsv, test.tsv, ...)
  --format fleurs      : a Google FLEURS language folder, e.g. data/ta_in/
                         (contains train/dev/test .tsv and audio/<split>/*.wav;
                         splits whose files are missing are skipped)
  --format mile        : IISc-MILE ASR corpus (Tamil OpenSLR 127, Kannada 126): a folder containing
                         train/ and test/, each with audio_files/*.wav and
                         trans_files/*.txt (same base names). The official test reuses
                         train speakers, so it goes to test-known/; --holdout-speakers
                         unseen train speakers become dev/ and test/.
  --format kathbath    : AI4Bharat Kathbath language folder from Hugging Face, e.g.
                         .../Kathbath/tamil (train-*.parquet, valid-*.parquet; FLAC inside).
                         dev/ and test/ = held-out train speakers (unseen voices);
                         official valid (seen speakers) goes to test-known/.
  --format indicvoices : AI4Bharat IndicVoices language folder from Hugging Face, e.g.
                         .../IndicVoices/telugu (same parquet layout and hold-out as kathbath;
                         valid goes to test-known/ if its speakers are in train, else test-valid/;
                         clips whose transcript has a <tag> such as <unintelligible> are dropped)
  --format svarah      : AI4Bharat Svarah (Indian-accented English, Hugging Face parquet,
                         data/test-*.parquet; 16 kHz WAV inside). TEST-ONLY: everything goes to
                         test/. It has no speaker column, so the speaker id is built from each
                         clip's speaker metadata (115 distinct of the 117 published speakers);
                         per-speaker metadata (native language, state, ...) goes to speakers.csv.
  --format csv         : your own data, a CSV with columns `path,text`
                         and optionally `speaker` (paths relative to the CSV);
                         split into train/test here, keeping each speaker in one split

Examples:
  python scripts/stt/prepare_data.py --format commonvoice --src D:/cv/ta --out data/stt/cv-ta
  python scripts/stt/prepare_data.py --format fleurs --src data/fleurs/data/ta_in --out data/stt/fleurs-ta
  python scripts/stt/prepare_data.py --format mile --src D:/raw/mile_tamil_asr_corpus --out data/stt/mile-ta
  python scripts/stt/prepare_data.py --format csv --src D:/my_audio/labels.csv --out data/stt/mine
"""

from __future__ import annotations

import argparse
import csv
import random
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

Row = tuple[Path, str, str]  # (audio path, transcript, speaker id or "")


def _duration(path: Path) -> str:
    """Seconds, read from the file header only (fast). Empty if unreadable."""
    try:
        import soundfile

        return f"{soundfile.info(str(path)).duration:.2f}"
    except (ImportError, RuntimeError, OSError):  # missing lib, unreadable or unsupported file
        return ""


def _to_flac16k(src: Path, dst: Path) -> str:
    """Decode any audio (e.g. 48 kHz mp3), resample to 16 kHz mono, write 16-bit FLAC.

    Done once at prep time so training doesn't decode and resample mp3 for every batch
    (that kept the GPU idle about half the time on Day 1). Returns "" or an error message.
    """
    try:
        import av
        import numpy as np
        import soundfile as sf

        chunks = []
        with av.open(str(src)) as container:
            resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
            for frame in container.decode(audio=0):
                chunks.extend(f.to_ndarray() for f in resampler.resample(frame))
            chunks.extend(f.to_ndarray() for f in resampler.resample(None))
        if not chunks:
            return f"{src.name}: no audio"
        tmp = dst.with_suffix(".tmp.flac")
        sf.write(str(tmp), np.concatenate(chunks, axis=1).reshape(-1), 16000, format="FLAC",
                 subtype="PCM_16")
        tmp.replace(dst)
        return ""
    except Exception as e:  # noqa: BLE001 - reported and the clip is skipped
        return f"{src.name}: {e}"


class _Serial:
    """Stand-in for ProcessPoolExecutor when workers <= 1 (tests, debugging)."""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def map(self, fn, *iterables, chunksize=1):
        return map(fn, *iterables)


def convert_rows_to_flac(rows: list[Row], out_dir: Path, workers: int = 6) -> list[Row]:
    """Convert every non-FLAC clip into out_dir as 16 kHz FLAC (in parallel); rows then point there."""
    from concurrent.futures import ProcessPoolExecutor

    out_dir.mkdir(parents=True, exist_ok=True)
    todo = [(src, out_dir / (src.stem + ".flac")) for src, _, _ in rows
            if src.suffix.lower() != ".flac" and src.exists()]
    todo = [(s, d) for s, d in todo if not d.exists()]
    errors = []
    if todo:
        with ProcessPoolExecutor(max_workers=workers) if workers > 1 else _Serial() as pool:
            for n, err in enumerate(pool.map(_to_flac16k, *zip(*todo), chunksize=64), 1):
                if err:
                    errors.append(err)
                if n % 5000 == 0:
                    print(f"  converted {n}/{len(todo)}", flush=True)
    if errors:
        print(f"  {len(errors)} clips failed to convert (skipped), e.g. {errors[:3]}")
    out = []
    for src, text, spk in rows:
        dst = src if src.suffix.lower() == ".flac" else out_dir / (src.stem + ".flac")
        out.append((dst, text, spk))
    return out


def clean_labels(rows: list[Row], punctuation: str) -> list[Row]:
    """Invisible characters out, one 'sri' spelling; punctuation 'none' strips it all."""
    from ada.text import clean_text, strip_punctuation

    out = []
    for path, text, spk in rows:
        text = clean_text(text)
        if punctuation == "none":
            text = strip_punctuation(text)
        out.append((path, text, spk))
    return out


def _write_split(rows: list[Row], out_dir: Path, max_rows: int | None) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    if max_rows:
        rows = rows[:max_rows]
    written = 0
    with open(out_dir / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["file_name", "transcription", "duration", "speaker"])
        for src, text, speaker in rows:
            text = " ".join(text.split())
            if not src.exists() or not text:
                continue
            dst = out_dir / src.name
            if not dst.exists():
                shutil.copy2(src, dst)
            writer.writerow([src.name, text, _duration(dst), speaker])
            written += 1
    return written


def _read_tsv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def from_commonvoice(src: Path) -> dict[str, list[Row]]:
    clips = src / "clips"
    splits = {}
    # dev is kept as its own split: train.py validates on it, so test is only used at the end.
    for split, tsv in (("train", "train.tsv"), ("dev", "dev.tsv"), ("test", "test.tsv")):
        if split == "dev" and not (src / tsv).exists():
            continue
        rows = _read_tsv(src / tsv)
        splits[split] = [(clips / r["path"], r["sentence"], r.get("client_id", "")) for r in rows]
    return splits


def _cv_gender(g: str) -> str:
    g = (g or "").lower()
    return "female" if g.startswith("female") else "male" if g.startswith("male") else ""


def _commonvoice_accent_splits(src: Path, want: str, max_per_speaker: int) -> dict[str, list[Row]]:
    """An accent subset shipped as train/dev/test.tsv (Mozilla Data Collective's curated accent sets,
    e.g. CV 26.0 South Asian English): Mozilla's splits are speaker-disjoint, so they are kept (checked
    here). Most speakers there have only a few clips, so holding out by median count would leave a tiny test."""
    splits: dict[str, list[Row]] = {}
    per_spk: dict[str, int] = {}
    for split in ("train", "dev", "test"):
        if not (src / f"{split}.tsv").exists():
            continue
        for r in _read_tsv(src / f"{split}.tsv"):
            if want not in (r.get("accents") or "").lower():
                continue
            s = f"cv_{r['client_id'][:16]}"
            if split == "train" and max_per_speaker:
                per_spk[s] = per_spk.get(s, 0) + 1
                if per_spk[s] > max_per_speaker:
                    continue
            splits.setdefault(split, []).append((src / "clips" / r["path"], r["sentence"].lower(), s))
    spk = {k: {r[2] for r in v} for k, v in splits.items()}
    shared = (spk.get("train", set()) & (spk.get("dev", set()) | spk.get("test", set()))) | (
        spk.get("dev", set()) & spk.get("test", set()))
    if shared:
        raise SystemExit(f"Common Voice splits share {len(shared)} speakers: not usable as unseen-speaker tests.")
    print("  official speaker-disjoint splits: " + ", ".join(f"{k} {len(v)} clips / {len(spk[k])} speakers"
                                                           for k, v in splits.items()))
    return splits


def from_commonvoice_accent(src: Path, accent: str, holdout_speakers: int = 16,
                            max_per_speaker: int = 0) -> dict[str, list[Row]]:
    """Common Voice, one accent group only (e.g. English 'India and South Asia').

    Reads validated.tsv (every validated clip, far more than train.tsv) and keeps rows whose
    `accents` field contains `accent` (case-insensitive). Mozilla's own dev/test are not used:
    `holdout_speakers` speakers of known gender (closest to the median clip count, genders
    alternating) become unseen-speaker dev/ and test/, as for Kathbath. `max_per_speaker` caps
    train clips per speaker (a few CV speakers record thousands of clips); 0 = no cap.
    Labels are lowercased to match the LibriSpeech English already in training.
    """
    clips = src / "clips"
    want = accent.lower()
    if not (src / "validated.tsv").exists() and (src / "train.tsv").exists():
        return _commonvoice_accent_splits(src, want, max_per_speaker)
    rows = [r for r in _read_tsv(src / "validated.tsv") if want in (r.get("accents") or "").lower()]
    if not rows:
        raise SystemExit(f"No validated.tsv rows with accent containing {accent!r} under {src}.")
    spk: dict[str, list] = {}
    for r in rows:
        s = spk.setdefault(f"cv_{r['client_id'][:16]}", [0, _cv_gender(r.get("gender", ""))])
        s[0] += 1
    no_gender = {s for s, (_, g) in spk.items() if not g}
    held = pick_holdout({s: (c, g) for s, (c, g) in spk.items()}, no_gender, holdout_speakers)
    split_of = dev_test_split(held)
    print(f"  {len(rows)} clips, {len(spk)} speakers with accent {accent!r}; holding out "
          + ", ".join(f"{s}({spk[s][1][:1]},{spk[s][0]})" for s in held))
    splits: dict[str, list[Row]] = {}
    per_spk: dict[str, int] = {}
    for r in rows:
        s = f"cv_{r['client_id'][:16]}"
        split = split_of.get(s, "train")
        if split == "train" and max_per_speaker:
            per_spk[s] = per_spk.get(s, 0) + 1
            if per_spk[s] > max_per_speaker:
                continue
        splits.setdefault(split, []).append((clips / r["path"], r["sentence"].lower(), s))
    return splits


# FLEURS .tsv files have no header. Columns:
# id, file_name, raw_transcription, transcription, characters, num_samples, gender
FLEURS_COLUMNS = ["id", "file_name", "raw_transcription", "transcription", "characters",
                  "num_samples", "gender"]


def from_fleurs(src: Path) -> dict[str, list[Row]]:
    """FLEURS gives no speaker ids, so the speaker column stays empty.

    `raw_transcription` (with punctuation and casing) is used; ADA's normalizer
    removes punctuation before scoring, so results match the plain version.
    """
    splits: dict[str, list[Row]] = {}
    for split in ("train", "test"):
        tsv, audio_dir = src / f"{split}.tsv", src / "audio" / split
        if not tsv.exists() or not audio_dir.exists():
            continue
        with open(tsv, encoding="utf-8") as f:
            rows = csv.DictReader(f, fieldnames=FLEURS_COLUMNS, delimiter="\t",
                                  quoting=csv.QUOTE_NONE)
            splits[split] = [(audio_dir / r["file_name"], r["raw_transcription"], "") for r in rows]
    if not splits:
        raise SystemExit(f"No FLEURS split found in {src} (need <split>.tsv and audio/<split>/).")
    return splits


def _find_split_dir(root: Path, split: str) -> Path | None:
    """The archive may wrap the splits in an extra folder; search a few levels down."""
    for candidate in [root / split, *sorted(root.glob(f"*/{split}")), *sorted(root.glob(f"*/*/{split}"))]:
        if (candidate / "audio_files").is_dir() and (candidate / "trans_files").is_dir():
            return candidate
    return None


def _mile_speaker(stem: str) -> str:
    """Speaker id from an IISc-MILE file name.

    Tamil (OpenSLR 127): <SOURCE>_<SPEAKER>_<UTTERANCE>, e.g. MILE_0000252_0000170.
    Kannada (OpenSLR 126): MILE_<NN>_SP_<SPEAKER>_UTT_<UTTERANCE>, e.g. MILE_03_SP_0002_UTT_0000;
    everything before _UTT_ is the speaker (taking the first two parts would make one speaker).
    """
    if "_UTT_" in stem:
        return stem.split("_UTT_")[0]
    parts = stem.split("_")
    return "_".join(parts[:2]) if len(parts) >= 3 else ""


def dev_test_split(held: list[str]) -> dict[str, str]:
    """Assign held-out speakers to dev/test in PAIRS: d, d, t, t, d, d, ...

    `held` alternates genders (F, M, F, M, ...) for Kathbath, so `i % 2` put every female
    speaker in dev and every male in test. Pairs give both splits both genders.
    """
    return {s: ("dev" if (i // 2) % 2 == 0 else "test") for i, s in enumerate(held)}


def from_mile(src: Path, holdout_speakers: int = 16) -> dict[str, list[Row]]:
    """IISc-MILE train/ and test/ folders.

    The published test set reuses train speakers (all 430 test speakers are in train), so it
    cannot measure new voices. Like Kathbath: it is kept as test-known/, and `holdout_speakers`
    train speakers who never appear in the official test (closest to the median clip count)
    are moved out and alternated into dev/ and test/.
    """
    import statistics

    splits: dict[str, list[Row]] = {}
    for split in ("train", "test"):
        folder = _find_split_dir(src, split)
        if folder is None:
            continue
        rows: list[Row] = []
        for wav in sorted((folder / "audio_files").glob("*.wav")):
            txt = folder / "trans_files" / f"{wav.stem}.txt"
            if txt.exists():
                rows.append((wav, txt.read_text(encoding="utf-8").strip(), _mile_speaker(wav.stem)))
        splits[split] = rows
    if not splits:
        raise SystemExit(f"No train/ or test/ with audio_files/ and trans_files/ under {src}.")
    if holdout_speakers <= 0 or "train" not in splits:
        return splits
    official_test = splits.pop("test", [])
    known = {r[2] for r in official_test}
    if official_test:
        splits["test-known"] = official_test
    counts: dict[str, int] = {}
    for r in splits["train"]:
        if r[2]:
            counts[r[2]] = counts.get(r[2], 0) + 1
    candidates = [s for s in counts if s not in known]
    if not candidates:
        return splits
    median = statistics.median(counts[s] for s in candidates)
    held = sorted(candidates, key=lambda s: (abs(counts[s] - median), s))[:holdout_speakers]
    split_of = dev_test_split(held)
    print(f"  holding out {len(held)} speakers: " + ", ".join(f"{s}({counts[s]})" for s in held))
    train: list[Row] = []
    for r in splits["train"]:
        dest = split_of.get(r[2])
        (splits.setdefault(dest, []) if dest else train).append(r)
    splits["train"] = train
    return splits


def pick_holdout(train_spk: dict[str, tuple[int, str]], excluded: set[str], n: int) -> list[str]:
    """Train speakers to move out into dev/test: closest to the median clip count, genders
    alternating, never one of `excluded` (e.g. the official valid speakers).

    At most half of a gender's eligible speakers are held out, so train keeps that gender's
    voices (Kathbath Kannada has only 6 eligible women holding 20k of 67k train clips; taking all
    6 moved 38% of train into dev/test). Freed slots go to the other gender.
    """
    import statistics

    if n <= 0 or not train_spk:
        return []
    median = statistics.median(c for c, _ in train_spk.values())
    candidates = sorted((s for s in train_spk if s not in excluded),
                        key=lambda s: (abs(train_spk[s][0] - median), s))
    by_gender: dict[str, list[str]] = {}
    for s in candidates:
        by_gender.setdefault(train_spk[s][1], []).append(s)
    held: list[str] = []
    queues = [by_gender[g][: len(by_gender[g]) // 2] for g in sorted(by_gender)]
    while len(held) < n and any(queues):
        for q in queues:
            if q and len(held) < n:
                held.append(q.pop(0))
    return held


def from_kathbath(src: Path, out: Path, holdout_speakers: int = 16,
                  holdout_from_valid: bool = False) -> dict[str, list[Row]]:
    """AI4Bharat Kathbath (Hugging Face parquet): train-*.parquet and valid-*.parquet.

    Audio is stored inside the parquet as FLAC bytes; it is written straight into
    <out>/<split>/ (so _write_split finds it there and does not copy it again).
    Kathbath's official valid set reuses speakers from its train set, so it cannot measure
    new voices. Instead, `holdout_speakers` train speakers are moved out (those closest to the
    median clip count, alternating gender, never one of the valid speakers) and alternated into
    dev/ and test/. The official valid set is kept as test-known/ (seen speakers, report as such).

    `holdout_from_valid`: valid speakers may be held out too, and their valid clips then go to
    the same dev/test split as their train clips (they are unseen once out of train). Needed for
    Malayalam: 16 of its 17 train speakers are in valid, so nobody else is eligible.
    """
    import pyarrow.parquet as pq

    def speakers_of(pattern: str) -> dict[str, tuple[int, str]]:
        """speaker -> (clip count, gender), from two small columns only (no audio read)."""
        stats: dict[str, list] = {}
        for p in sorted(src.glob(pattern)):
            t = pq.read_table(p, columns=["speaker_id", "gender"])
            for spk, g in zip(t.column("speaker_id").to_pylist(), t.column("gender").to_pylist()):
                s = stats.setdefault(f"kb_{spk}", [0, g or ""])
                s[0] += 1
        return {k: (v[0], v[1]) for k, v in stats.items()}

    seen_names: set[str] = set()

    def read(pattern: str, split_of) -> dict[str, list[Row]]:
        rows: dict[str, list[Row]] = {}
        files = sorted(src.glob(pattern))
        for n, path in enumerate(files, 1):
            print(f"  {path.name} ({n}/{len(files)})", flush=True)
            pf = pq.ParquetFile(path)
            for batch in pf.iter_batches(batch_size=256):
                for r in batch.to_pylist():
                    speaker = f"kb_{r['speaker_id']}"
                    split = split_of(speaker)
                    audio = r["audio_filepath"]
                    name = Path(audio.get("path") or r["fname"]).with_suffix(".flac").name
                    if name in seen_names:  # would silently pair this text with another clip's audio
                        raise SystemExit(f"Kathbath: file name {name} appears twice ({path.name}).")
                    seen_names.add(name)
                    dst = out / split / name
                    if not dst.exists():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        dst.write_bytes(audio["bytes"])
                    rows.setdefault(split, []).append((dst, r["text"], speaker))
        return rows

    if not list(src.glob("train-*.parquet")):
        raise SystemExit(f"No train-*.parquet in {src} (point --src at the language folder, e.g. 'tamil' or 'kannada').")
    train_spk = speakers_of("train-*.parquet")
    valid_spk = set(speakers_of("valid-*.parquet"))
    held = pick_holdout(train_spk, set() if holdout_from_valid else valid_spk, holdout_speakers)
    split_of_held = dev_test_split(held)
    print(f"  holding out {len(held)} speakers: "
          + ", ".join(f"{s}({train_spk[s][1][:1]},{train_spk[s][0]})" for s in held))

    splits = read("train-*.parquet", lambda spk: split_of_held.get(spk, "train"))
    valid = read("valid-*.parquet", lambda spk: split_of_held.get(spk, "test-known"))
    for split, rows in valid.items():
        splits.setdefault(split, []).extend(rows)
    return splits


SVARAH_META = ["gender", "age-group", "primary_language", "native_place_state",
               "native_place_district", "highest_qualification", "job_category", "occupation_domain"]


def from_librispeech(src: Path) -> dict[str, list[Row]]:
    """OpenSLR 12 LibriSpeech (CC BY 4.0), e.g. train-clean-100: <spk>/<chapter>/<spk>-<ch>-<n>.flac
    plus <spk>-<ch>.trans.txt ('<id> UPPER CASE TEXT'). Train only (an English anchor for a mixed
    model; English is scored on Svarah and FLEURS en). Labels are lowercased."""
    rows: list[Row] = []
    for trans in sorted(src.rglob("*.trans.txt")):
        for line in trans.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            utt, _, text = line.partition(" ")
            rows.append((trans.parent / f"{utt}.flac", text.lower(), f"ls_{utt.split('-')[0]}"))
    if not rows:
        raise SystemExit(f"No *.trans.txt under {src}.")
    return {"train": rows}


def from_svarah(src: Path, out: Path) -> dict[str, list[Row]]:
    """AI4Bharat Svarah (parquet, test only). Never train on it: everything goes to test/.

    There is no speaker id column (file-name prefixes are per recording session, ~2,900 of them),
    but every clip carries its speaker's metadata. Speaker = sv_<native language>_<hash of all
    metadata fields>; this gives 115 speakers for the published 117 (two metadata twins merge).
    The metadata of each speaker is written to <out>/speakers.csv (outside the split folder).
    """
    import hashlib

    import pyarrow.parquet as pq

    files = sorted(src.glob("test-*.parquet")) or sorted(src.glob("data/test-*.parquet"))
    if not files:
        raise SystemExit(f"No test-*.parquet in {src} or {src / 'data'}.")
    rows: list[Row] = []
    speakers: dict[str, dict[str, str]] = {}
    seen: set[str] = set()
    for n, path in enumerate(files, 1):
        print(f"  {path.name} ({n}/{len(files)})", flush=True)
        for batch in pq.ParquetFile(path).iter_batches(batch_size=256):
            for r in batch.to_pylist():
                meta = {k: (r.get(k) or "").strip() for k in SVARAH_META}
                key = hashlib.sha1("|".join(meta.values()).encode("utf-8")).hexdigest()[:8]
                lang = (meta["primary_language"] or "unknown").lower().replace(" ", "")
                speaker = f"sv_{lang}_{key}"
                speakers.setdefault(speaker, meta)
                audio = r["audio_filepath"]
                name = Path(audio["path"]).name
                if name in seen:
                    raise SystemExit(f"Svarah: file name {name} appears twice ({path.name}).")
                seen.add(name)
                dst = out / "test" / name
                if not dst.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(audio["bytes"])
                rows.append((dst, r["text"], speaker))
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "speakers.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["speaker", *SVARAH_META])
        for spk in sorted(speakers):
            w.writerow([spk, *speakers[spk].values()])
    print(f"  {len(rows)} clips, {len(speakers)} speakers (metadata in {out / 'speakers.csv'})")
    return {"test": rows}


IV_TAG = re.compile(r"<[^>]*>|\[[^\]]*\]")


def from_indicvoices(src: Path, out: Path, holdout_speakers: int = 16,
                     text_field: str = "normalized", delete_src: bool = False) -> dict[str, list[Row]]:
    """AI4Bharat IndicVoices (Hugging Face parquet): <language>/train-*.parquet and valid-*.parquet.

    Same layout and hold-out rule as Kathbath (FLAC bytes written straight into <out>/<split>/,
    `holdout_speakers` train speakers picked by pick_holdout() and paired into dev/ and test/).
    The official valid set is checked against train speakers: if any valid speaker also speaks
    in train it goes to test-known/ (seen voices; Telugu: yes), otherwise to test-valid/ (unseen).

    Transcripts: `normalized` (the dataset's `text` column, standard spelling) or `verbatim`
    (spelling as pronounced, e.g. dialect forms). The sanitised columns have no noise markers
    except `<unintelligible>` (and any other <...> / [...] tag): those clips are dropped from
    EVERY split, because their reference is incomplete by definition (a model cannot be scored
    against words nobody could hear). Clips with empty text are dropped too.

    `delete_src`: delete each parquet once all its clips are written to <out> (raw + prepared copy
    do not fit on disk at once; Malayalam is 41 GB). A crashed run then needs the missing parquet
    files downloaded again (snapshot_download only fetches what is missing).
    """
    import pyarrow.parquet as pq

    column = {"normalized": "text", "verbatim": "verbatim"}[text_field]

    def speakers_of(pattern: str) -> dict[str, tuple[int, str]]:
        stats: dict[str, list] = {}
        for p in sorted(src.glob(pattern)):
            t = pq.read_table(p, columns=["speaker_id", "gender"])
            for spk, g in zip(t.column("speaker_id").to_pylist(), t.column("gender").to_pylist()):
                s = stats.setdefault(f"iv_{spk}", [0, g or ""])
                s[0] += 1
        return {k: (v[0], v[1]) for k, v in stats.items()}

    seen_names: set[str] = set()
    dropped = {"tag": 0, "empty": 0}

    def read(pattern: str, split_of) -> dict[str, list[Row]]:
        rows: dict[str, list[Row]] = {}
        files = sorted(src.glob(pattern))
        for n, path in enumerate(files, 1):
            print(f"  {path.name} ({n}/{len(files)})", flush=True)
            for batch in pq.ParquetFile(path).iter_batches(batch_size=256):
                for r in batch.to_pylist():
                    text = (r[column] or "").strip()
                    if IV_TAG.search(text):
                        dropped["tag"] += 1
                        continue
                    if not text:
                        dropped["empty"] += 1
                        continue
                    speaker = f"iv_{r['speaker_id']}"
                    split = split_of(speaker)
                    name = Path(r["audio_filepath"].get("path") or "").name
                    if not name:
                        raise SystemExit(f"IndicVoices: a clip in {path.name} has no audio file name.")
                    name = Path(name).with_suffix(".flac").name
                    if name in seen_names:
                        raise SystemExit(f"IndicVoices: file name {name} appears twice ({path.name}).")
                    seen_names.add(name)
                    dst = out / split / name
                    if not dst.exists():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        dst.write_bytes(r["audio_filepath"]["bytes"])
                    rows.setdefault(split, []).append((dst, text, speaker))
            if delete_src:
                path.unlink()
        return rows

    if not list(src.glob("train-*.parquet")):
        raise SystemExit(f"No train-*.parquet in {src} (point --src at the language folder, e.g. 'telugu').")
    train_spk = speakers_of("train-*.parquet")
    valid_spk = set(speakers_of("valid-*.parquet"))
    overlap = valid_spk & set(train_spk)
    valid_split = "test-known" if overlap else "test-valid"
    print(f"  official valid: {len(valid_spk)} speakers, {len(overlap)} also in train -> {valid_split}/")
    held = pick_holdout(train_spk, valid_spk, holdout_speakers)
    split_of_held = dev_test_split(held)
    genders: dict[str, int] = {}
    for s in held:
        genders[train_spk[s][1]] = genders.get(train_spk[s][1], 0) + 1
    print(f"  holding out {len(held)} speakers ({genders}), "
          f"{sum(train_spk[s][0] for s in held)} clips")

    splits = read("train-*.parquet", lambda spk: split_of_held.get(spk, "train"))
    splits.update(read("valid-*.parquet", lambda spk: valid_split))
    print(f"  dropped {dropped['tag']} clips with a <tag> / [tag] and {dropped['empty']} empty clips")
    return splits


def from_csv(src: Path, test_fraction: float, seed: int) -> dict[str, list[Row]]:
    with open(src, encoding="utf-8") as f:
        rows = [
            (src.parent / r["path"], r["text"], (r.get("speaker") or "").strip())
            for r in csv.DictReader(f)
        ]
    # Drop unusable rows BEFORE splitting, so the test set never ends up empty.
    rows = [(p, t, spk) for p, t, spk in rows if t.strip() and p.exists()]
    if len(rows) < 2:
        raise SystemExit(f"Need at least 2 usable rows, found {len(rows)}.")

    # Split by speaker when known, so test speakers are never heard in training;
    # otherwise the test score overstates how well the model handles new voices.
    groups: dict[str, list[Row]] = {}
    for i, row in enumerate(rows):
        groups.setdefault(row[2] or f"__row{i}", []).append(row)
    keys = sorted(groups)
    random.Random(seed).shuffle(keys)
    target = max(1, int(len(rows) * test_fraction))
    test: list[Row] = []
    train: list[Row] = []
    for key in keys:
        (test if len(test) < target else train).extend(groups[key])
    if not train:
        raise SystemExit("Every row ended up in test; lower --test-fraction or add speakers.")
    return {"test": test, "train": train}


def apply_filters(splits: dict[str, list[Row]], drop_digit_clips: bool,
                  dedupe_test_sentences: bool, min_seconds: float,
                  digits_to_words: bool = False) -> dict[str, list[Row]]:
    """Quality filters. They touch train (and, for sentence dedupe, dev); test stays as published."""
    if "train" not in splits:
        return splits
    from ada.text import normalize

    train = splits["train"]
    before = len(train)
    if digits_to_words:  # Tamil: keep digit clips, spell the numbers out (before the drop below)
        from ada.tamil_numbers import digits_to_words as spell

        for name in ("train", "dev"):
            if name in splits:
                splits = {**splits, name: [(r[0], spell(r[1]), *r[2:]) for r in splits[name]]}
        train = splits["train"]
    if drop_digit_clips:
        train = [r for r in train if not any(ch.isdigit() for ch in r[1])]
    held_out = [s for s in ("dev", "test", "test-known", "test-valid") if s in splits]
    if dedupe_test_sentences and held_out:
        test_sentences = {normalize(r[1]) for s in held_out for r in splits[s]}
        train = [r for r in train if normalize(r[1]) not in test_sentences]
        # Dev picks the checkpoint, so it must not share sentences with test either
        # (Common Voice's official dev/test and MILE's held-out speakers share a few prompts).
        if "dev" in splits:
            tested = {normalize(r[1]) for s in ("test", "test-known", "test-valid")
                      if s in splits for r in splits[s]}
            dev = [r for r in splits["dev"] if normalize(r[1]) not in tested]
            if len(dev) != len(splits["dev"]):
                print(f"Dedupe removed {len(splits['dev']) - len(dev)} dev clips whose sentence is in test.")
            splits = {**splits, "dev": dev}
    if min_seconds > 0:
        def long_enough(row: Row) -> bool:
            d = _duration(row[0])
            return not d or float(d) >= min_seconds  # unknown duration: keep
        train = [r for r in train if long_enough(r)]
    if len(train) != before:
        print(f"Filters removed {before - len(train)} of {before} train clips.")
    return {**splits, "train": train}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--format", required=True,
                   choices=["commonvoice", "commonvoice-accent", "fleurs", "mile", "kathbath", "svarah",
                            "indicvoices", "librispeech", "csv"])
    p.add_argument("--cv-accent", default=None,
                   help="commonvoice-accent: keep validated.tsv rows whose accents contain this text, "
                        "e.g. 'India and South Asia'")
    p.add_argument("--cv-max-per-speaker", type=int, default=0,
                   help="commonvoice-accent: cap train clips per speaker (0 = no cap)")
    p.add_argument("--src", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--test-fraction", type=float, default=0.1, help="csv format only")
    p.add_argument("--max-train", type=int, default=None, help="cap rows, useful for a quick smoke test")
    p.add_argument("--max-test", type=int, default=None)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--holdout-speakers", type=int, default=16,
                   help="kathbath/indicvoices/mile: train speakers moved out into dev/test (unseen voices)")
    p.add_argument("--holdout-from-valid", action="store_true",
                   help="kathbath: also hold out speakers who are in the official valid set (their valid "
                        "clips follow them into dev/test); for languages where every speaker is in valid")
    p.add_argument("--iv-text", choices=["normalized", "verbatim"], default="normalized",
                   help="indicvoices: transcript column (normalized = standard spelling, the dataset's text)")
    p.add_argument("--delete-src-after-read", action="store_true",
                   help="indicvoices: delete each source parquet once its clips are written (low disk)")
    p.add_argument("--drop-digit-clips", action="store_true",
                   help="train only: drop clips whose transcript contains digits "
                        "(for the 'numbers as words' convention)")
    p.add_argument("--digits-to-words", action="store_true",
                   help="Tamil train/dev: spell numbers out in spoken-style Tamil words instead of "
                        "dropping digit clips (any digits left after that are still dropped "
                        "by --drop-digit-clips)")
    p.add_argument("--dedupe-test-sentences", action="store_true",
                   help="train only: drop clips whose sentence also appears in test")
    p.add_argument("--min-seconds", type=float, default=0.0,
                   help="train only: drop clips shorter than this (needs readable durations)")
    p.add_argument("--punctuation", choices=["keep", "none"], default="keep",
                   help="train/dev labels: 'none' strips all punctuation (ADA v0.1 style)")
    p.add_argument("--flac16k", action="store_true",
                   help="train/dev: convert non-FLAC audio (e.g. Common Voice mp3) to 16 kHz FLAC once")
    p.add_argument("--workers", type=int, default=6, help="processes for --flac16k")
    args = p.parse_args()

    if args.format == "commonvoice":
        splits = from_commonvoice(args.src)
    elif args.format == "commonvoice-accent":
        if not args.cv_accent:
            raise SystemExit("--format commonvoice-accent needs --cv-accent")
        splits = from_commonvoice_accent(args.src, args.cv_accent, args.holdout_speakers,
                                         args.cv_max_per_speaker)
    elif args.format == "fleurs":
        splits = from_fleurs(args.src)
    elif args.format == "mile":
        splits = from_mile(args.src, args.holdout_speakers)
    elif args.format == "kathbath":
        splits = from_kathbath(args.src, args.out, args.holdout_speakers, args.holdout_from_valid)
    elif args.format == "librispeech":
        splits = from_librispeech(args.src)
    elif args.format == "svarah":
        splits = from_svarah(args.src, args.out)
    elif args.format == "indicvoices":
        splits = from_indicvoices(args.src, args.out, args.holdout_speakers, args.iv_text,
                                  args.delete_src_after_read)
    else:
        splits = from_csv(args.src, args.test_fraction, args.seed)

    splits = apply_filters(splits, args.drop_digit_clips, args.dedupe_test_sentences,
                           args.min_seconds, args.digits_to_words)
    # Labels the model learns from (train) or is validated on (dev); test stays as published
    # (the scorer's normalize() applies the same cleanup, so scores are unaffected).
    for name in ("train", "dev"):
        if name in splits:
            splits[name] = clean_labels(splits[name], args.punctuation)
            if args.flac16k:
                splits[name] = convert_rows_to_flac(splits[name], args.out / name, args.workers)
    caps = {"train": args.max_train, "dev": args.max_test, "test": args.max_test,
            "test-known": args.max_test, "test-valid": args.max_test}
    counts = {name: _write_split(rows, args.out / name, caps.get(name))
              for name, rows in splits.items()}
    print(f"Wrote {counts} examples to {args.out}")


if __name__ == "__main__":
    main()
