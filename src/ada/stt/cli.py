"""Command line: `ada-stt audio.wav --model path/or/repo --language ta`."""

from __future__ import annotations

import argparse
import sys

DEFAULT_MODEL = "abishek-aiml/ada-stt-tamil-base"  # ADA-STT Tamil v0.1 (int8 CTranslate2)
# English goes to stock Whisper base: run 4e (English mixed into ADA) cost Tamil accuracy, and run 5
# (a fine-tuned English model) only tied stock base, which already scores Svarah 6.1 / FLEURS en 4.1 CER.
ENGLISH_MODEL = "base"


def pick_model(language: str | None, model: str | None, english_model: str) -> str:
    """The model for one run: an explicit --model always wins; otherwise English gets stock Whisper."""
    if model:
        return model
    if language == "en":
        return english_model
    return DEFAULT_MODEL


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ada-stt", description="ADA speech-to-text (CPU)")
    parser.add_argument("audio", nargs="+", help="audio file(s) to transcribe")
    parser.add_argument("--model", default=None,
                        help=f"HF repo id, local CT2 folder, or Whisper size (default {DEFAULT_MODEL}; "
                             f"with --language en, --english-model)")
    parser.add_argument("--language", default="ta",
                        help="language code, e.g. ta, en (default ta; 'auto' to detect)")
    parser.add_argument("--english-model", default=ENGLISH_MODEL,
                        help=f"model used for --language en when --model is not given "
                             f"(default stock Whisper {ENGLISH_MODEL!r}; e.g. 'small' is more accurate, slower)")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--beam-size", type=int, default=5)
    parser.add_argument("--no-vad", action="store_true", help="disable silence filtering")
    parser.add_argument("--stats", action="store_true", help="print speed stats to stderr")
    args = parser.parse_args(argv)

    from ada.stt.inference import Transcriber

    compute_type = "int8" if args.device == "cpu" else "float16"
    if args.language == "auto":
        args.language = None
    model = pick_model(args.language, args.model, args.english_model)
    transcriber = Transcriber(model, device=args.device, compute_type=compute_type)
    for path in args.audio:
        result = transcriber.transcribe(
            path, language=args.language, beam_size=args.beam_size, vad_filter=not args.no_vad
        )
        prefix = f"{path}\t" if len(args.audio) > 1 else ""
        print(f"{prefix}{result.text}")
        if args.stats:
            print(
                f"[{path}] model={model} lang={result.language} audio={result.audio_seconds:.1f}s "
                f"time={result.elapsed_seconds:.1f}s RTF={result.real_time_factor:.2f}",
                file=sys.stderr,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
