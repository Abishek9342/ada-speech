import csv
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "stt" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


prep = _load("prepare_data")
comb = _load("combine_data")


def test_librispeech_reader(tmp_path):
    d = tmp_path / "103" / "1240"
    d.mkdir(parents=True)
    (d / "103-1240.trans.txt").write_text("103-1240-0000 CHAPTER ONE\n103-1240-0001 MISSUS RACHEL\n",
                                          encoding="utf-8")
    rows = prep.from_librispeech(tmp_path)["train"]
    assert [(r[0].name, r[1], r[2]) for r in rows] == [
        ("103-1240-0000.flac", "chapter one", "ls_103"), ("103-1240-0001.flac", "missus rachel", "ls_103")]


def _split(folder, n, prefix):
    folder.mkdir(parents=True)
    with open(folder / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file_name", "transcription", "duration", "speaker"])
        for i in range(n):
            w.writerow([f"{prefix}{i}.flac", f"{prefix} sentence {i}", "3.0", f"{prefix}spk{i % 3}"])


def test_train_cap_only_hits_named_source(tmp_path):
    _split(tmp_path / "ta" / "train", 50, "ta")
    _split(tmp_path / "libri-en" / "train", 40, "en")
    counts = comb.combine([tmp_path / "ta", tmp_path / "libri-en"], tmp_path / "out", None, 42,
                          train_caps={"libri-en": 10})
    assert counts["train"] == {"ta": 50, "libri-en": 10}


def test_sdi_and_paired_bootstrap():
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "evaluate_mod", Path(__file__).resolve().parents[1] / "scripts" / "stt" / "evaluate.py")
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    assert ev.sdi_rates(["abcd"], ["abxde"], "char") == {"sub": 25.0, "del": 0.0, "ins": 25.0}
    same = ev.paired_bootstrap([(1, 10)] * 20, [(1, 10)] * 20)
    assert same["diff"] == 0 and same["ci"] == [0.0, 0.0]
    better = ev.paired_bootstrap([(3, 10)] * 20, [(1, 10)] * 20)
    assert better["diff"] == -20.0 and better["p_better"] == 1.0
