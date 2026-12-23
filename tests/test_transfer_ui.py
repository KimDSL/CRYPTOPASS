from types import SimpleNamespace

import main


class Text:
    def __init__(self):
        self.text = ""
        self.color = None


def import_screen(gallery=True):
    return SimpleNamespace(
        tid=None,
        total=None,
        collected={},
        _gallery_import=gallery,
        status=Text(),
        lbl_progress=Text(),
        pwd_field={"row": SimpleNamespace(height=0)},
        btn_decrypt=SimpleNamespace(opacity=0, disabled=True, height=0),
    )


def test_gallery_fragment_does_not_schedule_camera(monkeypatch):
    scheduled = []
    monkeypatch.setattr(main, "dp", lambda value: value)
    monkeypatch.setattr(
        main.Clock, "schedule_once",
        lambda *args: scheduled.append(args),
    )
    screen = import_screen(gallery=True)

    main.TransferImportScreen.collect_fragment(
        screen, {"tid": "ABC", "total": 2, "seq": 0, "data": "x"})

    assert scheduled == []
    assert screen.tid == "ABC"
    assert screen.total == 2


def test_single_fragment_enables_decrypt_without_camera(monkeypatch):
    scheduled = []
    monkeypatch.setattr(main, "dp", lambda value: value)
    monkeypatch.setattr(
        main.Clock, "schedule_once",
        lambda *args: scheduled.append(args),
    )
    screen = import_screen(gallery=True)

    main.TransferImportScreen.collect_fragment(
        screen, {"tid": "ABC", "total": 1, "seq": 0, "data": "x"})

    assert scheduled == []
    assert screen.btn_decrypt.disabled is False


def test_scanner_gallery_mode_does_not_start_camera(monkeypatch):
    events = []
    screen = SimpleNamespace(
        status=Text(),
        auto_import=True,
        _stop_camera=lambda: events.append("stopped"),
    )
    monkeypatch.setattr(
        main.Clock, "schedule_once",
        lambda callback, delay: events.append(("scheduled", delay)),
    )

    main.ScannerScreen.on_pre_enter(screen)

    assert events[0] == "stopped"
    assert events[1] == ("scheduled", 0.3)
    assert screen.auto_import is False


def test_android_import_stops_camera_before_picker(monkeypatch):
    import kivy.utils
    from mobile import android_utils

    events = []
    screen = SimpleNamespace(
        _stop_camera=lambda: events.append("stopped"),
    )
    screen._on_gallery_bytes = lambda data, error=None: None
    monkeypatch.setattr(kivy.utils, "platform", "android")
    monkeypatch.setattr(
        android_utils, "pick_image",
        lambda callback: events.append("picker"),
    )

    main.ScannerScreen.open_filechooser(screen, None)

    assert events == ["stopped", "picker"]
