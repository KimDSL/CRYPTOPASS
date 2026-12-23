"""Sauvegarde locale chiffrée de LARACRYPT (page 28 du cahier UI/UX).

Format de fichier .larabackup (JSON) :
  {"v": 1, "type": "backup-enc", "kdf": "PBKDF2-HMAC-SHA256",
   "salt": "...", "token": "..."}

Le contenu chiffré (ChaCha20-HMAC-SHA256 authentifié + PBKDF2-HMAC-SHA256, via
qr_bridge, comme les transferts) contient :
  {"v": 1, "type": "backup", "created": ..., "accounts": [...],
   "prefs": {...}}

Aucun secret n'est écrit en clair : les clés cryptographiques des comptes
sont chiffrées avec le mot de passe de sauvegarde. Le mot de passe du
coffre (AuthLock) n'est pas inclus : chaque téléphone garde le sien.
"""

import json
import time

from mobile import qr_bridge

BACKUP_VERSION = 1
BACKUP_KIND = "backup-enc"
ALGORITHMS = ("RSA", "ELGAMAL", "KNAPSACK")


def create_backup(accounts, prefs, password):
    """Chiffre comptes et préférences avec le mot de passe de sauvegarde."""
    if not password:
        raise ValueError("Le mot de passe de sauvegarde est requis.")
    if len(password) < 4:
        raise ValueError(
            "Le mot de passe doit contenir au moins 4 caractères.")
    payload = {
        "v": BACKUP_VERSION,
        "type": "backup",
        "created": time.time(),
        "accounts": accounts,
        "prefs": prefs,
    }
    return qr_bridge.encrypt_payload(payload, password, kind=BACKUP_KIND)


def write_backup(path, blob):
    """Écrit le blob chiffré dans un fichier .larabackup."""
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(blob, handle, indent=2)


def read_backup(path):
    """Lit un fichier de sauvegarde et vérifie son enveloppe."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            blob = json.load(handle)
    except (OSError, ValueError) as error:
        raise ValueError(
            "Fichier de sauvegarde illisible ou invalide.") from error
    if not isinstance(blob, dict) or blob.get("type") != BACKUP_KIND:
        raise ValueError("Ce fichier n'est pas une sauvegarde LARACRYPT.")
    if blob.get("v") != BACKUP_VERSION:
        raise ValueError("Version de sauvegarde non reconnue.")
    return blob


def open_backup(blob, password):
    """Déchiffre et valide le contenu. ValueError si mot de passe faux
    ou contenu altéré (intégrité et authenticité HMAC-SHA256)."""
    payload = qr_bridge.decrypt_payload(
        blob, password, kinds=(BACKUP_KIND,), label="sauvegarde")
    if payload.get("v") != BACKUP_VERSION or payload.get("type") != "backup":
        raise ValueError("Contenu de sauvegarde non reconnu.")
    accounts = payload.get("accounts")
    if not isinstance(accounts, list):
        raise ValueError("Sauvegarde sans liste de comptes.")
    for account in accounts:
        if (not isinstance(account, dict) or not account.get("service")
                or account.get("algo") not in ALGORITHMS
                or not isinstance(account.get("keys"), dict)):
            raise ValueError("Un compte de la sauvegarde est invalide.")
    if not isinstance(payload.get("prefs"), dict):
        raise ValueError("Sauvegarde sans préférences.")
    return payload


def plan_restore(db, accounts):
    """Compare la sauvegarde à la base.

    Renvoie (to_import, duplicates) : les doublons (même service,
    identifiant et algorithme) sont ignorés, jamais écrasés.
    """
    existing = {
        (a["service"].lower(), (a["identifiant"] or "").lower(), a["algo"])
        for a in db.list_accounts()
    }
    to_import, duplicates = [], []
    for account in accounts:
        key = (account["service"].lower(),
               (account.get("identifiant") or "").lower(), account["algo"])
        if key in existing:
            duplicates.append(account)
        else:
            to_import.append(account)
            existing.add(key)
    return to_import, duplicates
