"""Transfert hors ligne de comptes entre deux appareils, par QR code.

Le transfert est chiffre et authentifie (ChaCha20 + HMAC-SHA256 (PBKDF2)).
La cle de chiffrement est derivee du mot de passe du coffre ou du code
PIN de l'ancien telephone. Le nouveau telephone doit saisir ce meme secret.

Le nouvel export produit un QR code unique contenant le blob chiffre et
compresse. Les anciens transferts decoupe en plusieurs fragments restent
lisibles afin de ne pas rendre les exports precedents inutilisables.

Le transfert contient les cles et parametres necessaires a la
regeneration des futurs codes, pas seulement les codes affiches.
"""

import base64
import json
import time
import uuid
import zlib

from mobile import qr_bridge

TRANSFER_VERSION = 1
TRANSFER_ENCODING = "zlib"
MAX_AGE_SEC = 24 * 3600


def create_transfer(accounts, password):
    """Chiffre les comptes et renvoie (tid, [fragment QR unique]).

    password : mot de passe du coffre ou code PIN de l'ancien telephone,
    utilise pour deriver la cle de chiffrement.
    """
    if not accounts:
        raise ValueError("Aucun compte selectionne pour le transfert.")
    if not password:
        raise ValueError(
            "Un mot de passe ou code PIN est requis pour chiffrer.")
    payload = {
        "v": TRANSFER_VERSION,
        "type": "transfer",
        "created": time.time(),
        "accounts": accounts,
    }
    blob = qr_bridge.encrypt_payload(
        payload, password, kind="transfer-enc", compress=True)
    raw = json.dumps(blob, separators=(",", ":")).encode("utf-8")
    data = base64.b64encode(zlib.compress(raw, 9)).decode("ascii")

    tid = uuid.uuid4().hex[:8].upper()
    fragment = {
        "v": TRANSFER_VERSION, "type": "transfer-part", "tid": tid,
        "seq": 0, "total": 1, "data": data,
        "encoding": TRANSFER_ENCODING,
    }
    return tid, [fragment]


def assemble_fragments(fragments):
    """Reassemble un transfert, y compris les anciens fragments."""
    if not fragments:
        raise ValueError("Aucun fragment de transfert recu.")
    for fragment in fragments:
        if (not isinstance(fragment, dict)
                or fragment.get("type") != "transfer-part"
                or fragment.get("v") != TRANSFER_VERSION):
            raise ValueError(
                "Un QR code lu ne fait pas partie d'un transfert "
                "LARACRYPT.")
    tids = {fragment.get("tid") for fragment in fragments}
    if len(tids) != 1 or None in tids:
        raise ValueError(
            "Des fragments de transferts differents ont ete melanges. "
            "Recommencez le scan depuis le debut.")
    totals = {fragment.get("total") for fragment in fragments}
    if len(totals) != 1 or None in totals:
        raise ValueError("Fragments de transfert incompatibles.")
    total = totals.pop()
    if not isinstance(total, int) or isinstance(total, bool) or total < 1:
        raise ValueError("Nombre total de fragments invalide.")
    encodings = {fragment.get("encoding", "base64") for fragment in fragments}
    if len(encodings) != 1:
        raise ValueError("Encodages de transfert incompatibles.")
    encoding = encodings.pop()
    if encoding not in ("base64", TRANSFER_ENCODING):
        raise ValueError("Encodage de transfert inconnu.")

    seen = {}
    for fragment in fragments:
        seq = fragment.get("seq")
        if (not isinstance(seq, int) or isinstance(seq, bool)
                or seq < 0 or seq >= total):
            raise ValueError("Numero de fragment invalide.")
        if not isinstance(fragment.get("data"), str):
            raise ValueError("Contenu d'un fragment invalide.")
        seen[seq] = fragment

    missing = [str(i + 1) for i in range(total) if i not in seen]
    if missing:
        raise ValueError(
            "Fragments manquants : " + ", ".join(missing)
            + " sur " + str(total) + ".")

    raw = "".join(seen[i]["data"] for i in range(total))
    try:
        decoded = base64.b64decode(raw.encode("ascii"))
        if encoding == TRANSFER_ENCODING:
            decoded = zlib.decompress(decoded)
        blob = json.loads(decoded.decode("utf-8"))
    except Exception as error:
        raise ValueError(
            "Transfert illisible : fragments corrompus ou incomplets."
        ) from error
    if not isinstance(blob, dict) or blob.get("type") != "transfer-enc":
        raise ValueError("Ce transfert n'est pas un transfert LARACRYPT.")
    return blob


def decrypt_transfer(blob, password):
    """Dechiffre le transfert et verifie sa fraicheur et son contenu.

    password : le mot de passe du coffre ou le code PIN de l'ancien
    telephone, le meme secret que celui confirme a l'export.
    """
    if not password:
        raise ValueError(
            "Un mot de passe ou code PIN est requis pour dechiffrer.")
    payload = qr_bridge.decrypt_payload(
        blob, password, kinds=("transfer-enc",))
    created = payload.get("created")
    if not isinstance(created, (int, float)):
        raise ValueError("Transfert sans date de creation.")
    if time.time() - created > MAX_AGE_SEC:
        raise ValueError(
            "Ce transfert a expire (duree maximale 24 h). "
            "Regenerez-le depuis l'ancien telephone.")
    accounts = payload.get("accounts")
    if not isinstance(accounts, list) or not accounts:
        raise ValueError("Le transfert ne contient aucun compte.")
    for account in accounts:
        if (not isinstance(account, dict)
                or not account.get("service")
                or not isinstance(account.get("keys"), dict)
                or account.get("algo") not in ("RSA", "ELGAMAL", "KNAPSACK")):
            raise ValueError("Compte invalide dans le transfert.")
    return payload
