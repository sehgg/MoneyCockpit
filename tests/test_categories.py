"""Tests for the categories service and router."""

from __future__ import annotations

import sqlite3

import pytest
from fastapi.testclient import TestClient

from moneycockpit.services import categories as svc


# ---------------------------------------------------------------------------
# Service – categories
# ---------------------------------------------------------------------------


class TestListCategories:
    def test_returns_seeded_defaults(self, conn: sqlite3.Connection) -> None:
        cats = svc.list_categories(conn)
        names = {c.name for c in cats}
        assert "Lebensmittel" in names
        assert "Gehalt" in names

    def test_ordered_by_name(self, conn: sqlite3.Connection) -> None:
        cats = svc.list_categories(conn)
        names = [c.name for c in cats]
        assert names == sorted(names, key=str.lower)


class TestCreateCategory:
    def test_creates_and_returns_category(self, conn: sqlite3.Connection) -> None:
        cat = svc.create_category(conn, "Haustiere", "paw-print", "#FF5733")
        assert cat.id is not None
        assert cat.name == "Haustiere"
        assert cat.icon == "paw-print"
        assert cat.color == "#FF5733"

    def test_strips_whitespace_from_name(self, conn: sqlite3.Connection) -> None:
        cat = svc.create_category(conn, "  Kultur  ", "book", "#000000")
        assert cat.name == "Kultur"

    def test_duplicate_name_raises(self, conn: sqlite3.Connection) -> None:
        with pytest.raises(sqlite3.IntegrityError):
            svc.create_category(conn, "Lebensmittel", "shopping-cart", "#FF0000")


class TestGetCategory:
    def test_returns_existing_category(self, conn: sqlite3.Connection) -> None:
        cat = svc.create_category(conn, "Neu", "gift", "#AABBCC")
        fetched = svc.get_category(conn, cat.id)
        assert fetched is not None
        assert fetched.name == "Neu"

    def test_returns_none_for_unknown_id(self, conn: sqlite3.Connection) -> None:
        assert svc.get_category(conn, 99999) is None


class TestUpdateCategory:
    def test_updates_all_fields(self, conn: sqlite3.Connection) -> None:
        cat = svc.create_category(conn, "Alt", "home", "#111111")
        updated = svc.update_category(conn, cat.id, "Neu", "car", "#222222")
        assert updated is not None
        assert updated.name == "Neu"
        assert updated.icon == "car"
        assert updated.color == "#222222"

    def test_duplicate_name_raises(self, conn: sqlite3.Connection) -> None:
        svc.create_category(conn, "A", "home", "#111111")
        b = svc.create_category(conn, "B", "car", "#222222")
        with pytest.raises(sqlite3.IntegrityError):
            svc.update_category(conn, b.id, "A", "car", "#222222")


class TestDeleteCategory:
    def test_deletes_category(self, conn: sqlite3.Connection) -> None:
        cat = svc.create_category(conn, "Temp", "gift", "#000000")
        svc.delete_category(conn, cat.id)
        conn.commit()
        assert svc.get_category(conn, cat.id) is None

    def test_transactions_keep_null_category(self, conn: sqlite3.Connection) -> None:
        """ON DELETE SET NULL: transactions must not be deleted with the category."""
        cat = svc.create_category(conn, "Wegfall", "zap", "#000000")
        account_id = conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]
        conn.execute(
            "INSERT INTO transactions (account_id, category_id, type, amount, date) "
            "VALUES (?, ?, 'expense', 10, '2026-01-01')",
            (account_id, cat.id),
        )
        conn.commit()
        svc.delete_category(conn, cat.id)
        conn.commit()
        tx = conn.execute("SELECT category_id FROM transactions WHERE account_id = ?", (account_id,)).fetchone()
        assert tx is not None
        assert tx["category_id"] is None


# ---------------------------------------------------------------------------
# Service – icons
# ---------------------------------------------------------------------------


