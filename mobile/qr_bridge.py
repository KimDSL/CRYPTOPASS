"""Pont QR — génération et lecture des codes d'enrôlement.

Génération : images PNG via `qrcode` + `pypng` (100 % Python, aucune
dépendance native). Lecture : pyzbar si un décodeur est disponible ;
sinon l'application bascule sur la saisie manuelle de la clé, chemin
de repli garanti sur Android.

Charge utile (JSON) :
  {"v": 1, "service": "...", "identifiant": "...", "algo": "RSA",
   "keys": {…clés de simulation…}}
"""

import json
import os

PAYLOAD_VERSION = 1


# ----------------------------------------------------------------------
# Génération
# ----------------------------------------------------------------------

def _log_exception(context, error):
    """Écrit l'erreur dans les logs Kivy (logcat sur Android)."""
    try:
        from kivy.logger import Logger
        Logger.exception("%s: %s", context, error)
    except Exception:
        pass


def encode_payload_png(payload: dict, out_path: str) -> str:
    """Écrit le code QR du payload dans out_path (PNG). Renvoie le chemin."""
    try:
        from qrcode.main import QRCode
        from qrcode.constants import ERROR_CORRECT_M

        try:
            from qrcode.image.pypng import PymPNGImage
            image_factory = PymPNGImage
        except ImportError:
            image_factory = None

        qr = QRCode(error_correction=ERROR_CORRECT_M, border=3, box_size=8)
        qr.add_data(json.dumps(payload, separators=(",", ":")))
        qr.make(fit=True)

        if image_factory is not None:
            image = qr.make_image(image_factory=image_factory)
            image.save(out_path)
        else:
            # Dernier recours : qrcode écrit alors un PNG via PIL si présent.
            image = qr.make_image()
            image.save(out_path)
    except Exception as error:
        _log_exception("encode_payload_png", error)
        raise

    return out_path


def build_enrollment_payload(service: str, identifiant: str, algo: str,
                             keys: dict) -> dict:
    return {
        "v": PAYLOAD_VERSION,
        "service": service,
        "identifiant": identifiant,
        "algo": algo,
        "keys": keys,
    }


def build_share_payload(account: dict) -> dict:
    """Payload de partage : configuration complete d'un compte."""
    return {
        "v": PAYLOAD_VERSION,
        "type": "share",
        "id": account["id"],
        "service": account["service"],
        "identifiant": account["identifiant"],
        "algo": account["algo"],
        "keys": account["keys"],
    }


KDF_ITERATIONS = 200_000


def encrypt_payload(payload: dict, password: str, kind: str = "share-enc") -> dict:
    """Chiffre un payload avec un mot de passe (Fernet + PBKDF2).

    Chiffrement authentifie : toute modification du QR code sera
    detectee au dechiffrement. kind distingue les usages
    ("share-enc" pour un partage, "transfer-enc" pour un transfert).
    """
    import base64
    from hashlib import pbkdf2_hmac

    from cryptography.fernet import Fernet

    if not password:
        raise ValueError("Le mot de passe de partage est requis.")
    salt = os.urandom(16)
    key = pbkdf2_hmac("sha256", password.encode("utf-8"), salt,
                      KDF_ITERATIONS)
    data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    token = Fernet(base64.urlsafe_b64encode(key)).encrypt(data)
    return {
        "v": PAYLOAD_VERSION,
        "type": kind,
        "kdf": "PBKDF2-HMAC-SHA256",
        "iterations": KDF_ITERATIONS,
        "salt": salt.hex(),
        "token": token.decode("ascii"),
    }


def decrypt_payload(blob: dict, password: str,
                    kinds=("share-enc",), label=None) -> dict:
    """Dechiffre un partage ou un transfert. ValueError si probleme."""
    import base64
    from hashlib import pbkdf2_hmac

    from cryptography.fernet import Fernet, InvalidToken

    if label is None:
        label = ("transfert" if kinds == ("transfer-enc",)
                 else "partage")
    if not isinstance(blob, dict) or blob.get("type") not in kinds:
        raise ValueError(
            "Ce QR code n'est pas un " + label
            + " LARACRYPT chiffre.")
    try:
        salt = bytes.fromhex(blob["salt"])
        iterations = int(blob.get("iterations", KDF_ITERATIONS))
        token = blob["token"].encode("ascii")
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("QR code de partage invalide.") from error
    key = pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    fernet = Fernet(base64.urlsafe_b64encode(key))
    try:
        data = fernet.decrypt(token)
    except InvalidToken as error:
        raise ValueError(
            "Mot de passe de " + label + " incorrect.") from error
    try:
        payload = json.loads(data.decode("utf-8"))
    except Exception as error:
        raise ValueError("Contenu du partage illisible.") from error
    if not isinstance(payload, dict):
        raise ValueError("Contenu du partage illisible.")
    if payload.get("type") in ("transfer", "backup"):
        # Les comptes et leurs algorithmes sont valides par
        # transfer.decrypt_transfer et backup.open_backup.
        return payload
    if payload.get("algo") not in ("RSA", "ELGAMAL", "KNAPSACK"):
        raise ValueError("Algorithme inconnu dans le partage.")
    return payload


# ----------------------------------------------------------------------
# Lecture
# ----------------------------------------------------------------------

def has_decoder() -> bool:
    """True si pyzbar est utilisable sur la plateforme courante."""
    try:
        import pyzbar.pyzbar  # noqa: F401
        return True
    except Exception:
        return False


def decode_image_bytes(data: bytes):
    """Décode un QR depuis les octets d'une image. Payload ou None."""
    if not data:
        return None
    try:
        from io import BytesIO
        from PIL import Image
        from pyzbar.pyzbar import decode
    except Exception:
        return None

    try:
        with Image.open(BytesIO(data)) as image:
            results = decode(image.convert("RGB"))
    except Exception as error:
        _log_exception("decode_image_bytes", error)
        return None

    for result in results:
        payload = parse_any_payload(result.data)
        if payload is not None:
            return payload
    return None


def decode_image_file(image_path: str):
    """Décode un QR depuis un fichier image. Renvoie le payload ou None."""
    try:
        with open(image_path, "rb") as handle:
            return decode_image_bytes(handle.read())
    except Exception:
        return None


def parse_any_payload(raw):
    """Renvoie le dict JSON de version connue, sans valider les champs.

    Sert à router un QR lu : enrôlement direct ou partage chiffré
    (type "share-enc"). Renvoie None si ce n'est pas du JSON valable.
    """
    try:
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        payload = json.loads(raw)
    except Exception:
        return None
    if isinstance(payload, dict) and payload.get("v") == PAYLOAD_VERSION:
        return payload
    return None


def parse_payload(raw) -> dict:
    """Valide et renvoie le payload JSON d'enrôlement, sinon None."""
    try:
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        payload = json.loads(raw)
    except Exception:
        return None

    if not isinstance(payload, dict):
        return None
    if payload.get("v") != PAYLOAD_VERSION:
        return None
    if not payload.get("service"):
        return None
    if payload.get("algo") not in ("RSA", "ELGAMAL", "KNAPSACK"):
        return None
    if not isinstance(payload.get("keys"), dict):
        return None

    return payload


def safe_filename(service: str) -> str:
    keep = [c if c.isalnum() or c in "-_" else "_" for c in service]
    return "".join(keep) or "compte"
