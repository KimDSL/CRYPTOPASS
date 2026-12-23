import sys
import types

import kivy.clock

from mobile import android_utils


class FakeIntent:
    ACTION_OPEN_DOCUMENT = "open-document"
    CATEGORY_OPENABLE = "openable"

    def __init__(self, action):
        self.action = action
        self.categories = []
        self.mime_type = None

    def addCategory(self, category):
        self.categories.append(category)

    def setType(self, mime_type):
        self.mime_type = mime_type


class FakeAndroidActivity:
    RESULT_OK = -1

    def __init__(self):
        self.started = []

    def startActivityForResult(self, intent, request_code):
        self.started.append((intent, request_code))


class FakeUri:
    def toString(self):
        return "content://image/1"


class FakeResult:
    def getData(self):
        return FakeUri()


def run_scheduled(scheduled):
    while scheduled:
        scheduled.pop(0)(0)


def install_android(monkeypatch):
    scheduled = []
    listeners = {}
    client = FakeAndroidActivity()

    activity_module = types.ModuleType("android.activity")
    activity_module.bind = lambda **kwargs: listeners.update(kwargs)
    activity_module.unbind = lambda **kwargs: listeners.clear()
    android_module = types.ModuleType("android")
    android_module.activity = activity_module

    def autoclass(name):
        if name == "android.content.Intent":
            return FakeIntent
        if name == "android.app.Activity":
            return FakeAndroidActivity
        raise AssertionError(name)

    jnius_module = types.ModuleType("jnius")
    jnius_module.autoclass = autoclass

    monkeypatch.setattr(android_utils, "is_android", lambda: True)
    monkeypatch.setattr(android_utils, "_activity", lambda: client)
    monkeypatch.setattr(
        android_utils, "read_image", lambda uri: b"image"
    )
    monkeypatch.setitem(sys.modules, "android", android_module)
    monkeypatch.setitem(sys.modules, "android.activity", activity_module)
    monkeypatch.setitem(sys.modules, "jnius", jnius_module)
    monkeypatch.setattr(
        kivy.clock.Clock, "schedule_once",
        lambda callback, timeout: scheduled.append(callback),
    )
    return scheduled, listeners, client


def test_pick_image_opens_system_picker_and_returns_bytes(monkeypatch):
    scheduled, listeners, client = install_android(monkeypatch)
    received = []

    android_utils.pick_image(
        lambda data, error: received.append((data, error))
    )
    run_scheduled(scheduled)

    assert len(client.started) == 1
    intent, request_code = client.started[0]
    assert request_code == android_utils.REQUEST_CODE
    assert intent.action == FakeIntent.ACTION_OPEN_DOCUMENT
    assert intent.categories == [FakeIntent.CATEGORY_OPENABLE]
    assert intent.mime_type == "image/*"
    assert "on_activity_result" in listeners

    result_callback = listeners["on_activity_result"]
    result_callback(999, FakeAndroidActivity.RESULT_OK, FakeResult())
    assert scheduled == []

    result_callback(
        android_utils.REQUEST_CODE,
        FakeAndroidActivity.RESULT_OK,
        FakeResult(),
    )
    run_scheduled(scheduled)

    assert received == [(b"image", None)]
    assert listeners == {}


def test_pick_image_cancellation_returns_none(monkeypatch):
    scheduled, listeners, client = install_android(monkeypatch)
    received = []

    android_utils.pick_image(
        lambda data, error: received.append((data, error))
    )
    run_scheduled(scheduled)
    result_callback = listeners["on_activity_result"]
    result_callback(android_utils.REQUEST_CODE, 0, None)
    run_scheduled(scheduled)

    assert received == [(None, None)]
    assert listeners == {}


def test_pick_image_launch_error_is_reported(monkeypatch):
    scheduled, listeners, client = install_android(monkeypatch)
    received = []

    def fail(intent, request_code):
        raise RuntimeError("boom")

    client.startActivityForResult = fail
    android_utils.pick_image(
        lambda data, error: received.append((data, error))
    )
    run_scheduled(scheduled)

    assert len(received) == 1
    assert received[0][0] is None
    assert isinstance(received[0][1], RuntimeError)
    assert listeners == {}
