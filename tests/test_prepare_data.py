import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

sf = pytest.importorskip("soundfile")

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "stt" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


prep = load("prepare_data")


def wav(path, seconds=1.0):
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.zeros(int(16000 * seconds), dtype="float32"), 16000)


def test_fleurs_reads_headerless_tsv_and_skips_missing_splits(tmp_path):
    src = tmp_path / "ta_in"
    wav(src / "audio" / "test" / "1.wav")
    (src / "test.tsv").write_text(
        "7\t1.wav\tவணக்கம், உலகம்!\tவணக்கம் உலகம்\tx\t16000\tMALE\n", encoding="utf-8"
    )
    splits = prep.from_fleurs(src)
    assert list(splits) == ["test"]
    (path, text, speaker) = splits["test"][0]
    assert path.name == "1.wav" and text == "வணக்கம், உலகம்!" and speaker == ""


def test_commonvoice_keeps_dev_as_its_own_split(tmp_path):
    header = "client_id\tpath\tsentence\n"
    for split in ("train", "dev", "test"):
        wav(tmp_path / "clips" / f"{split}.mp3")
        (tmp_path / f"{split}.tsv").write_text(
            header + f"spk_{split}\t{split}.mp3\tவணக்கம்\n", encoding="utf-8"
        )
    splits = prep.from_commonvoice(tmp_path)
    assert list(splits) == ["train", "dev", "test"]
    assert splits["dev"][0][2] == "spk_dev"
    (tmp_path / "dev.tsv").unlink()
    assert list(prep.from_commonvoice(tmp_path)) == ["train", "test"]


def _kathbath_parquet(path, rows):
    import io

    pa = pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq

    recs = []
    for fname, spk, text, *gender in rows:
        buf = io.BytesIO()
        sf.write(buf, np.zeros(16000, dtype="float32"), 16000, format="FLAC")
        recs.append({"fname": fname, "text": text, "speaker_id": spk, "duration": 1.0,
                     "gender": gender[0] if gender else "Female",
                     "audio_filepath": {"bytes": buf.getvalue(), "path": fname.replace(".m4a", ".flac")}})
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(recs), path)


def test_kathbath_holds_out_unseen_speakers_and_keeps_valid_as_known(tmp_path):
    src, out = tmp_path / "tamil", tmp_path / "out"
    # speaker 1 is also in valid (must stay in train); eligible: 2, 5, 7, 8 (F) and 3, 6, 9 (M)
    # with 1 clip each (= the median), 4 (M) with 3 clips (far from the median). At most half of
    # each gender's eligible speakers are held out: 2, 5 (F) and 3, 6 (M).
    gender = {1: "Female", 2: "Female", 5: "Female", 7: "Female", 8: "Female",
              3: "Male", 6: "Male", 9: "Male", 4: "Male"}
    clips = [(1, "ஒன்று"), (1, "இரண்டு"), (2, "மூன்று"), (3, "நான்கு"), (5, "பத்து"),
             (6, "பதினொன்று"), (4, "ஐந்து"), (4, "ஆறு"), (4, "ஏழு"),
             (7, "நூறு"), (8, "ஆயிரம்"), (9, "கோடி")]
    _kathbath_parquet(src / "train-00000-of-00001.parquet",
                      [(f"c{i}.m4a", spk, text, gender[spk]) for i, (spk, text) in enumerate(clips)])
    _kathbath_parquet(src / "valid-00000-of-00001.parquet", [("v.m4a", 1, "எட்டு", "Female")])
    splits = prep.from_kathbath(src, out, holdout_speakers=4)
    dev, test = {r[2] for r in splits["dev"]}, {r[2] for r in splits["test"]}
    assert dev | test == {"kb_2", "kb_3", "kb_5", "kb_6"}
    # both splits get both genders (the old i % 2 put all women in dev and all men in test)
    assert {gender[int(s[3:])] for s in dev} == {"Female", "Male"}
    assert {gender[int(s[3:])] for s in test} == {"Female", "Male"}
    assert {r[2] for r in splits["train"]} == {"kb_1", "kb_4", "kb_7", "kb_8", "kb_9"}
    assert [r[0].name for r in splits["test-known"]] == ["v.flac"]
    assert (out / "test-known" / "v.flac").exists()
    counts = {s: prep._write_split(rows, out / s, None) for s, rows in splits.items()}
    assert counts == {"train": 8, "dev": 2, "test": 2, "test-known": 1}


