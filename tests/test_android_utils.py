import sys
import types

import kivy.clock

from mobile import android_utils


def test_gallery_permission_callback_is_scheduled_on_ui(monkeypatch):
    monkeypatch.setattr(android_utils, "is_android", lambda: True)
    monkeypatch.setattr(android_utils, "gallery_permission", lambda: "permission")
    monkeypatch.setattr(
        android_utils, "list_images",
        lambda: [("content://image", "photo")],
    )

    permissions = types.ModuleType("android.permissions")
    permissions.check_permission = lambda permission: False
    permissions.request_permissions = (
        lambda perms, callback: callback(perms, [1]))
    android = types.ModuleType("android")
    android.permissions = permissions
    monkeypatch.setitem(sys.modules, "android", android)
    monkeypatch.setitem(sys.modules, "android.permissions", permissions)

    scheduled = []
    monkeypatch.setattr(
        kivy.clock.Clock, "schedule_once",
        lambda callback, timeout: scheduled.append(callback),
    )
    received = []
    android_utils.open_gallery(
        lambda images, error: received.append((images, error)))

    assert received == []
    assert len(scheduled) == 1
    scheduled[0](0)
    assert received == [([("content://image", "photo")], None)]
