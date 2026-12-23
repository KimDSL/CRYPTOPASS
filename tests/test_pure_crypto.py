"""Tests du chiffrement pur Python ChaCha20 + HMAC-SHA256."""

import pytest

from mobile import pure_crypto


def test_bloc_chacha20_vecteur_rfc():
    # Vecteur de test du bloc ChaCha20 avec clé, nonce et compteur nuls.
    block = pure_crypto.chacha20_block(bytes(32), 0, bytes(12))
    assert block.hex() == (
        "76b8e0ada0f13d90405d6ae55386bd28"
        "bdd219b8a08ded1aa836efcc8b770dc7"
        "da41597c5157488d7724e03fb8d84a37"
        "6a43b8f41518a11cc387b669b2ee6586"
    )


def test_aller_retour_message():
    blob = pure_crypto.encrypt_message(b"contenu secret", "mot-de-passe")
    assert blob["alg"] == "ChaCha20-HMAC-SHA256"
    assert pure_crypto.decrypt_message(blob, "mot-de-passe") == b"contenu secret"


def test_mauvais_mot_de_passe_refuse():
    blob = pure_crypto.encrypt_message(b"contenu secret", "mot-de-passe")
    with pytest.raises(ValueError):
        pure_crypto.decrypt_message(blob, "mauvais")


def test_alteration_detectee():
    blob = pure_crypto.encrypt_message(b"contenu secret", "mot-de-passe")
    blob["token"] = blob["token"][:-4] + "AAAA"
    with pytest.raises(ValueError):
        pure_crypto.decrypt_message(blob, "mot-de-passe")


def test_sans_mot_de_passe_refuse():
    with pytest.raises(ValueError):
        pure_crypto.encrypt_message(b"x", "")
    with pytest.raises(ValueError):
        pure_crypto.decrypt_message({}, "")
