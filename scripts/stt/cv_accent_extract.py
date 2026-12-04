"""Pull one accent group out of a Common Voice archive without unpacking the whole thing.

Common Voice English is one ~88 GB .tar.gz; the laptop has ~44 GB free. This reads the archive as a
stream (a local file, or a download URL piped through without saving the archive) and writes only the
.tsv files plus the clips of speakers whose `accents` field contains --accent. The India / South Asia
group is a few GB.

The clip list comes from validated.tsv. If the archive stores its .tsv files before the clips, one pass
is enough. If the clips come first, the first pass saves only the .tsv files and stops at the end; run the
same command again and the second pass keeps the clips listed in the saved validated.tsv.

  python scripts/stt/cv_accent_extract.py --src <archive.tar.gz or https URL> \
      --accent "India and South Asia" --out C:/ada-data/raw/cv-en-in
Then: prepare_data.py --format commonvoice-accent --src C:/ada-data/raw/cv-en-in --cv-accent ...
"""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path


def wanted_clips(tsv: Path, accent: str) -> set[str]:
    want = accent.lower()
    with open(tsv, encoding="utf-8") as f:
        return {r["path"] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
                if want in (r.get("accents") or "").lower()}


def open_stream(src: str):
    if src.startswith(("https://", "http://")):
        return urllib.request.urlopen(src, timeout=120)  # owner-supplied download link
    return open(src, "rb")


def extract(src: str, accent: str, out: Path) -> tuple[int, bool]:
    """One streaming pass. Returns (clips written, whether the clip list was known for the whole pass)."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "clips").mkdir(exist_ok=True)
    saved_tsv = out / "validated.tsv"
    keep = wanted_clips(saved_tsv, accent) if saved_tsv.exists() else None
    known_from_start = keep is not None
    written = seen_clips = 0
    with open_stream(src) as raw, tarfile.open(fileobj=raw, mode="r|*") as tar:
        for m in tar:
            if not m.isfile():
                continue
            name = Path(m.name).name
            if name.endswith(".tsv") and "/clips/" not in m.name:
                f = tar.extractfile(m)
                with open(out / name, "wb") as dst:
                    shutil.copyfileobj(f, dst)
                if name == "validated.tsv" and keep is None:
                    keep = wanted_clips(out / name, accent)
                    print(f"validated.tsv read: {len(keep)} clips with accent {accent!r}", flush=True)
                continue
            if "/clips/" in m.name:
                seen_clips += 1
                if keep is not None and name in keep:
                    dst = out / "clips" / name
                    if not dst.exists():
                        with open(dst, "wb") as d:
                            shutil.copyfileobj(tar.extractfile(m), d)
                    written += 1
                if seen_clips % 100_000 == 0:
                    print(f"  {seen_clips} clips read, {written} kept", flush=True)
    return written, known_from_start or (keep is not None and written > 0)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--src", required=True, help="Common Voice .tar.gz path, or its download URL")
    p.add_argument("--accent", required=True, help="text to match in the accents column")
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    written, _ = extract(a.src, a.accent, a.out)
    total = len(wanted_clips(a.out / "validated.tsv", a.accent)) if (a.out / "validated.tsv").exists() else 0
    print(f"wrote {written} clips to {a.out / 'clips'} (accent list: {total})")
    if not (a.out / "validated.tsv").exists():
        sys.exit("No validated.tsv in the archive: is this a Common Voice archive?")
    if written < total:
        sys.exit("The clips came before validated.tsv in this archive: run the same command again "
                 "(the second pass uses the saved validated.tsv).")


if __name__ == "__main__":
    main()