def test_kathbath_holds_out_at_most_half_of_a_gender(tmp_path):
    # Kannada case: few eligible women. 2 eligible women -> only 1 held out; men fill the rest.
    src = tmp_path / "kannada"
    gender = {1: "Female", 2: "Female", 3: "Male", 4: "Male", 5: "Male", 6: "Male", 7: "Male"}
    words = ["ಒಂದು", "ಎರಡು", "ಮೂರು", "ನಾಲ್ಕು", "ಐದು", "ಆರು", "ಏಳು"]
    _kathbath_parquet(src / "train-00000-of-00001.parquet",
                      [(f"c{s}.m4a", s, words[s - 1], gender[s]) for s in gender])
    _kathbath_parquet(src / "valid-00000-of-00001.parquet", [("v.m4a", 9, "ಎಂಟು", "Female")])
    splits = prep.from_kathbath(src, tmp_path / "out", holdout_speakers=4)
    held = {r[2] for r in splits["dev"] + splits["test"]}
    assert len(held) == 3   # 1 of 2 women + 2 of 5 men (half, rounded down, per gender)
    assert sum(gender[int(s[3:])] == "Female" for s in held) == 1
    assert sum(gender[int(s[3:])] == "Female" for s in {r[2] for r in splits["train"]}) == 1


def test_kathbath_holdout_from_valid(tmp_path):
    # Malayalam case: every train speaker is also in valid. Without the flag nobody can be held
    # out; with it, held speakers leave train and their valid clips go to their dev/test split.
    src = tmp_path / "malayalam"
    gender = {1: "Female", 2: "Female", 3: "Male", 4: "Male"}
    words = ["ഒന്ന്", "രണ്ട്", "മൂന്ന്", "നാല്"]
    _kathbath_parquet(src / "train-00000-of-00001.parquet",
                      [(f"c{s}.m4a", s, words[s - 1], gender[s]) for s in gender])
    _kathbath_parquet(src / "valid-00000-of-00001.parquet",
                      [(f"v{s}.m4a", s, words[s - 1], gender[s]) for s in gender])
    assert "dev" not in prep.from_kathbath(src, tmp_path / "a", holdout_speakers=2)
    splits = prep.from_kathbath(src, tmp_path / "b", holdout_speakers=2, holdout_from_valid=True)
    held = {r[2] for r in splits["dev"] + splits.get("test", [])}
    assert len(held) == 2 and {gender[int(s[3:])] for s in held} == {"Female", "Male"}
    assert not held & {r[2] for r in splits["train"] + splits["test-known"]}
    assert len(splits["dev"]) + len(splits.get("test", [])) == 4   # 2 train + 2 valid clips
    assert len(splits["test-known"]) == 2


def test_kathbath_refuses_repeated_file_names(tmp_path):
    src = tmp_path / "tamil"
    _kathbath_parquet(src / "train-00000-of-00001.parquet",
                      [("a.m4a", 1, "ஒன்று"), ("a.m4a", 2, "இரண்டு")])
    with pytest.raises(SystemExit, match="appears twice"):
        prep.from_kathbath(src, tmp_path / "out", holdout_speakers=0)


def test_dev_test_split_goes_in_pairs():
    assert list(prep.dev_test_split(["f1", "m1", "f2", "m2", "f3"]).values()) == [
        "dev", "dev", "test", "test", "dev"]


