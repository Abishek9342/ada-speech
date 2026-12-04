"""Speed and long-audio check for release: run on an IDLE machine (nothing else using the CPU).

    python scripts/stt/benchmark_speed.py --list evals/kb_unseen_test_500.txt --models M1 M2 \
        --threads 4 --limit 200 --long-minutes 3 --json-out logs/speed.jsonl

Per model: model load time, per-clip latency p50 / p95 / max, real-time factor, peak memory (RSS), and
a long-audio test: clips from the list are joined into one N-minute file, transcribed in one call
(faster-whisper splits it itself), and scored by CER against the joined references.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from ada.text import cer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import read_list


def rss_mb() -> float:
    try:
        import psutil

        return psutil.Process().memory_info().rss / 1e6
    except ImportError:
        return float("nan")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--list", required=True, type=Path)
    p.add_argument("--models", required=True, nargs="+")
    p.add_argument("--language", default="ta")
    p.add_argument("--threads", type=int, default=4, help="CPU threads (4 = a modest laptop)")
    p.add_argument("--limit", type=int, default=200)
    p.add_argument("--long-minutes", type=float, default=3.0, help="0 skips the long-audio test")
    p.add_argument("--json-out", type=Path)
    args = p.parse_args()

    import csv

    import numpy as np
    import soundfile as sf

    from ada.stt.inference import Transcriber

    data, names = read_list(args.list)
    with open(data / "metadata.csv", encoding="utf-8") as f:
        by_name = {r["file_name"]: r for r in csv.DictReader(f)}
    rows = [by_name[n] for n in names][: args.limit]

    long_wav = None
    if args.long_minutes > 0:
        parts, refs, total = [], [], 0.0
        for r in [by_name[n] for n in names]:
            audio, sr = sf.read(str(data / r["file_name"]), dtype="float32")
            if audio.ndim > 1:
                audio = audio.mean(axis=1)
            parts += [audio, np.zeros(int(0.5 * sr), dtype="float32")]
            refs.append(r["transcription"])
            total += len(audio) / sr + 0.5
            if total >= 60 * args.long_minutes:
                break
        long_wav = Path(args.json_out or "logs/x").with_name("long_audio_test.wav")
        long_wav.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(long_wav), np.concatenate(parts), sr)
        long_ref = " ".join(refs)
        print(f"long-audio test file: {total / 60:.1f} min from {len(refs)} clips")

    for name in args.models:
        t0 = time.perf_counter()
        if name.startswith("indicconformer"):
            import torch

            from ada.stt.baselines import IndicConformer

            torch.set_num_threads(args.threads)  # its ONNX sessions may still use their own pool
            model = IndicConformer(name)
        else:
            model = Transcriber(name, device="cpu", compute_type="int8", cpu_threads=args.threads)
        load_s = time.perf_counter() - t0
        disk = Path(name)
        disk_mb = round(sum(p.stat().st_size for p in disk.rglob("*") if p.is_file()) / 1e6) if disk.is_dir() else None
        lat, audio_s = [], 0.0
        for r in rows:
            res = model.transcribe(str(data / r["file_name"]), language=args.language, beam_size=5)
            lat.append(res.elapsed_seconds)
            audio_s += res.audio_seconds
        lat.sort()
        out = {"model": name, "threads": args.threads, "clips": len(rows),
               "load_s": round(load_s, 2), "disk_mb": disk_mb, "rtf": round(sum(lat) / audio_s, 3),
               "latency_p50_s": round(lat[len(lat) // 2], 3),
               "latency_p95_s": round(lat[int(0.95 * (len(lat) - 1))], 3),
               "latency_max_s": round(lat[-1], 3), "peak_rss_mb": round(rss_mb(), 0)}
        if long_wav:
            res = model.transcribe(str(long_wav), language=args.language, beam_size=5)
            out.update(long_minutes=round(res.audio_seconds / 60, 2), long_rtf=round(res.real_time_factor, 3),
                       long_cer=round(100 * cer([long_ref], [res.text]), 2))
        print(json.dumps(out), flush=True)
        if args.json_out:
            with open(args.json_out, "a", encoding="utf-8") as f:
                f.write(json.dumps(out) + "\n")


if __name__ == "__main__":
    main()
