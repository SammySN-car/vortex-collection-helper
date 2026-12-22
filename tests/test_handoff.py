import os

import pytest

import vortex_collection_helper as vch


@pytest.mark.parametrize("url, expected", [
    ("nxm://skyrimspecialedition/mods/266/files/1000?key=abc&expires=1", (266, 1000)),
    ("https://www.nexusmods.com/skyrimspecialedition/mods/266?tab=files&file_id=1000&nmm=1", (266, 1000)),
    ("https://www.nexusmods.com/skyrimspecialedition/mods/266/?tab=files&file_id=1000", (266, 1000)),
    ("https://www.nexusmods.com/skyrimspecialedition/mods/266#?tab=files&file_id=1000", (266, 1000)),
    ("https://www.nexusmods.com/skyrimspecialedition/mods/266?tab=files", None),
    ("https://www.nexusmods.com/skyrimspecialedition/mods/2661/files", None),
    ("", None),
    (None, None),
])
def test_mod_key(url, expected):
    assert vch.mod_key(url) == expected


LINE = '[RENDERER] handling url {"url":"nxm://skyrimspecialedition/mods/%d/files/%d?key=k"}\n'


@pytest.fixture
def vortex_log(tmp_path, monkeypatch):
    path = tmp_path / "vortex.log"
    path.write_text("startup\n", encoding="utf-8")
    monkeypatch.setattr(vch, "VORTEX_LOG", str(path))
    return path


def test_saw_handoff_only_after_mark(vortex_log):
    with open(vortex_log, "a", encoding="utf-8") as fh:
        fh.write(LINE % (266, 1000))
    mark = vch.log_mark()
    assert not vch.saw_handoff(mark, (266, 1000))
    with open(vortex_log, "a", encoding="utf-8") as fh:
        fh.write(LINE % (266, 1000))
    assert vch.saw_handoff(mark, (266, 1000))
    assert not vch.saw_handoff(mark, (266, 1001))


def test_saw_handoff_rereads_truncated_log(vortex_log):
    vortex_log.write_text("x" * 5000, encoding="utf-8")
    mark = vch.log_mark()
    # Vortex rewrote the file in place: now shorter than the saved offset.
    with open(vortex_log, "w", encoding="utf-8") as fh:
        fh.write(LINE % (7, 8))
    os.utime(vortex_log)
    assert vch.saw_handoff(mark, (7, 8))


def test_saw_handoff_without_key_or_log(vortex_log, monkeypatch):
    assert not vch.saw_handoff(vch.log_mark(), None)
    monkeypatch.setattr(vch, "VORTEX_LOG", str(vortex_log) + ".missing")
    assert vch.log_mark() == (0, 0.0)
    assert not vch.saw_handoff((0, 0.0), (1, 2))