def test_mile_pairs_audio_with_transcripts_in_nested_folder(tmp_path):
    root = tmp_path / "mile_tamil_asr_corpus"
    for split in ("train", "test"):
        wav(root / split / "audio_files" / f"MILE_{split}01_0001.wav")
        wav(root / split / "audio_files" / f"MILE_{split}01_0002.wav")  # no transcript: skipped
        (root / split / "trans_files").mkdir(parents=True)
        (root / split / "trans_files" / f"MILE_{split}01_0001.txt").write_text(
            " நன்றி \n", encoding="utf-8")
    splits = prep.from_mile(tmp_path, holdout_speakers=0)  # one level above: must still be found
    assert {k: [r[0].name for r in v] for k, v in splits.items()} == {
        "train": ["MILE_train01_0001.wav"], "test": ["MILE_test01_0001.wav"]}
    assert splits["train"][0][1:] == ("நன்றி", "MILE_train01")


def test_mile_official_test_becomes_known_and_unseen_speakers_are_held_out(tmp_path):
    root = tmp_path / "mile"
    clips = {"train": {"MILE_0000001": 3, "MILE_0000002": 2, "MILE_0000003": 2,
                       "MILE_0000005": 2, "MILE_0000006": 2, "MILE_0000004": 9},
             "test": {"MILE_0000001": 1}}  # speaker 1 is in both: the published test is "known"
    for split, speakers in clips.items():
        (root / split / "trans_files").mkdir(parents=True)
        for spk, n in speakers.items():
            for i in range(n):
                wav(root / split / "audio_files" / f"{spk}_{i:07d}.wav")
                (root / split / "trans_files" / f"{spk}_{i:07d}.txt").write_text(
                    f"வாக்கியம் {spk} {i}", encoding="utf-8")
    splits = prep.from_mile(root, holdout_speakers=4)
    assert sorted(splits) == ["dev", "test", "test-known", "train"]
    assert {r[2] for r in splits["test-known"]} == {"MILE_0000001"}
    held = {r[2] for r in splits["dev"]} | {r[2] for r in splits["test"]}
    # closest to the median, never a known speaker
    assert held == {"MILE_0000002", "MILE_0000003", "MILE_0000005", "MILE_0000006"}
    assert {r[2] for r in splits["train"]} == {"MILE_0000001", "MILE_0000004"}


def test_write_split_records_duration(tmp_path):
    wav(tmp_path / "in" / "a.wav", seconds=2.5)
    n = prep._write_split([(tmp_path / "in" / "a.wav", "சரி", "s1")], tmp_path / "out", None)
    assert n == 1
    line = (tmp_path / "out" / "metadata.csv").read_text(encoding="utf-8").splitlines()[1]
    assert line == "a.wav,சரி,2.50,s1"


def test_export_writes_preprocessor_config_from_processor_config(tmp_path):
    export = load("export_ct2")
    model, out = tmp_path / "model", tmp_path / "out"
    model.mkdir()
    out.mkdir()
    (model / "processor_config.json").write_text(
        json.dumps({"feature_extractor": {"feature_size": 128}}), encoding="utf-8")
    export._ensure_preprocessor_config(model, out)
    assert json.loads((out / "preprocessor_config.json").read_text())["feature_size"] == 128


def test_filters_only_touch_train(tmp_path):
    wav(tmp_path / "short.wav", seconds=0.5)
    wav(tmp_path / "ok.wav", seconds=2.0)
    splits = {
        "train": [
            (tmp_path / "ok.wav", "விலை 100 ரூபாய்", ""),    # digits
            (tmp_path / "ok.wav", "வணக்கம், நண்பரே!", ""),   # same sentence as test
            (tmp_path / "short.wav", "சரி", ""),             # too short
            (tmp_path / "ok.wav", "நன்றி", ""),              # kept
        ],
        "test": [(tmp_path / "ok.wav", "வணக்கம் நண்பரே", ""), (tmp_path / "ok.wav", "1 2 3", "")],
    }
    out = prep.apply_filters(splits, drop_digit_clips=True, dedupe_test_sentences=True,
                             min_seconds=1.0)
    assert [r[1] for r in out["train"]] == ["நன்றி"]
    assert out["test"] == splits["test"]


