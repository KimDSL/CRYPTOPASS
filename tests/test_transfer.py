"""Tests du transfert hors ligne de comptes par QR codes.

Le transfert est toujours chiffre : la cle est derivee du mot de passe du
coffre ou du code PIN de l'ancien telephone. Aucun secret en clair dans
les QR codes.
"""

import base64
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


def test_transfert_aller_retour():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
    blob = qr_transfer.assemble_fragments(fragments)
    assert blob["type"] == "transfer-enc"
    payload = qr_transfer.decrypt_transfer(blob, PASSWORD)
    assert payload["accounts"] == ACCOUNTS


def test_secrets_absents_des_qr():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
    raw = base64.b64decode("".join(f["data"] for f in fragments))
    for account in ACCOUNTS:
        assert account["identifiant"].encode() not in raw
        assert account["service"].encode() not in raw


def test_transfert_plusieurs_fragments(monkeypatch):
    monkeypatch.setattr(qr_transfer, "CHUNK_SIZE", 120)
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
    assert len(fragments) > 1
    assert sorted(f["seq"] for f in fragments) == list(range(len(fragments)))
    payload = qr_transfer.decrypt_transfer(
        qr_transfer.assemble_fragments(fragments), PASSWORD)
    assert payload["accounts"] == ACCOUNTS


def test_transfert_fragments_dupliques_ignores(monkeypatch):
    monkeypatch.setattr(qr_transfer, "CHUNK_SIZE", 120)
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
    doubled = fragments + [fragments[0]]
    payload = qr_transfer.decrypt_transfer(
        qr_transfer.assemble_fragments(doubled), PASSWORD)
    assert payload["accounts"] == ACCOUNTS


def test_transfert_fragment_manquant_refuse(monkeypatch):
    monkeypatch.setattr(qr_transfer, "CHUNK_SIZE", 120)
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, PASSWORD)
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
