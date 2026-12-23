"""Tests du transfert hors ligne de comptes par QR codes.

Le transfert est toujours chiffre : la cle est derivee du mot de passe du
coffre ou du code PIN de l'ancien telephone. Aucun secret en clair dans
les QR codes.
"""

import base64
import json
import zlib
import time

import pytest

from mobile import qr_bridge
from mobile import transfer as qr_transfer

PASSWORD = "pass1234"
ACCOUNTS = [
    {"service": "ServiceA", "identifiant": "cle-secrete-a", "algo": "RSA",
     "keys": {"n": 3233, "e": 17, "d": 2753}},
    {"service": "ServiceB", "identifiant": "cle-secrete-b",
     "algo": "ELGAMAL",
     "keys": {"p": 23, "g": 5, "y": 8, "c1": 2, "c2": 3}},
]


def legacy_fragments(accounts, password, chunk_size=120):
    payload = {
        "v": qr_transfer.TRANSFER_VERSION,
        "type": "transfer",
        "created": time.time(),
        "accounts": accounts,
    }
    blob = qr_bridge.encrypt_payload(payload, password, kind="transfer-enc")
    raw = base64.b64encode(
        json.dumps(blob, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    chunks = [raw[i:i + chunk_size] for i in range(0, len(raw), chunk_size)]
    return [
        {"v": qr_transfer.TRANSFER_VERSION, "type": "transfer-part",
         "tid": "LEGACY01", "seq": index, "total": len(chunks),
         "data": chunk}
        for index, chunk in enumerate(chunks)
    ]


def test_transfert_aller_retour():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
    blob = qr_transfer.assemble_fragments(fragments)
    assert blob["type"] == "transfer-enc"
    payload = qr_transfer.decrypt_transfer(blob, PASSWORD)
    assert payload["accounts"] == ACCOUNTS


def test_secrets_absents_des_qr():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
    raw = zlib.decompress(base64.b64decode(fragments[0]["data"]))
    for account in ACCOUNTS:
        assert account["identifiant"].encode() not in raw
        assert account["service"].encode() not in raw


def test_transfert_un_qr_unique_pour_plusieurs_comptes():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)

    assert len(fragments) == 1
    assert fragments[0]["total"] == 1
    assert fragments[0]["seq"] == 0
    assert fragments[0]["encoding"] == "zlib"
    payload = qr_transfer.decrypt_transfer(
        qr_transfer.assemble_fragments(fragments), PASSWORD)
    assert payload["accounts"] == ACCOUNTS


def test_transfert_fragments_dupliques_ignores():
    fragments = legacy_fragments(ACCOUNTS, PASSWORD)
    doubled = fragments + [fragments[0]]
    payload = qr_transfer.decrypt_transfer(
        qr_transfer.assemble_fragments(doubled), PASSWORD)
    assert payload["accounts"] == ACCOUNTS


def test_transfert_fragment_manquant_refuse():
    fragments = legacy_fragments(ACCOUNTS, PASSWORD)
    assert len(fragments) > 1
    with pytest.raises(ValueError):
        qr_transfer.assemble_fragments(fragments[:-1])


def test_transfert_mauvais_mot_de_passe_refuse():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
    blob = qr_transfer.assemble_fragments(fragments)
    with pytest.raises(ValueError):
        qr_transfer.decrypt_transfer(blob, "mauvais-mot-de-passe")


def test_transfert_fragment_modifie_refuse():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
    fragments[0]["data"] = ("A" if fragments[0]["data"][0] != "A" else "B") \
        + fragments[0]["data"][1:]
    with pytest.raises(ValueError):
        blob = qr_transfer.assemble_fragments(fragments)
        qr_transfer.decrypt_transfer(blob, PASSWORD)


def test_transfert_expire_refuse():
    payload = {
        "v": qr_transfer.TRANSFER_VERSION,
        "type": "transfer",
        "created": time.time() - (qr_transfer.MAX_AGE_SEC + 10),
        "accounts": ACCOUNTS,
    }
    blob = qr_bridge.encrypt_payload(payload, PASSWORD, kind="transfer-enc")
    with pytest.raises(ValueError):
        qr_transfer.decrypt_transfer(blob, PASSWORD)


def test_transfert_sans_comptes_ou_sans_secret_refuse():
    with pytest.raises(ValueError):
        qr_transfer.create_transfer([], PASSWORD)
    with pytest.raises(ValueError):
        qr_transfer.create_transfer(ACCOUNTS, "")
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
    blob = qr_transfer.assemble_fragments(fragments)
    with pytest.raises(ValueError):
        qr_transfer.decrypt_transfer(blob, "")
