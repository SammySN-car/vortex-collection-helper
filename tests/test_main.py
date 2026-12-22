import pytest

import vortex_collection_helper as vch


class FakeBridge:
    instances = []

    def __init__(self, _port):
        self.evaluated = []
        FakeBridge.instances.append(self)

    def connect(self):
        return self

    def ensure_hook(self):
        return "installed"

    def js(self, expr, timeout=30):
        self.evaluated.append(expr)


class BrowserInUse:
    def __init__(self, profile, _channel):
        self.profile = profile
        self.closed = False

    def start(self):
        raise RuntimeError("the browser profile is already open")

    def close(self):
        self.closed = True


@pytest.fixture
def patched(monkeypatch, tmp_path):
    FakeBridge.instances.clear()
    logged = []
    monkeypatch.setattr(vch, "make_logger", lambda _p: logged.append)
    monkeypatch.setattr(vch, "port_open", lambda _p: True)
    monkeypatch.setattr(vch, "VortexBridge", FakeBridge)
    monkeypatch.setattr(vch.sys, "argv", ["vch", "--vortex-exe", "Vortex.exe",
                                          "--profile", str(tmp_path / "profile")])
    return logged


def test_hook_is_restored_when_browser_cannot_start(patched, monkeypatch):
    monkeypatch.setattr(vch, "BrowserSide", BrowserInUse)
    assert vch.main() == 1
    bridge = FakeBridge.instances[0]
    assert vch.JS_UNHOOK in bridge.evaluated
    assert any("already open" in line for line in patched)


def test_unreachable_renderer_exits_cleanly(patched, monkeypatch):
    class NoPage(FakeBridge):
        def connect(self):
            raise RuntimeError("Vortex is reachable but exposes no page target")

    monkeypatch.setattr(vch, "VortexBridge", NoPage)
    assert vch.main() == 1
    assert any("could not attach" in line for line in patched)
