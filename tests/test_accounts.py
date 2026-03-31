"""Tests for the accounts service and router."""

from __future__ import annotations

import sqlite3

import pytest
from fastapi.testclient import TestClient

from moneycockpit.services import accounts as svc


# ---------------------------------------------------------------------------
# Service tests
# ---------------------------------------------------------------------------


class TestListAccounts:
    def test_returns_seeded_defaults(self, conn: sqlite3.Connection) -> None:
        accounts = svc.list_accounts(conn)
        names = {a.name for a in accounts}
        assert {"Giro", "Kreditkarte", "Haushalt"} == names

    def test_ordered_by_name(self, conn: sqlite3.Connection) -> None:
        accounts = svc.list_accounts(conn)
        names = [a.name for a in accounts]
        assert names == sorted(names, key=str.lower)

    def test_transaction_count_is_zero_initially(self, conn: sqlite3.Connection) -> None:
        accounts = svc.list_accounts(conn)
        assert all(a.transaction_count == 0 for a in accounts)

    def test_transaction_count_increments(self, conn: sqlite3.Connection) -> None:
        account = svc.list_accounts(conn)[0]
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 50, '2026-01-01')",
            (account.id,),
        )
        conn.commit()
        refreshed = svc.get_account(conn, account.id)
        assert refreshed is not None
        assert refreshed.transaction_count == 1


class TestCreateAccount:
    def test_creates_and_returns_account(self, conn: sqlite3.Connection) -> None:
        account = svc.create_account(conn, "Sparkonto")
        assert account.id is not None
        assert account.name == "Sparkonto"
        assert account.transaction_count == 0

    def test_strips_whitespace(self, conn: sqlite3.Connection) -> None:
        account = svc.create_account(conn, "  Bausparer  ")
        assert account.name == "Bausparer"

    def test_duplicate_name_raises(self, conn: sqlite3.Connection) -> None:
        with pytest.raises(sqlite3.IntegrityError):
            svc.create_account(conn, "Giro")


class TestGetAccount:
    def test_returns_existing_account(self, conn: sqlite3.Connection) -> None:
        created = svc.create_account(conn, "Test")
        fetched = svc.get_account(conn, created.id)
        assert fetched is not None
        assert fetched.name == "Test"

    def test_returns_none_for_unknown_id(self, conn: sqlite3.Connection) -> None:
        assert svc.get_account(conn, 99999) is None


class TestUpdateAccount:
    def test_updates_name(self, conn: sqlite3.Connection) -> None:
        account = svc.create_account(conn, "Alt")
        updated = svc.update_account(conn, account.id, "Neu")
        assert updated is not None
        assert updated.name == "Neu"

    def test_duplicate_name_raises(self, conn: sqlite3.Connection) -> None:
        svc.create_account(conn, "Konto A")
        b = svc.create_account(conn, "Konto B")
        with pytest.raises(sqlite3.IntegrityError):
            svc.update_account(conn, b.id, "Konto A")

    def test_unknown_id_returns_none(self, conn: sqlite3.Connection) -> None:
        assert svc.update_account(conn, 99999, "X") is None


class TestDeleteAccount:
    def test_deletes_account(self, conn: sqlite3.Connection) -> None:
        account = svc.create_account(conn, "Temp")
        svc.delete_account(conn, account.id)
        conn.commit()
        assert svc.get_account(conn, account.id) is None

    def test_raises_if_transactions_exist(self, conn: sqlite3.Connection) -> None:
        account = svc.create_account(conn, "Gebunden")
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 10, '2026-01-01')",
            (account.id,),
        )
        conn.commit()
        with pytest.raises(sqlite3.IntegrityError):
            svc.delete_account(conn, account.id)


# ---------------------------------------------------------------------------
# Router tests
# ---------------------------------------------------------------------------


class TestAccountsPage:
    def test_returns_200(self, client: TestClient) -> None:
        assert client.get("/accounts").status_code == 200

    def test_contains_seeded_account_names(self, client: TestClient) -> None:
        r = client.get("/accounts")
        assert "Giro" in r.text
        assert "Kreditkarte" in r.text


class TestAccountsNewForm:
    def test_returns_200(self, client: TestClient) -> None:
        assert client.get("/accounts/new").status_code == 200

    def test_contains_form(self, client: TestClient) -> None:
        r = client.get("/accounts/new")
        assert "hx-post" in r.text


class TestAccountsCreate:
    def test_creates_account(self, client: TestClient) -> None:
        r = client.post("/accounts", data={"name": "Tagesgeld"})
        assert r.status_code == 200
        assert "Tagesgeld" in r.text

    def test_duplicate_returns_error_html(self, client: TestClient) -> None:
        r = client.post("/accounts", data={"name": "Giro"})
        assert r.status_code == 200
        assert "existiert bereits" in r.text


class TestAccountsUpdate:
    def test_updates_name(self, client: TestClient, conn: sqlite3.Connection) -> None:
        account = svc.create_account(conn, "Vorher")
        conn.commit()
        r = client.put(f"/accounts/{account.id}", data={"name": "Nachher"})
        assert r.status_code == 200
        assert "Nachher" in r.text

    def test_duplicate_name_returns_error_html(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        a = svc.create_account(conn, "Alpha")
        conn.commit()
        r = client.put(f"/accounts/{a.id}", data={"name": "Giro"})
        assert r.status_code == 200
        assert "bereits vergeben" in r.text


class TestAccountsDelete:
    def test_deletes_and_returns_empty(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account = svc.create_account(conn, "Löschbar")
        conn.commit()
        r = client.delete(f"/accounts/{account.id}")
        assert r.status_code == 200
        assert r.text == ""

    def test_with_transactions_returns_error_html(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account = svc.create_account(conn, "Gebunden")
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 5, '2026-01-01')",
            (account.id,),
        )
        conn.commit()
        r = client.delete(f"/accounts/{account.id}")
        assert r.status_code == 200
        assert "Transaktionen" in r.text
