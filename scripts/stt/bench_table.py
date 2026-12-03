"""Build the launch benchmark tables (docs/BENCHMARK.md) from evaluate.py JSON lines.

  python scripts/stt/bench_table.py --in logs/bench_results.jsonl --out docs/BENCHMARK.md

One table per metric family: rows = test lists, columns = models, cell = CER % [95% CI]. The best score in
each row is bold. A second table gives the paired difference of every model against ADA (same clips).
Later lines for the same (list, model) replace earlier ones.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROWS = [
    ("evals\\cv_test_500.txt", "Common Voice ta (500)"),
    ("evals\\kb_unseen_test_500.txt", "Kathbath, unseen speakers (500)"),
    ("evals\\kb_known_300.txt", "Kathbath, known speakers (300)"),
    ("evals\\mile_unseen_test_500.txt", "IISc-MILE, unseen speakers (500)"),
    ("evals\\mile_known_300.txt", "IISc-MILE, known speakers (300)"),
    ("evals\\fleurs_all_300.txt", "FLEURS ta, all (300)"),
    ("evals\\fleurs_all_300.txt [digits-as-words]", "FLEURS ta, digits spelled as words (300)"),
    ("evals\\fleurs_nodigits_all.txt", "FLEURS ta, no-digit clips (673)"),
    ("evals\\kb_unseen_test_500.txt [telephone]", "Kathbath unseen, phone line"),
    ("evals\\kb_unseen_test_500.txt [noise10]", "Kathbath unseen, 10 dB noise"),
    ("evals\\kb_unseen_test_500.txt [telephone_noise]", "Kathbath unseen, phone + noise"),
    ("evals\\mile_unseen_test_500.txt [telephone]", "IISc-MILE unseen, phone line"),
    ("evals\\en_fleurs_all_300.txt", "English: FLEURS en (300)"),
    ("evals\\en_svarah_500.txt", "English: Svarah, Indian accents (500)"),
    ("evals\\nonspeech.txt", "Non-speech: % clips with any text"),
]

NAMES = {
    "models/ada-stt-base-tamen4d-ct2": "**ADA-STT ta v0.1** (74M)",
    "base": "Whisper base (74M)",
    "small": "Whisper small (244M)",
    "large-v3-turbo": "Whisper large-v3-turbo (809M)",
    "large-v3": "Whisper large-v3 (1.55B)",
    "models/vasista22-whisper-tamil-medium-ct2": "vasista22 whisper-tamil-medium (769M)",
    "indicconformer": "AI4Bharat IndicConformer (600M)",
}


def load(paths: list[Path]) -> dict[tuple[str, str], dict]:
    res: dict[tuple[str, str], dict] = {}
    for p in paths:
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                res[(r["set"].replace("/", "\\"), r["model"])] = r
    return res


def cell(r: dict | None) -> tuple[str, float | None]:
    if r is None:
        return "", None
    if r.get("hallucination_pct") is not None:
        return f"{r['hallucination_pct']:.0f}%", r["hallucination_pct"]
    if r.get("cer") is None:
        return "", None
    ci = r.get("cer_ci")
    return (f"{r['cer']:.2f} [{ci[0]:.1f}-{ci[1]:.1f}]" if ci else f"{r['cer']:.2f}"), r["cer"]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="inp", type=Path, nargs="+", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--title", default="Benchmark results")
    p.add_argument("--notes", type=Path, help="markdown file appended after the tables")
    a = p.parse_args()
    res = load(a.inp)
    models = [m for m in NAMES if any(k[1] == m for k in res)]
    lines = [f"# {a.title}", "",
             "CER % (lower is better) with a 95% bootstrap interval, same clips and same scoring for every model.",
             "Bold = best in the row. Empty = not run for that model.", "",
             "| Test list | " + " | ".join(NAMES[m] for m in models) + " |",
             "|---|" + "---|" * len(models)]
    for key, label in ROWS:
        cells = [cell(res.get((key, m))) for m in models]
        vals = [v for _, v in cells if v is not None]
        if not vals:
            continue
        best = min(vals) if len(vals) > 1 else None  # no "best" with nothing to compare
        lines.append(f"| {label} | " + " | ".join(
            (f"**{t}**" if v is not None and v == best else t) for t, v in cells) + " |")
    lines += ["", "## Paired difference against ADA-STT (CER points, same clips)", "",
              "Negative = the other model makes fewer errors than ADA. '(=)' = the 95% interval crosses 0.", "",
              "| Test list | " + " | ".join(NAMES[m] for m in models[1:]) + " |",
              "|---|" + "---|" * (len(models) - 1)]
    for key, label in ROWS:
        row = []
        for m in models[1:]:
            v = (res.get((key, m)) or {}).get("vs_first")
            if v and "ada-stt" in v.get("model", ""):
                lo, hi = v["ci"]
                row.append(f"{v['diff']:+.2f} [{lo:+.2f}, {hi:+.2f}]" + (" (=)" if lo <= 0 <= hi else ""))
            else:
                row.append("")
        if any(row):
            lines.append(f"| {label} | " + " | ".join(row) + " |")
    if a.notes:
        lines += ["", a.notes.read_text(encoding="utf-8").strip()]
    a.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {a.out} ({len(models)} models)")


if __name__ == "__main__":
    main()
