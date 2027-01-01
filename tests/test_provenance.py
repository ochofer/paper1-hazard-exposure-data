"""Every hash a provenance record holds equals its file, for the files the repository holds.

Run from the repository root: python3 -m pytest tests.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "code"))
import check_provenance  # noqa: E402


def test_every_recorded_hash_equals_its_file():
    lines, mismatches = check_provenance.check()
    assert mismatches == [], "\n".join(lines)
    # the two records that hash another record are among those checked
    joined = "\n".join(lines)
    assert "upstream_provenance_09" in joined and "upstream_provenance_10" in joined


def test_a_changed_byte_is_a_mismatch(tmp_path):
    # a record that names a committed file with a wrong hash is reported, and nothing else is
    import json
    rec = {"script": "x", "inputs": {"panel": {"filename": "panel_exposure.csv", "bytes": 1,
                                                "sha256": "0" * 64}}}
    p = tmp_path / "RUN_PROVENANCE_x.json"
    p.write_text(json.dumps(rec))
    lines, mismatches = check_provenance.check([str(p)])
    assert mismatches == [("RUN_PROVENANCE_x.json", "panel", "panel_exposure.csv")]
    assert lines[-1].endswith("MISMATCH 1")


def test_a_file_behind_a_folder_link_is_compared(tmp_path, monkeypatch):
    # a recorded file behind a folder link is compared, a link back up the tree ends the walk, and a
    # file that stands nowhere is reported absent
    import hashlib
    import json
    root, elsewhere = tmp_path / "root", tmp_path / "elsewhere"
    (root / "data").mkdir(parents=True)
    elsewhere.mkdir()
    (elsewhere / "release.xlsx").write_bytes(b"a made-up release")
    os.symlink(str(elsewhere), str(root / "data" / "linked"))
    os.symlink(str(root / "data"), str(root / "data" / "loop"))
    rec = {"script": "x", "inputs": {
        "linked": {"filename": "release.xlsx", "bytes": 17,
                   "sha256": hashlib.sha256(b"a made-up release").hexdigest()},
        "absent": {"filename": "absent.xlsx", "bytes": 1, "sha256": "0" * 64}}}
    p = tmp_path / "RUN_PROVENANCE_x.json"
    p.write_text(json.dumps(rec))
    monkeypatch.setattr(check_provenance, "ROOT", str(root))
    lines, mismatches = check_provenance.check([str(p)])
    assert mismatches == []
    assert lines[1].endswith(" OK") and lines[2].endswith("NOT IN THE REPOSITORY")
    # a changed byte behind the link is a mismatch
    (elsewhere / "release.xlsx").write_bytes(b"a made-up releasE")
    lines, mismatches = check_provenance.check([str(p)])
    assert mismatches == [("RUN_PROVENANCE_x.json", "linked", "release.xlsx")]
