import io

import vortex_collection_helper as vch


def test_log_survives_a_console_that_cannot_encode_the_mod_name(tmp_path, monkeypatch):
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")
    monkeypatch.setattr(vch.sys, "stdout", out)
    path = tmp_path / "run.log"
    log = vch.make_logger(str(path))

    log("mod 3/9: \u65e5\u672c\u8a9e Overhaul \u2014 \U0001f525")

    assert "\u65e5\u672c\u8a9e Overhaul \u2014 \U0001f525" in path.read_text(encoding="utf-8")
    out.flush()
    assert b"Overhaul" in out.buffer.getvalue()
