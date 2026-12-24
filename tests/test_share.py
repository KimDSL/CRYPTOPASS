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

def test_partage_compresse_aller_retour():
    payload = qr_bridge.build_share_payload(ACCOUNT)
    blob = qr_bridge.encrypt_payload(
        payload, ACCOUNT["identifiant"], compress=True)
    assert blob["compression"] == "zlib"
    assert qr_bridge.decrypt_payload(
        blob, ACCOUNT["identifiant"]) == payload


def test_qr_partage_rsa_2048(tmp_path):
    from mobile.otp_engine import generate_keys

    keys = generate_keys("RSA")
    account = dict(ACCOUNT, keys=keys)
    out = tmp_path / "rsa-2048.png"
    qr_bridge.encode_share_png(account, str(out))
    assert out.read_bytes().startswith(b"\x89PNG")

    if not qr_bridge.has_decoder():
        return
    blob = qr_bridge.decode_image_bytes(out.read_bytes())
    assert blob is not None
    restored = qr_bridge.decrypt_payload(blob, account["identifiant"])
    assert restored["keys"] == keys
