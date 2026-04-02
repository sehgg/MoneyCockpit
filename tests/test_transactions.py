"""Tests for the transactions service and router."""

from __future__ import annotations

import sqlite3

from fastapi.testclient import TestClient

from moneycockpit.services import transactions as svc

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _first_account_id(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]


def _first_category_id(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT id FROM categories LIMIT 1").fetchone()[0]


def _insert_tx(
    conn: sqlite3.Connection,
    *,
    type_: str = "expense",
    amount: float = 100.0,
    date: str = "2026-03-15",
    category_id: int | None = None,
    description: str | None = None,
) -> int:
    """Insert a transaction and return its id."""
    account_id = _first_account_id(conn)
    tx = svc.create_transaction(
        conn,
        account_id=account_id,
        type_=type_,
        amount=amount,
        date=date,
        category_id=category_id,
        description=description,
    )
    conn.commit()
    return tx.id


# ---------------------------------------------------------------------------
# Service – create
# ---------------------------------------------------------------------------


class TestCreateTransaction:
    def test_creates_expense(self, conn: sqlite3.Connection) -> None:
        tx = svc.create_transaction(
            conn,
            account_id=_first_account_id(conn),
            type_="expense",
            amount=99.99,
            date="2026-03-01",
            description="Einkauf",
        )
        assert tx.id is not None
        assert tx.type == "expense"
        assert tx.amount == 99.99
        assert tx.date == "2026-03-01"
        assert tx.description == "Einkauf"

    def test_creates_income_with_category(self, conn: sqlite3.Connection) -> None:
        cat_id = _first_category_id(conn)
        tx = svc.create_transaction(
            conn,
            account_id=_first_account_id(conn),
            type_="income",
            amount=2500.0,
            date="2026-03-01",
            category_id=cat_id,
        )
        assert tx.type == "income"
        assert tx.category_id == cat_id
        assert tx.category_name is not None

    def test_joins_account_name(self, conn: sqlite3.Connection) -> None:
        tx = svc.create_transaction(
            conn,
            account_id=_first_account_id(conn),
            type_="expense",
            amount=10.0,
            date="2026-01-01",
        )
        assert tx.account_name != ""

    def test_null_description_stored_as_none(self, conn: sqlite3.Connection) -> None:
        tx = svc.create_transaction(
            conn,
            account_id=_first_account_id(conn),
            type_="expense",
            amount=10.0,
            date="2026-01-01",
            description="",
        )
        assert tx.description is None


# ---------------------------------------------------------------------------
# Service – list with filters
# ---------------------------------------------------------------------------


class TestListTransactions:
    def test_returns_all_transactions(self, conn: sqlite3.Connection) -> None:
        _insert_tx(conn, date="2026-03-01")
        _insert_tx(conn, date="2026-03-10")
        txs = svc.list_transactions(conn)
        assert len(txs) == 2

    def test_ordered_newest_first(self, conn: sqlite3.Connection) -> None:
        _insert_tx(conn, date="2026-03-01")
        _insert_tx(conn, date="2026-03-20")
        txs = svc.list_transactions(conn)
        assert txs[0].date > txs[1].date

    def test_filter_by_type_expense(self, conn: sqlite3.Connection) -> None:
        _insert_tx(conn, type_="income")
        _insert_tx(conn, type_="expense")
        txs = svc.list_transactions(conn, type_filter="expense")
        assert len(txs) == 1
        assert txs[0].type == "expense"

    def test_filter_by_type_income(self, conn: sqlite3.Connection) -> None:
        _insert_tx(conn, type_="income")
        _insert_tx(conn, type_="expense")
        txs = svc.list_transactions(conn, type_filter="income")
        assert len(txs) == 1
        assert txs[0].type == "income"

    def test_filter_by_date_range(self, conn: sqlite3.Connection) -> None:
        _insert_tx(conn, date="2026-02-01")
        _insert_tx(conn, date="2026-03-15")
        _insert_tx(conn, date="2026-04-01")
        txs = svc.list_transactions(conn, date_from="2026-03-01", date_to="2026-03-31")
        assert len(txs) == 1
        assert txs[0].date == "2026-03-15"

    def test_filter_by_account(self, conn: sqlite3.Connection) -> None:
        ids = [r[0] for r in conn.execute("SELECT id FROM accounts ORDER BY id").fetchall()]
        svc.create_transaction(conn, account_id=ids[0], type_="expense", amount=10, date="2026-01-01")
        svc.create_transaction(conn, account_id=ids[1], type_="expense", amount=20, date="2026-01-01")
        conn.commit()
        txs = svc.list_transactions(conn, account_id=ids[0])
        assert len(txs) == 1
        assert txs[0].account_id == ids[0]

    def test_invalid_type_filter_returns_all(self, conn: sqlite3.Connection) -> None:
        _insert_tx(conn, type_="income")
        _insert_tx(conn, type_="expense")
        txs = svc.list_transactions(conn, type_filter="invalid")
        assert len(txs) == 2


# ---------------------------------------------------------------------------
# Service – get, update, delete
# ---------------------------------------------------------------------------


class TestGetTransaction:
    def test_returns_transaction(self, conn: sqlite3.Connection) -> None:
        tx_id = _insert_tx(conn, amount=42.0)
        tx = svc.get_transaction(conn, tx_id)
        assert tx is not None
        assert tx.amount == 42.0

    def test_returns_none_for_unknown_id(self, conn: sqlite3.Connection) -> None:
        assert svc.get_transaction(conn, 99999) is None


class TestUpdateTransaction:
    def test_updates_fields(self, conn: sqlite3.Connection) -> None:
        tx_id = _insert_tx(conn, amount=50.0, type_="expense")
        updated = svc.update_transaction(
            conn, tx_id,
            account_id=_first_account_id(conn),
            type_="income",
            amount=75.0,
            date="2026-06-01",
            description="Gehaltserhöhung",
        )
        assert updated is not None
        assert updated.type == "income"
        assert updated.amount == 75.0
        assert updated.date == "2026-06-01"
        assert updated.description == "Gehaltserhöhung"

    def test_unknown_id_returns_none(self, conn: sqlite3.Connection) -> None:
        result = svc.update_transaction(
            conn, 99999,
            account_id=_first_account_id(conn),
            type_="expense",
            amount=1.0,
            date="2026-01-01",
        )
        assert result is None


class TestDeleteTransaction:
    def test_deletes_transaction(self, conn: sqlite3.Connection) -> None:
        tx_id = _insert_tx(conn)
        svc.delete_transaction(conn, tx_id)
        conn.commit()
        assert svc.get_transaction(conn, tx_id) is None


# ---------------------------------------------------------------------------
# Router tests
# ---------------------------------------------------------------------------


class TestTransactionsPage:
    def test_returns_200(self, client: TestClient) -> None:
        assert client.get("/transactions").status_code == 200

    def test_with_filters_returns_200(self, client: TestClient) -> None:
        r = client.get("/transactions?type_filter=expense&date_from=2026-01-01&date_to=2026-12-31")
        assert r.status_code == 200

    def test_contains_filter_form(self, client: TestClient) -> None:
        r = client.get("/transactions")
        assert "Alle Konten" in r.text
        assert "Alle Typen" in r.text


class TestTransactionsNewForm:
    def test_returns_200(self, client: TestClient) -> None:
        assert client.get("/transactions/new").status_code == 200

    def test_contains_account_and_category_selects(self, client: TestClient) -> None:
        r = client.get("/transactions/new")
        assert "Konto" in r.text
        assert "Kategorie" in r.text
        assert "Ausgabe" in r.text
        assert "Einnahme" in r.text


class TestTransactionsCreate:
    def test_creates_transaction(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        r = client.post(
            "/transactions",
            data={
                "type": "expense",
                "amount": "49.99",
                "date": "2026-03-15",
                "account_id": str(account_id),
                "description": "Testausgabe",
            },
        )
        assert r.status_code == 200
        assert "Testausgabe" in r.text

    def test_income_shows_green_color(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        r = client.post(
            "/transactions",
            data={
                "type": "income",
                "amount": "1000.00",
                "date": "2026-03-01",
                "account_id": str(account_id),
            },
        )
        assert r.status_code == 200
        assert "text-green-600" in r.text


class TestTransactionRow:
    def test_get_returns_200(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        tx_id = _insert_tx(conn, description="Supermarkt")
        r = client.get(f"/transactions/{tx_id}")
        assert r.status_code == 200
        assert "Supermarkt" in r.text

    def test_get_unknown_returns_404(self, client: TestClient) -> None:
        assert client.get("/transactions/99999").status_code == 404

    def test_get_does_not_contain_oob_swap(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        tx_id = _insert_tx(conn)
        r = client.get(f"/transactions/{tx_id}")
        assert "hx-swap-oob" not in r.text


class TestTransactionsEditForm:
    def test_returns_200(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        tx_id = _insert_tx(conn)
        assert client.get(f"/transactions/{tx_id}/edit").status_code == 200

    def test_contains_input_fields(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        tx_id = _insert_tx(conn, description="Miete")
        r = client.get(f"/transactions/{tx_id}/edit")
        assert 'type="date"' in r.text
        assert 'type="number"' in r.text
        assert "Miete" in r.text

    def test_unknown_returns_404(self, client: TestClient) -> None:
        assert client.get("/transactions/99999/edit").status_code == 404


class TestTransactionsUpdate:
    def test_update_returns_updated_row(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        tx_id = _insert_tx(conn, amount=10.0)
        r = client.put(
            f"/transactions/{tx_id}",
            data={
                "type": "income",
                "amount": "99.00",
                "date": "2026-06-01",
                "account_id": str(account_id),
                "description": "Gehalt",
            },
        )
        assert r.status_code == 200
        assert "Gehalt" in r.text
        assert "99" in r.text

    def test_update_does_not_contain_oob_swap(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        tx_id = _insert_tx(conn)
        r = client.put(
            f"/transactions/{tx_id}",
            data={
                "type": "expense",
                "amount": "5.00",
                "date": "2026-01-01",
                "account_id": str(account_id),
            },
        )
        assert "hx-swap-oob" not in r.text

    def test_update_unknown_returns_404(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        r = client.put(
            "/transactions/99999",
            data={
                "type": "expense",
                "amount": "1.00",
                "date": "2026-01-01",
                "account_id": str(account_id),
            },
        )
        assert r.status_code == 404


class TestTransactionsDelete:
    def test_deletes_and_returns_empty(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        tx_id = _insert_tx(conn)
        r = client.delete(f"/transactions/{tx_id}")
        assert r.status_code == 200
        assert r.text == ""


class TestBulkDeleteTransactions:
    def test_bulk_delete_removes_all_given_ids(self, conn: sqlite3.Connection) -> None:
        id1 = _insert_tx(conn, amount=10.0)
        id2 = _insert_tx(conn, amount=20.0)
        svc.bulk_delete_transactions(conn, [id1, id2])
        conn.commit()
        assert svc.get_transaction(conn, id1) is None
        assert svc.get_transaction(conn, id2) is None

    def test_bulk_delete_only_removes_given_ids(self, conn: sqlite3.Connection) -> None:
        id1 = _insert_tx(conn, amount=10.0)
        id2 = _insert_tx(conn, amount=20.0)
        svc.bulk_delete_transactions(conn, [id1])
        conn.commit()
        assert svc.get_transaction(conn, id2) is not None

    def test_bulk_delete_empty_list_does_nothing(
        self, conn: sqlite3.Connection
    ) -> None:
        id1 = _insert_tx(conn)
        svc.bulk_delete_transactions(conn, [])
        conn.commit()
        assert svc.get_transaction(conn, id1) is not None

    def test_router_bulk_delete_redirects(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        tx_id = _insert_tx(conn)
        r = client.post(
            "/transactions/bulk-delete",
            data={"ids": str(tx_id)},
            follow_redirects=False,
        )
        assert r.status_code == 303

    def test_router_bulk_delete_persists_deletion(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        id1 = _insert_tx(conn, amount=10.0)
        id2 = _insert_tx(conn, amount=20.0)
        client.post(
            "/transactions/bulk-delete",
            data={"ids": [str(id1), str(id2)]},
        )
        assert svc.get_transaction(conn, id1) is None
        assert svc.get_transaction(conn, id2) is None
