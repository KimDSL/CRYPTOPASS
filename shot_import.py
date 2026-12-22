import os
os.environ["KIVY_NO_ARGS"] = "1"
import main
import mobile.qr_bridge as qr_bridge
from kivy.clock import Clock
from kivy.core.window import Window

OUT = "/mnt/c/Users/JERRY DON/AppData/Local/Temp/cryptopass_shots"
app = main.LARACRYPTApp()

def snap(dt):
    if snap.i == 0:
        acc = app.db.get_account(1)
        share = qr_bridge.build_share_payload(acc)
        blob = qr_bridge.encrypt_payload(share, "capture")
        p = app.sm.get_screen("account_import")
        p.open_payload(share)
        app.sm.current = "account_import"
    elif snap.i == 1:
        Window.screenshot(name=os.path.join(OUT, "60_import_preview.png"))
        Window.close()
        return
    snap.i += 1

snap.i = 0
Clock.schedule_interval(snap, 1.5)
app.run()
