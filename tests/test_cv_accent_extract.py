import importlib.util
import io
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("cv_accent_extract", ROOT / "scripts" / "stt" / "cv_accent_extract.py")
cvx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cvx)

TSV = ("client_id\tpath\tsentence\tgender\taccents\n"
       "a\tin1.mp3\thello\tmale\tIndia and South Asia (India)\n"
       "b\tus1.mp3\thi\tfemale\tUnited States English\n")


def make_tar(path, tsv_first):
    def add(t, name, data):
        info = tarfile.TarInfo(name)
        info.size = len(data)
        t.addfile(info, io.BytesIO(data))
    with tarfile.open(path, "w:gz") as t:
        if tsv_first:
            add(t, "cv/en/validated.tsv", TSV.encode())
        add(t, "cv/en/clips/in1.mp3", b"IN")
        add(t, "cv/en/clips/us1.mp3", b"US")
        if not tsv_first:
            add(t, "cv/en/validated.tsv", TSV.encode())


def test_tsv_first_needs_one_pass(tmp_path):
    make_tar(tmp_path / "a.tar.gz", tsv_first=True)
    n, _ = cvx.extract(str(tmp_path / "a.tar.gz"), "india and south asia", tmp_path / "out")
    assert n == 1 and sorted(p.name for p in (tmp_path / "out" / "clips").iterdir()) == ["in1.mp3"]


def test_clips_first_needs_second_pass(tmp_path):
    make_tar(tmp_path / "b.tar.gz", tsv_first=False)
    out = tmp_path / "out"
    assert cvx.extract(str(tmp_path / "b.tar.gz"), "India", out)[0] == 0  # list unknown yet
    assert cvx.extract(str(tmp_path / "b.tar.gz"), "India", out)[0] == 1
    assert [p.name for p in (out / "clips").iterdir()] == ["in1.mp3"]
