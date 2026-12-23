"""Transfert hors ligne de comptes entre deux appareils, par QR codes.

Deux modes :
- sans mot de passe (mode de l'interface) : le payload JSON est encode en
  base64 puis decoupe en fragments QR. Les secrets sont lisibles dans les
  QR codes. Une empreinte SHA-256 des comptes detecte la corruption, mais
  il n'y a ni confidentialite ni authentification cryptographique.
- avec mot de passe : chiffrement authentifie (Fernet + PBKDF2-HMAC-SHA256).

Les donnees sont decoupees en fragments JSON autonomses, chacun imprime
dans un QR code :

  {"v": 1, "type": "transfer-part", "tid": "A1B2C3D4",
   "seq": 0, "total": 4, "data": "<base64>"}

Le reassemblage verifie l'identifiant du transfert, le nombre total,
detecte les fragments manquants, rejette les doublons et refuse les
transferts de differents identifiants melanges. En mode chiffre,
l'integrite et l'authenticite sont garanties par Fernet.

Le transfert contient les cles et parametres necessaires a la
regeneration des futurs codes, pas seulement les codes affiches.
"""

import base64
import hashlib
import hmac
import json
import time
import uuid

from mobile import qr_bridge

TRANSFER_VERSION = 1
CHUNK_SIZE = 600
MAX_AGE_SEC = 24 * 3600


def _accounts_digest(accounts):
    """Empreinte SHA-256 de la liste des comptes (integrite)."""
    canonical = json.dumps(accounts, sort_keys=True,
                           separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def create_transfer(accounts, password=None):
    """Decoupe les comptes en fragments QR (chiffre si mot de passe).

    accounts : liste de dicts {service, identifiant, algo, keys}.
    Renvoie (tid, fragments) avec fragments = liste de dicts ordonnes.
    """
    if not accounts:
        raise ValueError("Aucun compte selectionne pour le transfert.")
    payload = {
        "v": TRANSFER_VERSION,
        "type": "transfer",
        "created": time.time(),
        "accounts": accounts,
    }
    if password:
        blob = qr_bridge.encrypt_payload(payload, password,
                                         kind="transfer-enc")
    else:
        # Sans mot de passe : payload JSON en clair dans les QR codes,
        # avec une empreinte SHA-256 pour detecter la corruption.
        blob = dict(payload)
        blob["integrity"] = _accounts_digest(accounts)
    raw = base64.b64encode(
        json.dumps(blob, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")

    tid = uuid.uuid4().hex[:8].upper()
    chunks = [raw[i:i + CHUNK_SIZE] for i in range(0, len(raw), CHUNK_SIZE)]
    if not chunks:
        chunks = [""]
    fragments = [
        {"v": TRANSFER_VERSION, "type": "transfer-part", "tid": tid,
         "seq": index, "total": len(chunks), "data": chunk}
        for index, chunk in enumerate(chunks)
    ]
    return tid, fragments


def assemble_fragments(fragments):
    """Reassemble les fragments en blob (chiffre ou en clair)."""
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
    if not isinstance(total, int) or total < 1:
        raise ValueError("Nombre total de fragments invalide.")

    seen = {}
    for fragment in fragments:
        seq = fragment.get("seq")
        if not isinstance(seq, int) or seq < 0 or seq >= total:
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
        blob = json.loads(
            base64.b64decode(raw.encode("ascii")).decode("utf-8"))
    except Exception as error:
        raise ValueError(
            "Transfert illisible : fragments corrompus ou incomplets."
        ) from error
    if not isinstance(blob, dict) or blob.get("type") not in (
            "transfer-enc", "transfer"):
        raise ValueError("Ce transfert n'est pas un transfert LARACRYPT.")
    return blob


def decrypt_transfer(blob, password=None):
    """Verifie le transfert ; dechiffre si un mot de passe est fourni.

    password=None pour un transfert en clair cree sans mot de passe.
    En mode clair, l'empreinte SHA-256 detecte la corruption mais ne
    protege pas contre une modification volontaire des QR codes.
    """
    if blob.get("type") == "transfer":
        payload = blob
    else:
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
    if blob.get("type") == "transfer":
        expected = blob.get("integrity")
        if not isinstance(expected, str):
            raise ValueError(
                "Transfert sans controle d'integrite : format non reconnu.")
        actual = _accounts_digest(accounts)
        if not hmac.compare_digest(expected, actual):
            raise ValueError(
                "Integrite du transfert compromise : QR code modifie "
                "ou corrompu.")
    return payload