def test_flac16k_converts_resamples_and_repoints_rows(tmp_path):
    src = tmp_path / "in" / "a.wav"
    src.parent.mkdir()
    sf.write(str(src), np.zeros(48000, dtype="float32"), 48000)   # 1 s at 48 kHz
    rows = prep.convert_rows_to_flac([(src, "சரி", "s1")], tmp_path / "out", workers=1)
    assert rows[0][0] == tmp_path / "out" / "a.flac"
    info = sf.info(str(rows[0][0]))
    assert info.samplerate == 16000 and info.channels == 1 and abs(info.duration - 1.0) < 0.05


def test_clean_labels_drops_invisible_chars_and_punctuation():
    rows = [(Path("x.wav"), "க்‍ஷ, \"வணக்கம்\"! don't ஶ்ரீ.", "")]
    assert prep.clean_labels(rows, "keep")[0][1] == "க்ஷ, \"வணக்கம்\"! don't ஸ்ரீ."
    assert prep.clean_labels(rows, "none")[0][1] == "க்ஷ வணக்கம் dont ஸ்ரீ"


def test_dedupe_also_covers_dev_and_test_known():
    p = Path("x.wav")
    splits = {"train": [(p, "ஒன்று", ""), (p, "இரண்டு", ""), (p, "மூன்று", "")],
              "dev": [(p, "ஒன்று", "")], "test-known": [(p, "இரண்டு", "")]}
    out = prep.apply_filters(splits, drop_digit_clips=False, dedupe_test_sentences=True,
                             min_seconds=0)
    assert [r[1] for r in out["train"]] == ["மூன்று"]


def test_dedupe_removes_test_sentences_from_dev_too():
    p = Path("x.wav")
    splits = {"train": [(p, "நான்கு", "")],
              "dev": [(p, "ஒன்று", ""), (p, "ஐந்து", "")],
              "test": [(p, "ஒன்று!", "")], "test-known": [(p, "ஆறு", "")]}
    out = prep.apply_filters(splits, drop_digit_clips=False, dedupe_test_sentences=True,
                             min_seconds=0)
    assert [r[1] for r in out["dev"]] == ["ஐந்து"]
    assert out["test"] == splits["test"]

def test_mile_speaker_ids_for_tamil_and_kannada_names():
    assert prep._mile_speaker("MILE_0000252_0000170") == "MILE_0000252"
    # Kannada (OpenSLR 126): the speaker is everything before _UTT_
    assert prep._mile_speaker("MILE_03_SP_0002_UTT_0000") == "MILE_03_SP_0002"
    assert prep._mile_speaker("MILE_03_SP_0002_UTT_0001") == "MILE_03_SP_0002"
    assert prep._mile_speaker("MILE_03_SP_0003_UTT_0000") != prep._mile_speaker(
        "MILE_03_SP_0002_UTT_0000")


def test_svarah_is_test_only_with_metadata_speakers(tmp_path):
    import io

    pa = pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq

    def rec(path, text, lang, district):
        buf = io.BytesIO()
        sf.write(buf, np.zeros(16000, dtype="float32"), 16000, format="WAV")
        meta = {k: "x" for k in prep.SVARAH_META}
        meta.update(primary_language=lang, native_place_district=district)
        return {"audio_filepath": {"bytes": buf.getvalue(), "path": path}, "duration": 1.0,
                "text": text, **meta}

    src, out = tmp_path / "svarah", tmp_path / "out"
    (src / "data").mkdir(parents=True)
    pq.write_table(pa.Table.from_pylist([
        rec("1_f1_chunk_0.wav", "Hello there.", "Tamil", "Madurai"),
        rec("2_f9_chunk_0.wav", "Pay 20 rupees", "Tamil", "Madurai"),   # same speaker, other session
        rec("3_f2_chunk_0.wav", "Good morning", "Nepali", "Kalimpong"),
    ]), src / "data" / "test-00000-of-00001.parquet")
    splits = prep.from_svarah(src, out)
    assert list(splits) == ["test"]
    spk = [r[2] for r in splits["test"]]
    assert spk[0] == spk[1] != spk[2] and spk[0].startswith("sv_tamil_") and spk[2].startswith("sv_nepali_")
    assert prep._write_split(splits["test"], out / "test", None) == 3
    assert splits["test"][1][1] == "Pay 20 rupees"   # test labels stay as published
    lines = (out / "speakers.csv").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3 and "primary_language" in lines[0]


