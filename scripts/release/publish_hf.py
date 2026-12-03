"""Publish an ADA-STT CTranslate2 model to the Hugging Face Hub (owner runs this at launch).

    python scripts/release/publish_hf.py --model models/ada-stt-base-tamen4d-ct2            # dry run
    python scripts/release/publish_hf.py --model models/ada-stt-base-tamen4d-ct2 --push     # upload

Stages <model>/* + release/MODEL_CARD.md (as README.md) in a temp folder, checks the files
faster-whisper needs, then uploads to --repo. Uses the token from `huggingface-cli login`.
"""

from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path

NEEDED = ("model.bin", "config.json", "tokenizer.json", "vocabulary.json")
ROOT = Path(__file__).resolve().parents[2]


def stage(model: Path, card: Path, out: Path) -> list[str]:
    missing = [f for f in NEEDED if not (model / f).exists()]
    if missing:
        raise SystemExit(f"{model} is missing {missing}: is it a CTranslate2 export?")
    for f in model.iterdir():
        if f.is_file():
            shutil.copy2(f, out / f.name)
    shutil.copy2(card, out / "README.md")
    return sorted(p.name for p in out.iterdir())


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", type=Path, default=ROOT / "models" / "ada-stt-base-tamen4d-ct2")
    p.add_argument("--repo", default="abishek-aiml/ada-stt-tamil-base")
    p.add_argument("--card", type=Path, default=ROOT / "release" / "MODEL_CARD.md")
    p.add_argument("--private", action="store_true", help="create the repo private (review first)")
    p.add_argument("--push", action="store_true", help="actually upload (default: dry run)")
    args = p.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        files = stage(args.model, args.card, Path(tmp))
        size = sum((Path(tmp) / f).stat().st_size for f in files) / 1e6
        print(f"Staged {len(files)} files ({size:.0f} MB): {', '.join(files)}")
        if not args.push:
            print(f"Dry run. Add --push to upload to https://huggingface.co/{args.repo}")
            return
        from huggingface_hub import HfApi

        api = HfApi()
        api.create_repo(args.repo, repo_type="model", private=args.private, exist_ok=True)
        api.upload_folder(folder_path=tmp, repo_id=args.repo, commit_message="ADA-STT Tamil v0.1")
        print(f"Uploaded: https://huggingface.co/{args.repo}")


if __name__ == "__main__":
    main()
