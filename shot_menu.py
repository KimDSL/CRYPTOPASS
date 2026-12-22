"""Capture l'accueil et le menu lateral ouvert pour verification visuelle."""

import os

os.environ["KIVY_NO_ARGS"] = "1"

import main  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402

OUT = "/mnt/c/Users/JERRY DON/AppData/Local/Temp/cryptopass_shots"
os.makedirs(OUT, exist_ok=True)

app = main.LARACRYPTApp()


def snap(dt):
    name = snap.step
    if name == "vault":
        app.sm.current = "vault"
        Clock.schedule_once(lambda _dt: Window.screenshot(
            name=os.path.join(OUT, "10_home.png")), 1.0)
    elif name == "menu":
        vault = app.sm.get_screen("vault")
        vault.open_menu(None)
        Clock.schedule_once(lambda _dt: Window.screenshot(
            name=os.path.join(OUT, "11_menu.png")), 0.6)
    else:
        Window.close()
        return
    snap.step = {"vault": "menu", "menu": "stop"}[name]


snap.step = "vault"
Clock.schedule_interval(snap, 2.5)
app.run()
print("SHOTS_DONE")