def _indicvoices_parquet(path, rows):
    import io

    pa = pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq

    recs = []
    for name, spk, text, gender in rows:
        buf = io.BytesIO()
        sf.write(buf, np.zeros(16000, dtype="float32"), 16000, format="FLAC")
        recs.append({"audio_filepath": {"bytes": buf.getvalue(), "path": name}, "text": text,
                     "verbatim": text + " v", "normalized": text, "duration": 1.0,
                     "speaker_id": spk, "gender": gender})
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(recs), path)


def _iv_train(src):
    gender = {"S1": "Female", "S2": "Female", "S3": "Female", "S4": "Female",
              "S5": "Male", "S6": "Male", "S7": "Male", "S8": "Male"}
    words = ["ఒకటి", "రెండు", "మూడు", "నాలుగు", "ఐదు", "ఆరు", "ఏడు", "ఎనిమిది"]
    rows = [(f"{s}_chunk_1.flac", s, words[i], gender[s]) for i, s in enumerate(gender)]
    rows += [("S1_chunk_2.flac", "S1", "తొమ్మిది <unintelligible>", "Female"),
             ("S2_chunk_2.flac", "S2", "  ", "Female")]
    _indicvoices_parquet(src / "train-00000-of-00001.parquet", rows)
    return gender


def test_indicvoices_valid_with_train_speakers_is_known_and_tags_are_dropped(tmp_path):
    src, out = tmp_path / "telugu", tmp_path / "out"
    gender = _iv_train(src)
    _indicvoices_parquet(src / "valid-00000-of-00001.parquet",
                         [("V1_chunk_1.flac", "S1", "పది", "Female"),
                          ("V9_chunk_1.flac", "S9", "వంద <unintelligible>", "Male")])
    splits = prep.from_indicvoices(src, out, holdout_speakers=4)
    held = {r[2] for r in splits["dev"] + splits["test"]}
    # S1 speaks in valid (never held out); half of 3 eligible women = 1, half of 4 men = 2
    assert len(held) == 3 and "iv_S1" not in held
    assert {gender[s[3:]] for s in held} == {"Female", "Male"}
    assert not held & {r[2] for r in splits["train"]}
    assert [r[0].name for r in splits["test-known"]] == ["V1_chunk_1.flac"]   # tagged clip dropped
    every = [r for rows in splits.values() for r in rows]
    assert len(every) == 9 and not any("<" in r[1] or not r[1] for r in every)
    assert (out / "test-known" / "V1_chunk_1.flac").exists()


def test_indicvoices_unseen_valid_becomes_test_valid_and_verbatim_option(tmp_path):
    src, out = tmp_path / "telugu", tmp_path / "out"
    _iv_train(src)
    _indicvoices_parquet(src / "valid-00000-of-00001.parquet", [("V9_chunk_1.flac", "S9", "పది", "Male")])
    splits = prep.from_indicvoices(src, out, holdout_speakers=2, text_field="verbatim")
    assert "test-known" not in splits
    assert [(r[1], r[2]) for r in splits["test-valid"]] == [("పది v", "iv_S9")]
    # the leak gate and the sentence dedupe see test-valid as a held-out set
    filtered = prep.apply_filters({"train": [(out / "x.flac", "పది v", "iv_S1")], **splits},
                                  False, True, 0)
    assert all(r[1] != "పది v" for r in filtered["train"])


def test_indicvoices_delete_src_after_read(tmp_path):
    src, out = tmp_path / "malayalam", tmp_path / "out"
    _iv_train(src)
    _indicvoices_parquet(src / "valid-00000-of-00001.parquet", [("V1_chunk_1.flac", "S1", "പത്ത്", "Female")])
    kept = prep.from_indicvoices(src, tmp_path / "kept", holdout_speakers=2)
    assert len(list(src.glob("*.parquet"))) == 2
    splits = prep.from_indicvoices(src, out, holdout_speakers=2, delete_src=True)
    assert not list(src.glob("*.parquet"))
    assert {k: len(v) for k, v in splits.items()} == {k: len(v) for k, v in kept.items()}
    assert all(r[0].exists() for rows in splits.values() for r in rows)