class TestListIcons:
    def test_returns_seeded_icons(self, conn: sqlite3.Connection) -> None:
        icons = svc.list_icons(conn)
        assert len(icons) == 30

    def test_ordered_by_label(self, conn: sqlite3.Connection) -> None:
        icons = svc.list_icons(conn)
        labels = [i.label for i in icons]
        assert labels == sorted(labels, key=str.lower)


class TestCreateIcon:
    def test_creates_icon(self, conn: sqlite3.Connection) -> None:
        icon = svc.create_icon(conn, "wallet", "Geldbörse")
        assert icon.name == "wallet"
        assert icon.label == "Geldbörse"

    def test_duplicate_name_raises(self, conn: sqlite3.Connection) -> None:
        with pytest.raises(sqlite3.IntegrityError):
            svc.create_icon(conn, "home", "Duplikat")


class TestDeleteIcon:
    def test_deletes_icon(self, conn: sqlite3.Connection) -> None:
        icon = svc.create_icon(conn, "x-icon", "Test")
        svc.delete_icon(conn, icon.id)
        conn.commit()
        icons = svc.list_icons(conn)
        assert all(i.name != "x-icon" for i in icons)


# ---------------------------------------------------------------------------
# Router tests
# ---------------------------------------------------------------------------


class TestCategoriesPage:
    def test_returns_200(self, client: TestClient) -> None:
        assert client.get("/categories").status_code == 200

    def test_contains_seeded_categories(self, client: TestClient) -> None:
        r = client.get("/categories")
        assert "Lebensmittel" in r.text
        assert "Gehalt" in r.text

    def test_contains_icon_management_section(self, client: TestClient) -> None:
        r = client.get("/categories")
        assert "Verfügbare Icons" in r.text


class TestCategoriesNewForm:
    def test_returns_200(self, client: TestClient) -> None:
        assert client.get("/categories/new").status_code == 200

    def test_contains_icon_picker(self, client: TestClient) -> None:
        r = client.get("/categories/new")
        assert 'type="radio"' in r.text
        assert 'name="icon"' in r.text

    def test_contains_color_input(self, client: TestClient) -> None:
        r = client.get("/categories/new")
        assert 'type="color"' in r.text


class TestCategoriesCreate:
    def test_creates_category(self, client: TestClient) -> None:
        r = client.post(
            "/categories",
            data={"name": "Streaming", "icon": "tv", "color": "#1E88E5"},
        )
        assert r.status_code == 200
        assert "Streaming" in r.text

    def test_duplicate_returns_error_html(self, client: TestClient) -> None:
        r = client.post(
            "/categories",
            data={"name": "Lebensmittel", "icon": "shopping-cart", "color": "#000000"},
        )
        assert r.status_code == 200
        assert "existiert bereits" in r.text


class TestCategoriesDelete:
    def test_deletes_and_returns_empty(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        cat = svc.create_category(conn, "Löschbar", "gift", "#AABBCC")
        conn.commit()
        r = client.delete(f"/categories/{cat.id}")
        assert r.status_code == 200
        assert r.text == ""


class TestIconsCreate:
    def test_creates_icon_and_returns_list(self, client: TestClient) -> None:
        r = client.post(
            "/categories/icons",
            data={"icon_name": "wallet", "icon_label": "Geldbörse"},
        )
        assert r.status_code == 200
        assert "Geldbörse" in r.text

    def test_duplicate_is_silently_ignored(self, client: TestClient) -> None:
        r = client.post(
            "/categories/icons",
            data={"icon_name": "home", "icon_label": "Duplikat"},
        )
        assert r.status_code == 200


class TestIconsDelete:
    def test_deletes_and_returns_empty(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        icon = svc.create_icon(conn, "test-icon", "Test")
        conn.commit()
        r = client.delete(f"/categories/icons/{icon.id}")
        assert r.status_code == 200
        assert r.text == ""
