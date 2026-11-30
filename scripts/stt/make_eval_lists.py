"""Write fixed, seeded evaluation clip lists to evals/ (file names only, no audio or text).

Every run is scored on the SAME clips, so differences between runs are real and not
"which 300 rows came first". Lists are committed; audio stays in data/ (not committed).

  python scripts/stt/make_eval_lists.py \
      cv_test_1000=data/stt/cv2-ta/test:1000 \
      kb_unseen_test=data/stt/kb2-ta/test:all \
      fleurs_nodigits=data/stt/fleurs-ta/test:all:nodigits

Spec: <name>=<split folder>:<N or all>[:nodigits][:balanced]
  balanced: take an equal share of the N clips from every speaker (as far as each speaker has
  clips; leftovers go round-robin), so one voice cannot dominate the list. Kathbath Kannada's
  unseen test has one woman with ~43% of the clips.
"""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path


def make_list(folder: Path, n: str, nodigits: bool, seed: int, balanced: bool = False) -> list[str]:
    with open(folder / "metadata.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if nodigits:
        rows = [r for r in rows if not any(ch.isdigit() for ch in r["transcription"])]
    names = sorted(r["file_name"] for r in rows)
    if n == "all" or int(n) >= len(names):
        return names
    rng = random.Random(seed)
    if not balanced:
        return sorted(rng.sample(names, int(n)))
    by_spk: dict[str, list[str]] = {}
    for r in sorted(rows, key=lambda r: r["file_name"]):
        by_spk.setdefault(r.get("speaker") or "", []).append(r["file_name"])
    pools = [rng.sample(v, len(v)) for _, v in sorted(by_spk.items())]   # shuffled per speaker
    picked: list[str] = []
    while len(picked) < int(n):   # round-robin: one clip from each speaker in turn
        for pool in pools:
            if pool and len(picked) < int(n):
                picked.append(pool.pop())
    return sorted(picked)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("specs", nargs="+")
    p.add_argument("--out", type=Path, default=Path("evals"))
    p.add_argument("--seed", type=int, default=2026)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for spec in args.specs:
        name, rest = spec.split("=", 1)
        parts = rest.split(":")
        # Windows drive letters ("C:\...") would split too; rejoin them.
        if len(parts[0]) == 1 and len(parts) > 2:
            parts = [parts[0] + ":" + parts[1], *parts[2:]]
        folder, n = Path(parts[0]), parts[1]
        flags = set(parts[2:])
        if flags - {"nodigits", "balanced"}:
            raise SystemExit(f"unknown flag(s) {sorted(flags - {'nodigits', 'balanced'})} in {spec}")
        nodigits, balanced = "nodigits" in flags, "balanced" in flags
        names = make_list(folder, n, nodigits, args.seed, balanced)
        header = [f"# data: {folder.as_posix()}",
                  f"# clips: {len(names)}  sample: {n}  seed: {args.seed}"
                  + ("  digits excluded" if nodigits else "")
                  + ("  balanced per speaker" if balanced else "")]
        (args.out / f"{name}.txt").write_text("\n".join(header + names) + "\n", encoding="utf-8")
        print(f"{name}: {len(names)} clips from {folder}")


if __name__ == "__main__":
    main()
