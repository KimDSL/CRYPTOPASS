"""Chiffrement authentifié pur Python : ChaCha20 + HMAC-SHA256.

Ce module évite les bibliothèques natives (cryptography) qui ne se chargent
pas toujours sur Android. La construction est standard :
- dérivation de clé PBKDF2-HMAC-SHA256 (hashlib) ;
- chiffrement ChaCha20 (RFC 8439) avec un nonce aléatoire de 12 octets ;
- authentification HMAC-SHA256 sur le chiffré (encrypt-then-MAC).
"""

import base64
import hashlib
import hmac
import os
import struct

KDF_ITERATIONS = 200000


def _rotl32(value, count):
    return ((value << count) & 0xFFFFFFFF) | (value >> (32 - count))


def _quarter_round(state, a, b, c, d):
    state[a] = (state[a] + state[b]) & 0xFFFFFFFF
    state[d] = _rotl32(state[d] ^ state[a], 16)
    state[c] = (state[c] + state[d]) & 0xFFFFFFFF
    state[b] = _rotl32(state[b] ^ state[c], 12)
    state[a] = (state[a] + state[b]) & 0xFFFFFFFF
    state[d] = _rotl32(state[d] ^ state[a], 8)
    state[c] = (state[c] + state[d]) & 0xFFFFFFFF
    state[b] = _rotl32(state[b] ^ state[c], 7)


def chacha20_block(key, counter, nonce):
    """Un bloc ChaCha20 (32 octets de clé, 12 octets de nonce)."""
    if len(key) != 32 or len(nonce) != 12:
        raise ValueError("Clé ou nonce ChaCha20 de taille invalide.")
    constants = struct.unpack("<4I", b"expand 32-byte k")
    key_words = struct.unpack("<8I", key)
    state = list(constants + key_words + (counter & 0xFFFFFFFF,)
                 + struct.unpack("<3I", nonce))
    working = list(state)
    for _ in range(10):
        _quarter_round(working, 0, 4, 8, 12)
        _quarter_round(working, 1, 5, 9, 13)
        _quarter_round(working, 2, 6, 10, 14)
        _quarter_round(working, 3, 7, 11, 15)
        _quarter_round(working, 0, 5, 10, 15)
        _quarter_round(working, 1, 6, 11, 12)
        _quarter_round(working, 2, 7, 8, 13)
        _quarter_round(working, 3, 4, 9, 14)
    result = [(working[i] + state[i]) & 0xFFFFFFFF for i in range(16)]
    return struct.pack("<16I", *result)


def chacha20_xor(key, nonce, data, counter=1):
    """Chiffre ou déchiffre data avec ChaCha20 en mode compteur."""
    output = bytearray()
    for offset in range(0, len(data), 64):
        block = chacha20_block(key, counter, nonce)
        chunk = data[offset:offset + 64]
        output.extend(bytes(left ^ right for left, right in zip(chunk, block)))
        counter = (counter + 1) & 0xFFFFFFFF
    return bytes(output)


def derive_key(password, salt, iterations=KDF_ITERATIONS):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt,
                               iterations)


def encrypt_message(plaintext, password):
    """Chiffre et authentifie plaintext ; renvoie un dict sérialisable."""
    if not password:
        raise ValueError("Un mot de passe est requis pour chiffrer.")
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = derive_key(password, salt)
    ciphertext = chacha20_xor(key, nonce, plaintext)
    mac = hmac.new(key, nonce + ciphertext, hashlib.sha256).hexdigest()
    return {
        "kdf": "PBKDF2-HMAC-SHA256",
        "alg": "ChaCha20-HMAC-SHA256",
        "iterations": KDF_ITERATIONS,
        "salt": salt.hex(),
        "nonce": nonce.hex(),
        "token": base64.b64encode(ciphertext).decode("ascii"),
        "mac": mac,
    }


def decrypt_message(blob, password):
    """Vérifie le MAC puis déchiffre ; ValueError si problème."""
    if not password:
        raise ValueError("Un mot de passe est requis pour déchiffrer.")
    try:
        salt = bytes.fromhex(blob["salt"])
        nonce = bytes.fromhex(blob["nonce"])
        iterations = int(blob.get("iterations", KDF_ITERATIONS))
        ciphertext = base64.b64decode(blob["token"].encode("ascii"))
        expected_mac = blob["mac"]
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Données chiffrées invalides.") from error
    key = derive_key(password, salt, iterations)
    actual_mac = hmac.new(key, nonce + ciphertext, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_mac, actual_mac):
        raise ValueError("Mot de passe incorrect ou données altérées.")
    return chacha20_xor(key, nonce, ciphertext)
