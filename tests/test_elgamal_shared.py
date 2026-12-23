"""Tests des paramètres ElGamal partagés (performance et cohérence)."""

import time

from shared.crypto import elgamal as elgamal_crypto
from shared.crypto.rsa import is_probable_prime
from mobile import otp_engine, verifier


def test_shared_prime_is_safe_prime():
    p, q = elgamal_crypto.SHARED_P, elgamal_crypto.SHARED_Q
    assert p == 2 * q + 1
    assert p.bit_length() == 512
    assert is_probable_prime(p)
    assert is_probable_prime(q)


def test_shared_keypair_fast_and_valid():
    start = time.perf_counter()
    keys = otp_engine.generate_keys("ELGAMAL")
    elapsed = time.perf_counter() - start
    assert elapsed < 5, f"génération trop lente : {elapsed:.2f} s"
    otp_engine.validate_keys("ELGAMAL", keys)


def test_shared_otp_roundtrip():
    keys = otp_engine.generate_keys("ELGAMAL")
    t = 1000
    result = otp_engine.generate_otp("ELGAMAL", keys, t=t)
    verdict = verifier.verify_proof("ELGAMAL", keys, result["proof"],
                                    result["otp"], t, t_server=t)
    assert verdict["valid"], verdict
