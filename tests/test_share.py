"""Tests du partage de la configuration d'un compte par QR code.

Le QR de partage est chiffre avec la cle secrete du compte : aucun mot de
passe supplementaire, et aucun secret en clair dans le QR.
"""

import json

import pytest

from mobile import qr_bridge

ACCOUNT = {
    "id": 1,
    "service": "ServiceTest",
    "identifiant": "cle-secrete-123",
    "algo": "RSA",
    "keys": {"n": 3233, "e": 17, "d": 2753},
}


def test_partage_chiffre_avec_cle_du_compte():
    payload = qr_bridge.build_share_payload(ACCOUNT)
    blob = qr_bridge.encrypt_payload(payload, ACCOUNT["identifiant"])
    assert blob["type"] == "share-enc"
    raw = json.dumps(blob)
    assert ACCOUNT["identifiant"] not in raw
    assert "3233" not in raw
    restored = qr_bridge.decrypt_payload(blob, ACCOUNT["identifiant"])
    assert restored["service"] == "ServiceTest"
    assert restored["keys"] == ACCOUNT["keys"]


def test_partage_mauvaise_cle_refusee():
    payload = qr_bridge.build_share_payload(ACCOUNT)
    blob = qr_bridge.encrypt_payload(payload, ACCOUNT["identifiant"])
    with pytest.raises(ValueError):
        qr_bridge.decrypt_payload(blob, "mauvaise-cle")


def test_partage_sans_cle_refuse():
    payload = qr_bridge.build_share_payload(ACCOUNT)
    with pytest.raises(ValueError):
        qr_bridge.encrypt_payload(payload, "")
