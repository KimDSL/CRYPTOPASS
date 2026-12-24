"""Dérivation déterministe des paramètres cryptographiques.

La clé secrète saisie par l'utilisateur sert de graine : les paramètres
de chaque algorithme (RSA, ElGamal, Merkle-Hellman) sont dérivés
déterministiquement de cette graine via SHA-256. Deux téléphones qui
utilisent la même clé et le même algorithme produisent donc exactement
les mêmes clés, et donc les mêmes codes aux mêmes périodes.

La vérification reste indépendante : elle utilise les paramètres publics
dérivés (n, e pour RSA ; p, q, g, y pour ElGamal), jamais la graine.
"""

import hashlib
import math

from shared.crypto import elgamal as elgamal_crypto
from shared.crypto.rsa import is_probable_prime

PUBLIC_EXPONENT = 65537


def _stream(secret: str, label: str):
    """Flux d'octets déterministe dérivé de la clé secrète."""
    counter = 0
    while True:
        yield hashlib.sha256(
            f"{label}|{secret}|{counter}".encode("utf-8")).digest()
        counter += 1


def _ints(secret: str, label: str):
    """Flux d'entiers déterministe (blocs de 8 octets)."""
    for block in _stream(secret, label):
        for index in range(0, len(block), 8):
            yield int.from_bytes(block[index:index + 8], "big")


def _next_candidate(ints, bits: int) -> int:
    """Construit un candidat impair de la largeur demandee."""
    value = 0
    for _ in range((bits + 63) // 64):
        value = (value << 64) | next(ints)
    value &= (1 << bits) - 1
    return value | (1 << (bits - 1)) | 1

def _next_prime(candidate: int) -> int:
    candidate |= 1
    while not is_probable_prime(candidate):
        candidate += 2
    return candidate


def derive_rsa(secret: str) -> dict:
    """Clé RSA dérivée de la graine : p et q sont les premiers suivants
    des candidats déterministes (1024 bits chacun, module 2048 bits)."""
    e = PUBLIC_EXPONENT
    ps = _ints(secret, "rsa-p")
    qs = _ints(secret, "rsa-q")
    while True:
        p = _next_prime(_next_candidate(ps, 1024))
        q = _next_prime(_next_candidate(qs, 1024))
        if p == q:
            continue
        n = p * q
        if n.bit_length() != 2048:
            continue
        phi = (p - 1) * (q - 1)
        if math.gcd(e, phi) != 1:
            continue
        d = pow(e, -1, phi)
        return {"n": n, "e": e, "d": d, "p": p, "q": q}


def derive_elgamal(secret: str) -> dict:
    """Clé ElGamal dérivée de la graine sur le premier sûr partagé.

    x est aléatoirement dérivé de la graine ; y = g^x mod p est public.
    """
    p, q = elgamal_crypto.SHARED_P, elgamal_crypto.SHARED_Q
    g = pow(2, 2, p)
    x = 2 + (next(_ints(secret, "elgamal-x")) % (q - 2))
    y = pow(g, x, p)
    return {"p": p, "q": q, "g": g, "x": x, "y": y}


def derive_knapsack(secret: str, length: int = 32,
                    growth_bits: int = 16) -> dict:
    """Instance Merkle-Hellman dérivée de la graine (même construction
    que la génération aléatoire : suite supercroissante w, module q,
    multiplicateur r premier avec q, clé publique b)."""
    rand = _ints(secret, "knapsack")
    w = []
    total = 0
    for _ in range(length):
        next_value = total + (next(rand) % (1 << growth_bits)) + 1
        w.append(next_value)
        total += next_value
    q = total + (next(rand) % (1 << growth_bits)) + 1
    while True:
        r = 2 + (next(rand) % (q - 2))
        if math.gcd(r, q) == 1:
            break
    b = [(r * w_i) % q for w_i in w]
    return {"w": w, "q": q, "r": r, "b": b}


def derive_keys(algo: str, secret: str) -> dict:
    """Dérive les paramètres de l'algorithme depuis la clé secrète."""
    if not secret:
        raise ValueError("La clé secrète est requise.")
    if algo == "RSA":
        return derive_rsa(secret)
    if algo == "ELGAMAL":
        return derive_elgamal(secret)
    if algo == "KNAPSACK":
        return derive_knapsack(secret)
    raise ValueError(f"Algorithme inconnu : {algo}")
