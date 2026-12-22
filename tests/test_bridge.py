import json

import pytest
import websocket

import vortex_collection_helper as vch


class DeadSocket:
    def settimeout(self, _t):
        pass

    def send(self, _data):
        raise websocket.WebSocketTimeoutException("timed out")


class GoodSocket:
    def __init__(self):
        self.sent = []

    def settimeout(self, _t):
        pass

    def send(self, data):
        self.sent.append(json.loads(data))

    def recv(self):
        mid = self.sent[-1]["id"]
        return json.dumps({"id": mid, "result": {"result": {"value": "ok"}}})


def test_js_retries_once_then_raises():
    bridge = vch.VortexBridge(9222)
    connects = []

    def connect():
        connects.append(1)
        bridge.ws = DeadSocket()
        return bridge

    bridge.connect = connect
    bridge.ws = DeadSocket()
    with pytest.raises(websocket.WebSocketException):
        bridge.js("1")
    assert len(connects) == 1


def test_js_reconnects_after_one_failure():
    bridge = vch.VortexBridge(9222)

    def connect():
        bridge.ws = GoodSocket()
        return bridge

    bridge.connect = connect
    bridge.ws = DeadSocket()
    assert bridge.js("1") == "ok"