def test_indicvoices_is_reachable_from_the_command_line(tmp_path, monkeypatch):
    # a merge once dropped the --format choice while keeping the function
    src, out = tmp_path / "telugu", tmp_path / "out"
    _iv_train(src)
    _indicvoices_parquet(src / "valid-00000-of-00001.parquet", [("V1_chunk_1.flac", "S1", "పది", "Female")])
    monkeypatch.setattr("sys.argv", ["prepare_data.py", "--format", "indicvoices", "--src", str(src),
                                     "--out", str(out), "--holdout-speakers", "2"])
    prep.main()
    assert (out / "test-known" / "metadata.csv").exists() and (out / "dev" / "metadata.csv").exists()


def test_commonvoice_accent_keeps_one_accent_and_holds_out_unseen_speakers(tmp_path):
    src = tmp_path / "cv_en"
    (src / "clips").mkdir(parents=True)
    head = "client_id\tpath\tsentence\tgender\taccents\n"
    lines = []
    for i in range(8):  # 8 Indian-accent speakers, alternating gender, 5 clips each
        g = "female_feminine" if i % 2 else "male_masculine"
        for k in range(5):
            lines.append(f"spk{i:02d}{'x' * 14}\tc{i}_{k}.mp3\tHello There {i} {k}\t{g}\tIndia and South Asia (India, Pakistan, Sri Lanka)")
    lines.append("us000000000000000000\tus.mp3\tAn American Clip\tmale\tUnited States English")
    lines.append("nog00000000000000000\tng.mp3\tNo Gender Given\t\tIndia and South Asia (India)")
    (src / "validated.tsv").write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    splits = prep.from_commonvoice_accent(src, "india and south asia", holdout_speakers=4, max_per_speaker=3)
    every = [r for rows in splits.values() for r in rows]
    assert not any("american" in r[1] for r in every)  # other accents dropped
    assert all(r[1] == r[1].lower() for r in every)  # lowercased like LibriSpeech
    train_spk = {r[2] for r in splits["train"]}
    held = {r[2] for s in ("dev", "test") for r in splits[s]}
    assert held and not (held & train_spk)  # unseen speakers
    assert "cv_nog0000000000000" not in held  # unknown gender is never held out
    per = {}
    for r in splits["train"]:
        per[r[2]] = per.get(r[2], 0) + 1
    assert max(per.values()) <= 3  # per-speaker cap on train only
    assert all(len([r for r in splits[s] if r[2] == spk]) == 5 for s in ("dev", "test")
               for spk in {r[2] for r in splits[s]})


def test_commonvoice_accent_uses_official_disjoint_splits(tmp_path):
    src = tmp_path / "cv_sa"
    (src / "clips").mkdir(parents=True)
    head = "client_id\tpath\tsentence\tgender\taccents\n"
    acc = "India and South Asia (India, Pakistan, Sri Lanka)"
    def tsv(name, spk, n):
        (src / f"{name}.tsv").write_text(head + "".join(
            f"{spk}{'x' * 16}\t{name}{k}.mp3\tSome Words {k}\t\t{acc}\n" for k in range(n)), encoding="utf-8")
    tsv("train", "a", 5)
    tsv("dev", "b", 2)
    tsv("test", "c", 3)
    splits = prep.from_commonvoice_accent(src, "India and South Asia", max_per_speaker=4)
    assert {k: len(v) for k, v in splits.items()} == {"train": 4, "dev": 2, "test": 3}
    assert splits["test"][0][1] == "some words 0"
    tsv("test", "a", 1)  # a train speaker in test -> refused
    with pytest.raises(SystemExit):
        prep.from_commonvoice_accent(src, "India and South Asia")
