"""Tests des profils utilisateurs et des comptes par profil."""

import os
import sqlite3
import tempfile

from mobile.db import AppDatabase


def make_db():
    return AppDatabase(os.path.join(tempfile.mkdtemp(), "test.db"))


def test_comptes_par_profil():
    db = make_db()
    ok, _ = db.register_user("a@test.com", "alice", "pass1")
    assert ok
    ok, _ = db.register_user("b@test.com", "bob", "pass2")
    assert ok
    users = db.list_users()
    assert len(users) == 2
    ida, idb = users[0]["id"], users[1]["id"]

    db.add_account("ServiceA", "alice@mail", "RSA", {"n": 1}, user_id=ida)
    db.add_account("ServiceB", "bob@mail", "ELGAMAL", {"p": 1}, user_id=idb)
    db.add_account("Orphelin", "guest", "KNAPSACK", {"w": 1})

    assert [a["service"] for a in db.list_accounts_for_user(ida)] == ["ServiceA"]
    assert [a["service"] for a in db.list_accounts_for_user(idb)] == ["ServiceB"]
    assert [a["service"] for a in db.list_accounts_for_user(None)] == ["Orphelin"]
    assert len(db.list_accounts()) == 3
    assert db.get_user(ida)["username"] == "alice"
    assert db.get_user(None) is None
    db.close()


def test_migration_comptes_orphelins():
    """Une base legacy sans user_id recoit la colonne et rattache ses comptes."""
    path = os.path.join(tempfile.mkdtemp(), "legacy.db")
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " email TEXT NOT NULL UNIQUE COLLATE NOCASE,"
        " username TEXT NOT NULL UNIQUE COLLATE NOCASE,"
        " password_hash TEXT NOT NULL, salt TEXT NOT NULL,"
        " created_at REAL NOT NULL)")
    conn.execute(
        "CREATE TABLE accounts (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " service TEXT NOT NULL, identifiant TEXT NOT NULL,"
        " algo TEXT NOT NULL, keys TEXT NOT NULL, created_at REAL NOT NULL)")
    conn.execute(
        "INSERT INTO users (email, username, password_hash, salt, created_at)"
        " VALUES ('a@test.com', 'alice', 'x', 'y', 0)")
    conn.execute(
        "INSERT INTO accounts (service, identifiant, algo, keys, created_at)"
        " VALUES ('Legacy', 'id', 'RSA', '{}', 0)")
    conn.commit()
    conn.close()

    db = AppDatabase(path)
    cols = [r[1] for r in db._conn.execute("PRAGMA table_info(accounts)")]
    assert "user_id" in cols
    accounts = db.list_accounts()
    assert len(accounts) == 1
    assert accounts[0]["user_id"] == 1
    assert [a["service"] for a in db.list_accounts_for_user(1)] == ["Legacy"]
    db.close()
