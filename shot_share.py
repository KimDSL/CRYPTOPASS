import os
os.environ["KIVY_NO_ARGS"] = "1"
import main
from kivy.clock import Clock
from kivy.core.window import Window

OUT = "/mnt/c/Users/JERRY DON/AppData/Local/Temp/cryptopass_shots"
app = main.LARACRYPTApp()

def snap(dt):
    i = snap.i
    if i == 0:
        app.sm.current = "vault"
    elif i == 1:
        acc = app.db.list_accounts()[0]
        d = app.sm.get_screen("account_details")
        d.open_account(acc["id"])
        app.sm.current = "account_details"
    elif i == 2:
        acc = app.db.list_accounts()[0]
        s = app.sm.get_screen("account_share")
        s.open_account(acc["id"])
        s.pwd_field["input"].text = "mot-de-passe-test"
        s.pwd_field2["input"].text = "mot-de-passe-test"
        s.on_generate()
        s.pwd_field["input"].text = ""
        s.pwd_field2["input"].text = ""
        app.sm.current = "account_share"
    elif i == 3:
        Window.screenshot(name=os.path.join(OUT, "40_share0001.png"))
        Window.close()
        return
    snap.i += 1

snap.i = 0
Clock.schedule_interval(snap, 1.5)
app.run()
print("SHOTS_DONE")
