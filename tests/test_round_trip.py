import vortex_collection_helper as vch


class FakeBrowser:
    def __init__(self, statuses):
        self.statuses = list(statuses)
        self.calls = 0
        self.logins = 0

    def do_download(self, _url, _log):
        self.calls += 1
        return self.statuses.pop(0)

    def ensure_login(self, _log):
        self.logins += 1


def run(statuses, handoff, monkeypatch):
    monkeypatch.setattr(vch, "saw_handoff", lambda _mark, _key: handoff)
    monkeypatch.setattr(vch.time, "sleep", lambda _s: None)
    browser = FakeBrowser(statuses)
    status = vch.browser_round_trip(browser, "u", (1, 2), (0, 0.0), lambda _m: None, retry_wait=0)
    return status, browser


def test_ok_first_time(monkeypatch):
    status, browser = run(["ok"], False, monkeypatch)
    assert status == "ok" and browser.calls == 1


def test_uncertain_resolved_by_log(monkeypatch):
    assert run(["uncertain"], True, monkeypatch)[0] == "ok"
    assert run(["uncertain"], False, monkeypatch)[0] == "no-button"


def test_uncertain_after_login_retry_is_resolved(monkeypatch):
    status, browser = run(["login", "uncertain"], True, monkeypatch)
    assert status == "ok"
    assert browser.logins == 1 and browser.calls == 2


def test_uncertain_after_rate_limit_retry_is_resolved(monkeypatch):
    status, browser = run(["rate-limited", "uncertain"], True, monkeypatch)
    assert status == "ok" and browser.calls == 2


def test_login_then_rate_limit_then_ok(monkeypatch):
    status, browser = run(["login", "challenge", "ok"], False, monkeypatch)
    assert status == "ok" and browser.calls == 3


def test_persistent_failure_is_returned(monkeypatch):
    status, _ = run(["rate-limited", "rate-limited"], False, monkeypatch)
    assert status == "rate-limited"


def test_wait_handoff_without_key_returns_immediately(monkeypatch):
    slept = []
    monkeypatch.setattr(vch.time, "sleep", slept.append)
    assert vch.wait_handoff((0, 0.0), None, 30, lambda _m: None) is False
    assert slept == []
