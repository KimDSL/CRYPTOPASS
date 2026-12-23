"""Utilitaires Android : sélection d'une image via le système.

La galerie est ouverte avec ACTION_OPEN_DOCUMENT : aucune permission de
stockage n'est nécessaire. L'URI retournée est lue via ContentResolver
et un descripteur de fichier, puis décodée en Python.
"""

import os

from kivy.logger import Logger
from kivy.utils import platform

REQUEST_CODE = 4242
_listener = None


def is_android():
    return platform == "android"


def pick_image(callback):
    """Ouvre le sélecteur d'images ; callback(octets ou None)."""
    global _listener
    if not is_android():
        callback(None, None)
        return
    try:
        from jnius import PythonJavaClass, autoclass, java_method

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Activity = autoclass("android.app.Activity")
        activity = PythonActivity.mActivity

        class ResultListener(PythonJavaClass):
            __javainterfaces__ = (
                "org.kivy.android.PythonActivity$ActivityResultListener",
            )

            def __init__(self):
                super().__init__()

            @java_method("(ILandroid/content/Intent;)V")
            def onActivityResult(self, request_code, result_code, data):
                if request_code != REQUEST_CODE:
                    return
                try:
                    if result_code != Activity.RESULT_OK or data is None:
                        callback(None, None)
                        return
                    uri = data.getData()
                    if uri is None:
                        callback(None, None)
                        return
                    resolver = activity.getContentResolver()
                    pfd = resolver.openFileDescriptor(uri, "r")
                    fd = os.dup(pfd.getFd())
                    pfd.close()
                    with os.fdopen(fd, "rb") as handle:
                        callback(handle.read(), None)
                except Exception as error:
                    Logger.exception("Lecture de l'URI: %s", error)
                    callback(None, error)

        _listener = ResultListener()
        activity.registerActivityResultListener(_listener)
        intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
        intent.setType("image/*")
        activity.startActivityForResult(intent, REQUEST_CODE)
    except Exception as error:
        Logger.exception("Ouverture de la galerie: %s", error)
        callback(None, error)
