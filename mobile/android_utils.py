"""Utilitaires Android : sélection d’une image via le système.

ACTION_OPEN_DOCUMENT ouvre le sélecteur Android sans permission de
stockage. L’URI retournée est lue via ContentResolver.
"""

import os

from kivy.logger import Logger
from kivy.utils import platform

REQUEST_CODE = 4242


def is_android():
    return platform == "android"


def _activity():
    from jnius import autoclass
    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    return PythonActivity.mActivity


def read_image(uri):
    """Lit les octets d’une image content:// via ContentResolver."""
    from jnius import autoclass
    Uri = autoclass("android.net.Uri")
    pfd = _activity().getContentResolver().openFileDescriptor(
        Uri.parse(uri), "r")
    if pfd is None:
        raise OSError("Impossible d’ouvrir l’image sélectionnée.")
    try:
        fd = os.dup(pfd.getFd())
    finally:
        pfd.close()
    with os.fdopen(fd, "rb") as handle:
        return handle.read()


def pick_image(callback):
    """Ouvre le sélecteur Android ; callback(octets, error) sur l’UI."""
    if not is_android():
        callback(None, None)
        return

    from kivy.clock import mainthread

    @mainthread
    def dispatch(data, error):
        callback(data, error)

    try:
        from android import activity
        from jnius import autoclass

        Intent = autoclass("android.content.Intent")
        Activity = autoclass("android.app.Activity")

        def on_activity_result(request_code, result_code, data):
            if request_code != REQUEST_CODE:
                return

            @mainthread
            def handle_result():
                try:
                    activity.unbind(on_activity_result=on_activity_result)
                    if result_code != Activity.RESULT_OK or data is None:
                        callback(None, None)
                        return
                    uri = data.getData()
                    if uri is None:
                        callback(
                            None,
                            ValueError("Aucune image retournée par Android."))
                        return
                    callback(read_image(uri.toString()), None)
                except Exception as error:
                    Logger.exception("Lecture de l’image: %s", error)
                    callback(None, error)

            handle_result()

        @mainthread
        def launch():
            try:
                activity.bind(on_activity_result=on_activity_result)
                intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
                intent.addCategory(Intent.CATEGORY_OPENABLE)
                intent.setType("image/*")
                _activity().startActivityForResult(intent, REQUEST_CODE)
            except Exception as error:
                try:
                    activity.unbind(on_activity_result=on_activity_result)
                except Exception:
                    pass
                Logger.exception("Ouverture du sélecteur: %s", error)
                dispatch(None, error)

        launch()
    except Exception as error:
        Logger.exception("Initialisation du sélecteur: %s", error)
        dispatch(None, error)
