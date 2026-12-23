"""Tests du transfert hors ligne de comptes par QR codes.

Couvre le mode sans mot de passe (payload en clair avec empreinte
SHA-256), le mode chiffre historique, le reassemblage des fragments et
la detection des erreurs.
"""

import time

import pytest

from mobile import transfer as qr_transfer

ACCOUNTS = [
    {"service": "ServiceA", "identifiant": "cle-secrete-a", "algo": "RSA",
     "keys": {"n": 3233, "e": 17, "d": 2753}},
    {"service": "ServiceB", "identifiant": "cle-secrete-b",
     "algo": "ELGAMAL",
     "keys": {"p": 23, "g": 5, "y": 8, "c1": 2, "c2": 3}},
]


def test_transfert_clair_aller_retour():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS)
    assert len(fragments) >= 1
    blob = qr_transfer.assemble_fragments(fragments)
    assert blob["type"] == "transfer"
    assert isinstance(blob.get("integrity"), str)
    payload = qr_transfer.decrypt_transfer(blob)
    assert payload["accounts"] == ACCOUNTS


def test_transfert_clair_plusieurs_fragments(monkeypatch):
    monkeypatch.setattr(qr_transfer, "CHUNK_SIZE", 120)
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS)
    assert len(fragments) > 1
    assert sorted(f["seq"] for f in fragments) == list(range(len(fragments)))
    payload = qr_transfer.decrypt_transfer(
        qr_transfer.assemble_fragments(fragments))
    assert payload["accounts"] == ACCOUNTS


def test_transfert_fragments_dupliques_ignores(monkeypatch):
    monkeypatch.setattr(qr_transfer, "CHUNK_SIZE", 120)
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS)
    doubled = fragments + [fragments[0]]
    payload = qr_transfer.decrypt_transfer(
        qr_transfer.assemble_fragments(doubled))
    assert payload["accounts"] == ACCOUNTS


def test_transfert_fragment_manquant_refuse(monkeypatch):
    monkeypatch.setattr(qr_transfer, "CHUNK_SIZE", 120)
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS)
    assert len(fragments) > 1
    with pytest.raises(ValueError):
        qr_transfer.assemble_fragments(fragments[:-1])


def test_transfert_integrite_detecte_modification():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS)
    blob = qr_transfer.assemble_fragments(fragments)
    blob["accounts"][0]["service"] = "ServiceFalso"
    with pytest.raises(ValueError):
        qr_transfer.decrypt_transfer(blob)


def test_transfert_sans_empreinte_refuse():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS)
    blob = qr_transfer.assemble_fragments(fragments)
    del blob["integrity"]
    with pytest.raises(ValueError):
        qr_transfer.decrypt_transfer(blob)


def test_transfert_chiffre_ancien_mode_toujours_lisible():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS, "mot-de-passe")
    blob = qr_transfer.assemble_fragments(fragments)
    assert blob["type"] == "transfer-enc"
    payload = qr_transfer.decrypt_transfer(blob, "mot-de-passe")
    assert payload["accounts"] == ACCOUNTS
    with pytest.raises(ValueError):
        qr_transfer.decrypt_transfer(blob, "mauvais-mot-de-passe")


def test_transfert_expire_refuse():
    _tid, fragments = qr_transfer.create_transfer(ACCOUNTS)
    blob = qr_transfer.assemble_fragments(fragments)
    blob["created"] = time.time() - (qr_transfer.MAX_AGE_SEC + 10)
    with pytest.raises(ValueError):
        qr_transfer.decrypt_transfer(blob)


def test_transfert_sans_comptes_refuse():
    with pytest.raises(ValueError):
        qr_transfer.create_transfer([])
