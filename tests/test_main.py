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


class ScriptedBridge(FakeBridge):
    """Vortex whose prompt comes from `prompts(bridge)` and whose URL is fixed."""

    def __init__(self, port, prompts, url):
        super().__init__(port)
        self.prompts = prompts
        self.url = url
        self.skips = 0

    def prompt(self):
        return self.prompts(self)

    def take_urls(self):
        return [self.url] if self.url else []

    def click_download_manually(self):
        return "clicked"

    def click_skip_mod(self):
        self.skips += 1
        return "clicked"


class FailingBrowser:
    def __init__(self, profile, _channel):
        self.profile = profile

    def start(self):
        pass

    def ensure_login(self, _log):
        pass

    def do_download(self, _url, _log):
        return "no-button"

    def close(self):
        pass


def run_scripted(monkeypatch, prompts, url):
    made = []

    def make(port):
        made.append(ScriptedBridge(port, prompts, url))
        return made[-1]

    monkeypatch.setattr(vch, "VortexBridge", make)
    monkeypatch.setattr(vch, "BrowserSide", FailingBrowser)
    monkeypatch.setattr(vch.time, "sleep", lambda _s: None)
    monkeypatch.setattr(vch.sys, "argv", vch.sys.argv + ["--on-failure", "skip", "--idle-exit", "4"])
    rc = vch.main()
    return rc, made[0]


def test_run_ends_on_idle_even_if_every_mod_failed(patched, monkeypatch):
    # One prompt that yields no URL, then Vortex goes quiet. Nothing was
    # installed, but the run must still end after --idle-exit.
    calls = []

    def prompts(_bridge):
        calls.append(1)
        return {"hasPrompt": len(calls) == 1, "index": 1, "total": 1}

    rc, _ = run_scripted(monkeypatch, prompts, None)
    assert rc == 0
    assert any("run looks finished" in line for line in patched)


def test_failing_mod_is_skipped_although_index_flickers(patched, monkeypatch):
    # The same mod+file keeps failing while the dialog index alternates.
    calls = []

    def prompts(bridge):
        calls.append(1)
        return {"hasPrompt": bridge.skips == 0, "index": len(calls) % 2 + 1, "total": 9}

    rc, bridge = run_scripted(monkeypatch, prompts, "nxm://game/mods/5/files/6?key=k")
    assert rc == 0
    assert bridge.skips == 1
    assert any("5 attempts on mod" in line for line in patched)
