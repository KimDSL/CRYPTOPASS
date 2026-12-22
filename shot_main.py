"""Ouvre l'application et capture des ecrans pour verification visuelle.

Usage : .venv/bin/python shot_main.py
Les PNG sont ecrits dans /mnt/c/Users/JERRY DON/AppData/Local/Temp/cryptopass_shots/
"""

import os

os.environ["KIVY_NO_ARGS"] = "1"

import main  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402

OUT = "/mnt/c/Users/JERRY DON/AppData/Local/Temp/cryptopass_shots"
os.makedirs(OUT, exist_ok=True)

app = main.LARACRYPTApp()

SCREENS = ["welcome", "features", "register", "pin", "biometric", "done",
           "vault"]


def snap(dt):
    index = snap.i
    if index >= len(SCREENS):
        Window.close()
        return
    name = SCREENS[index]
    app.sm.current = name
    Clock.schedule_once(lambda _dt: Window.screenshot(
        name=os.path.join(OUT, f"{index:02d}_{name}.png")), 0.8)
    snap.i += 1


snap.i = 0
Clock.schedule_interval(snap, 2.0)
app.run()
print("SHOTS_DONE")
