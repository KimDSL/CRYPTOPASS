"""Tests de la dérivation déterministe des clés depuis une clé secrète."""

import time

import pytest

from shared.crypto import derive as derive_crypto
from mobile import otp_engine, verifier

ALGOS = ("RSA", "ELGAMAL", "KNAPSACK")


@pytest.mark.parametrize("algo", ALGOS)
def test_derivation_deterministe(algo):
    first = derive_crypto.derive_keys(algo, "ma-cle-secrete")
    second = derive_crypto.derive_keys(algo, "ma-cle-secrete")
    assert first == second


@pytest.mark.parametrize("algo", ALGOS)
def test_derivation_valide_et_rapide(algo):
    start = time.perf_counter()
    keys = otp_engine.keys_from_secret(algo, "ma-cle-secrete")
    elapsed = time.perf_counter() - start
    assert elapsed < 5, f"dérivation trop lente : {elapsed:.2f} s"
    otp_engine.validate_keys(algo, keys)
    if algo == "RSA":
        assert keys["n"].bit_length() == 2048


@pytest.mark.parametrize("algo", ALGOS)
def test_otp_roundtrip_avec_cle_deriver(algo):
    keys = otp_engine.keys_from_secret(algo, "ma-cle-secrete")
    t = 1000
    result = otp_engine.generate_otp(algo, keys, t=t)
    verdict = verifier.verify_proof(algo, keys, result["proof"],
                                    result["otp"], t, t_server=t)
    assert verdict["valid"], verdict


def test_autres_cles_donnent_d_autres_parametres():
    rsa_a = derive_crypto.derive_keys("RSA", "cle-A")
    rsa_b = derive_crypto.derive_keys("RSA", "cle-B")
    assert rsa_a["n"] != rsa_b["n"]
    elgamal_a = derive_crypto.derive_keys("ELGAMAL", "cle-A")
    elgamal_b = derive_crypto.derive_keys("ELGAMAL", "cle-B")
    assert elgamal_a["x"] != elgamal_b["x"]


def test_cle_vide_refusee():
    with pytest.raises(ValueError):
        derive_crypto.derive_keys("RSA", "")
