"""Tests unitaires de la sauvegarde locale chiffrée (page 28)."""

import json
import os

import pytest

from mobile import backup
from mobile.db import AppDatabase


def sample_accounts():
    return [
        {"service": "ENSPM", "identifiant": "DONJERRY", "algo": "ELGAMAL",
         "keys": {"p": 11, "x": 7}},
        {"service": "lara", "identifiant": "HJLVKSRHKVS", "algo": "KNAPSACK",
         "keys": {"w": [1, 2, 3]}},
    ]


def test_aller_retour_chiffre(tmp_path):
    blob = backup.create_backup(sample_accounts(), {"mode": "clair"},
                                "save123")
    assert blob["type"] == "backup-enc"
    path = str(tmp_path / "test.larabackup")
    backup.write_backup(path, blob)
    relu = backup.read_backup(path)
    payload = backup.open_backup(relu, "save123")
    assert payload["accounts"] == sample_accounts()
    assert payload["prefs"] == {"mode": "clair"}


def test_fichier_ne_contient_pas_de_secret_en_clair(tmp_path):
    blob = backup.create_backup(sample_accounts(), {}, "save123")
    path = str(tmp_path / "test.larabackup")
    backup.write_backup(path, blob)
    brut = open(path, "r", encoding="utf-8").read()
    assert "ELGAMAL" not in brut
    assert "DONJERRY" not in brut
    assert json.loads(brut)["type"] == "backup-enc"


def test_mauvais_mot_de_passe_refuse():
    blob = backup.create_backup(sample_accounts(), {}, "save123")
    with pytest.raises(ValueError):
        backup.open_backup(blob, "mauvais")


def test_alteration_refusee():
    blob = backup.create_backup(sample_accounts(), {}, "save123")
    blob["token"] = blob["token"][:-4] + "AAAA"
    with pytest.raises(ValueError):
        backup.open_backup(blob, "save123")


def test_fichier_invalide(tmp_path):
    path = str(tmp_path / "mauvais.larabackup")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("ceci n'est pas du JSON{")
    with pytest.raises(ValueError):
        backup.read_backup(path)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"type": "autre", "v": 1}, handle)
    with pytest.raises(ValueError):
        backup.read_backup(path)


def test_mot_de_passe_trop_court():
    with pytest.raises(ValueError):
        backup.create_backup(sample_accounts(), {}, "abc")


def test_plan_restore_detecte_doublons(tmp_path):
    db = AppDatabase(str(tmp_path / "test.db"))
    account = sample_accounts()[0]
    db.add_account(account["service"], account["identifiant"],
                   account["algo"], account["keys"])
    to_import, duplicates = backup.plan_restore(db, sample_accounts())
    assert len(duplicates) == 1
    assert duplicates[0]["service"] == "ENSPM"
    assert len(to_import) == 1
    assert to_import[0]["service"] == "lara"
    db.close()
