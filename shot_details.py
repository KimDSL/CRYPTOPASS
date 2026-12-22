"""Capture les ecrans 20 (details) et 21 (modification) pour verification."""
import os

os.environ["KIVY_NO_ARGS"] = "1"

import main  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402

OUT = "/mnt/c/Users/JERRY DON/AppData/Local/Temp/cryptopass_shots"
os.makedirs(OUT, exist_ok=True)

app = main.LARACRYPTApp()


def snap(dt):
    i = snap.i
    if i == 0:
        app.sm.current = "vault"
    elif i == 1:
        Window.screenshot(name=os.path.join(OUT, "20_vault.png"))
        accounts = app.db.list_accounts()
        if not accounts:
            print("NO_ACCOUNTS")
            Window.close()
            return
        app.sm.get_screen("account_details").open_account(accounts[0]["id"])
        app.sm.current = "account_details"
    elif i == 2:
        Window.screenshot(name=os.path.join(OUT, "21_details.png"))
        acc = app.db.list_accounts()[0]
        app.sm.get_screen("account_edit").open_account(acc["id"])
        app.sm.current = "account_edit"
    elif i == 3:
        Window.screenshot(name=os.path.join(OUT, "22_edit.png"))
        Window.close()
        return
    snap.i += 1


snap.i = 0
Clock.schedule_interval(snap, 2.0)
app.run()
print("SHOTS_DONE")
