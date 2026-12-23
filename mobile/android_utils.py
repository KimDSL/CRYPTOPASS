"""Utilitaires Android : galerie via MediaStore et permissions."""

from kivy.logger import Logger
from kivy.utils import platform


def is_android():
    return platform == "android"


def _activity():
    from jnius import autoclass
    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    return PythonActivity.mActivity


def gallery_permission():
    from android.permissions import Permission
    from jnius import autoclass
    try:
        sdk = autoclass("android.os.Build$VERSION").SDK_INT
    except Exception:
        sdk = 0
    if sdk >= 33:
        return Permission.READ_MEDIA_IMAGES
    return Permission.READ_EXTERNAL_STORAGE


def list_images(limit=50):
    """Retourne [(uri, nom)] des images récentes via MediaStore."""
    from jnius import autoclass
    Uri = autoclass("android.net.Uri")
    resolver = _activity().getContentResolver()
    uri = Uri.parse("content://media/external/images/media")
    cursor = resolver.query(uri, None, None, None, "date_added DESC")
    images = []
    try:
        if cursor is None:
            return images
        id_index = cursor.getColumnIndex("_id")
        name_index = cursor.getColumnIndex("_display_name")
        count = 0
        while cursor.moveToNext() and count < limit:
            image_id = cursor.getLong(id_index)
            name = cursor.getString(name_index)
            image_uri = ("content://media/external/images/media/"
                         + str(image_id))
            images.append((image_uri, name or image_uri))
            count += 1
    finally:
        if cursor is not None:
            cursor.close()
    return images


def read_image(uri):
    """Lit les octets d'une image content:// via ContentResolver."""
    import os
    from jnius import autoclass
    Uri = autoclass("android.net.Uri")
    pfd = _activity().getContentResolver().openFileDescriptor(
        Uri.parse(uri), "r")
    fd = os.dup(pfd.getFd())
    pfd.close()
    with os.fdopen(fd, "rb") as handle:
        return handle.read()


def open_gallery(callback):
    """Demande la permission puis appelle callback(images, error) sur l'UI."""
    if not is_android():
        callback([], None)
        return

    from kivy.clock import mainthread

    @mainthread
    def dispatch(images, error):
        callback(images, error)

    try:
        from android.permissions import check_permission, request_permissions
        permission = gallery_permission()
        if check_permission(permission):
            dispatch(list_images(), None)
            return

        def on_result(permissions, grants):
            if grants and all(grants):
                try:
                    images = list_images()
                except Exception as error:
                    Logger.exception("Liste galerie: %s", error)
                    dispatch([], error)
                else:
                    dispatch(images, None)
            else:
                dispatch([], PermissionError("Permission galerie refusée"))

        request_permissions([permission], on_result)
    except Exception as error:
        Logger.exception("Ouverture galerie: %s", error)
        dispatch([], error)
