"""Tests for the CSV import service and router."""

from __future__ import annotations

import io
import re
import sqlite3
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moneycockpit.services import csv_import as svc
from moneycockpit.services.csv_import import ColumnMapping, ImportResult, MappedRow

# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

_CSV_SEMICOLON = (
    "Datum;Betrag;Typ;Beschreibung\n"
    "01.03.2026;-49,99;Lastschrift;Supermarkt\n"
    "15.03.2026;2500,00;Gutschrift;Gehalt\n"
    "20.03.2026;-12,50;Lastschrift;\n"
)

_CSV_COMMA = "Date,Amount,Description\n2026-03-01,-49.99,Supermarket\n2026-03-15,2500.00,Salary\n"


def _first_account_id(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]


def _write_temp_csv(content: str) -> Path:
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8")
    f.write(content)
    f.close()
    return Path(f.name)


def _default_mapping() -> ColumnMapping:
    return ColumnMapping(
        date_column="Datum",
        date_format="%d.%m.%Y",
        amount_column="Betrag",
        amount_decimal_separator=",",
        type_column="Typ",
        type_income_value="Gutschrift",
        description_column="Beschreibung",
    )


def _profile_kwargs() -> dict:
    """Keyword args for create_profile (service call)."""
    return dict(
        name="ING Girokonto",
        date_column="Datum",
        date_format="%d.%m.%Y",
        amount_column="Betrag",
        amount_decimal_separator=",",
        type_column="Typ",
        type_income_value="Gutschrift",
        description_column="Beschreibung",
        category_column=None,
        csv_delimiter=";",
        csv_encoding="utf-8",
    )


def _profile_form_data() -> dict:
    """String-safe form data for creating a profile via the router."""
    return {k: v for k, v in _profile_kwargs().items() if v is not None}


def _upload_csv(client: TestClient, account_id: int) -> str:
    """Upload _CSV_SEMICOLON, return the temp_id from the mapping form."""
    r = client.post(
        "/csv-import/map",
        data={
            "account_id": str(account_id),
            "csv_delimiter": ";",
            "csv_encoding": "utf-8",
        },
        files={"file": ("export.csv", io.BytesIO(_CSV_SEMICOLON.encode()), "text/csv")},
    )
    assert r.status_code == 200, r.text
    match = re.search(r'name="temp_id"\s+value="([^"]+)"', r.text)
    assert match, f"temp_id hidden input not found in map response:\n{r.text}"
    return match.group(1)


def _mapping_form(account_id: int, temp_id: str) -> dict:
    return {
        "temp_id": temp_id,
        "account_id": str(account_id),
        "date_column": "Datum",
        "date_format": "%d.%m.%Y",
        "amount_column": "Betrag",
        "amount_decimal_separator": ",",
        "type_column": "Typ",
        "type_income_value": "Gutschrift",
        "description_column": "Beschreibung",
        "csv_delimiter": ";",
        "csv_encoding": "utf-8",
    }


def _make_mapped_row(**kwargs) -> MappedRow:
    defaults = dict(
        date="2026-03-01",
        amount=49.99,
        type_="expense",
        description="Test",
        category_name=None,
    )
    return MappedRow(**{**defaults, **kwargs})


# ---------------------------------------------------------------------------
# parse_csv
# ---------------------------------------------------------------------------


class TestParseCsv:
    def test_returns_headers_and_rows(self) -> None:
        path = _write_temp_csv(_CSV_SEMICOLON)
        headers, rows = svc.parse_csv(path, delimiter=";", encoding="utf-8")
        assert headers == ["Datum", "Betrag", "Typ", "Beschreibung"]
        assert len(rows) == 3

    def test_row_values_accessible_by_column_name(self) -> None:
        path = _write_temp_csv(_CSV_SEMICOLON)
        _, rows = svc.parse_csv(path, delimiter=";", encoding="utf-8")
        assert rows[0]["Datum"] == "01.03.2026"
        assert rows[0]["Betrag"] == "-49,99"

    def test_comma_delimiter(self) -> None:
        path = _write_temp_csv(_CSV_COMMA)
        headers, rows = svc.parse_csv(path, delimiter=",", encoding="utf-8")
        assert "Date" in headers
        assert len(rows) == 2

    def test_header_only_csv_returns_empty_rows(self) -> None:
        path = _write_temp_csv("Datum;Betrag\n")
        headers, rows = svc.parse_csv(path, delimiter=";", encoding="utf-8")
        assert headers == ["Datum", "Betrag"]
        assert rows == []


# ---------------------------------------------------------------------------
# map_rows
# ---------------------------------------------------------------------------


class TestMapRows:
    def test_maps_income_row(self) -> None:
        raw = [
            {
                "Datum": "15.03.2026",
                "Betrag": "2500,00",
                "Typ": "Gutschrift",
                "Beschreibung": "Gehalt",
            }
        ]
        rows = svc.map_rows(raw, _default_mapping())
        assert rows[0].type_ == "income"
        assert rows[0].amount == 2500.00
        assert rows[0].date == "2026-03-15"
        assert rows[0].description == "Gehalt"

    def test_maps_expense_row(self) -> None:
        raw = [
            {
                "Datum": "01.03.2026",
                "Betrag": "-49,99",
                "Typ": "Lastschrift",
                "Beschreibung": "Supermarkt",
            }
        ]
        rows = svc.map_rows(raw, _default_mapping())
        assert rows[0].type_ == "expense"
        assert rows[0].amount == 49.99

    def test_derives_type_from_negative_amount_sign(self) -> None:
        mapping = ColumnMapping(
            date_column="Datum",
            date_format="%d.%m.%Y",
            amount_column="Betrag",
            amount_decimal_separator=",",
        )
        raw = [{"Datum": "01.03.2026", "Betrag": "-49,99"}]
        rows = svc.map_rows(raw, mapping)
        assert rows[0].type_ == "expense"
        assert rows[0].amount == 49.99

    def test_derives_type_from_positive_amount_sign(self) -> None:
        mapping = ColumnMapping(
            date_column="Datum",
            date_format="%d.%m.%Y",
            amount_column="Betrag",
            amount_decimal_separator=",",
        )
        raw = [{"Datum": "15.03.2026", "Betrag": "2500,00"}]
        rows = svc.map_rows(raw, mapping)
        assert rows[0].type_ == "income"

    def test_decimal_dot_separator(self) -> None:
        mapping = ColumnMapping(
            date_column="Date",
            date_format="%Y-%m-%d",
            amount_column="Amount",
            amount_decimal_separator=".",
        )
        raw = [{"Date": "2026-03-01", "Amount": "-49.99"}]
        rows = svc.map_rows(raw, mapping)
        assert rows[0].amount == pytest.approx(49.99)

    def test_empty_description_stored_as_none(self) -> None:
        raw = [
            {"Datum": "01.03.2026", "Betrag": "-10,00", "Typ": "Lastschrift", "Beschreibung": ""}
        ]
        rows = svc.map_rows(raw, _default_mapping())
        assert rows[0].description is None

    def test_is_duplicate_defaults_to_false(self) -> None:
        raw = [
            {
                "Datum": "01.03.2026",
                "Betrag": "-10,00",
                "Typ": "Lastschrift",
                "Beschreibung": "Test",
            }
        ]
        rows = svc.map_rows(raw, _default_mapping())
        assert rows[0].is_duplicate is False

    def test_date_converted_to_iso_format(self) -> None:
        raw = [
            {"Datum": "05.01.2026", "Betrag": "-1,00", "Typ": "Lastschrift", "Beschreibung": "x"}
        ]
        rows = svc.map_rows(raw, _default_mapping())
        assert rows[0].date == "2026-01-05"


# ---------------------------------------------------------------------------
# detect_duplicates
# ---------------------------------------------------------------------------


class TestDetectDuplicates:
    def _insert_existing(self, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date, description)"
            " VALUES (?, ?, ?, ?, ?)",
            (account_id, "expense", 49.99, "2026-03-01", "Supermarkt"),
        )
        conn.commit()

    def test_marks_matching_row_as_duplicate(self, conn: sqlite3.Connection) -> None:
        self._insert_existing(conn)
        rows = [_make_mapped_row(date="2026-03-01", amount=49.99, description="Supermarkt")]
        result = svc.detect_duplicates(conn, _first_account_id(conn), rows)
        assert result[0].is_duplicate is True

    def test_different_date_not_duplicate(self, conn: sqlite3.Connection) -> None:
        self._insert_existing(conn)
        rows = [_make_mapped_row(date="2026-03-02", amount=49.99, description="Supermarkt")]
        result = svc.detect_duplicates(conn, _first_account_id(conn), rows)
        assert result[0].is_duplicate is False

    def test_different_amount_not_duplicate(self, conn: sqlite3.Connection) -> None:
        self._insert_existing(conn)
        rows = [_make_mapped_row(date="2026-03-01", amount=50.00, description="Supermarkt")]
        result = svc.detect_duplicates(conn, _first_account_id(conn), rows)
        assert result[0].is_duplicate is False

    def test_different_description_not_duplicate(self, conn: sqlite3.Connection) -> None:
        self._insert_existing(conn)
        rows = [_make_mapped_row(date="2026-03-01", amount=49.99, description="Anders")]
        result = svc.detect_duplicates(conn, _first_account_id(conn), rows)
        assert result[0].is_duplicate is False

    def test_null_description_matches_null_in_db(self, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date, description)"
            " VALUES (?, ?, ?, ?, NULL)",
            (account_id, "expense", 10.00, "2026-03-05"),
        )
        conn.commit()
        rows = [_make_mapped_row(date="2026-03-05", amount=10.00, description=None)]
        result = svc.detect_duplicates(conn, account_id, rows)
        assert result[0].is_duplicate is True

    def test_empty_string_description_matches_null_in_db(self, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date, description)"
            " VALUES (?, ?, ?, ?, NULL)",
            (account_id, "expense", 10.00, "2026-03-05"),
        )
        conn.commit()
        rows = [_make_mapped_row(date="2026-03-05", amount=10.00, description="")]
        result = svc.detect_duplicates(conn, account_id, rows)
        assert result[0].is_duplicate is True

    def test_no_existing_transactions_no_duplicates(self, conn: sqlite3.Connection) -> None:
        rows = [_make_mapped_row(date="2026-03-01", amount=99.00, description="Test")]
        result = svc.detect_duplicates(conn, _first_account_id(conn), rows)
        assert result[0].is_duplicate is False


# ---------------------------------------------------------------------------
# execute_import
# ---------------------------------------------------------------------------


class TestExecuteImport:
    def test_imports_all_non_duplicate_rows(self, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        rows = [
            _make_mapped_row(date="2026-03-01", amount=49.99, description="Test"),
            _make_mapped_row(
                date="2026-03-15", amount=2500.00, type_="income", description="Gehalt"
            ),
        ]
        result = svc.execute_import(conn, account_id, rows)
        assert result.imported == 2
        assert result.skipped == 0

    def test_skips_rows_marked_as_duplicate(self, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        rows = [
            _make_mapped_row(date="2026-03-01", amount=49.99, is_duplicate=True),
            _make_mapped_row(
                date="2026-03-15", amount=2500.00, type_="income", description="Gehalt"
            ),
        ]
        result = svc.execute_import(conn, account_id, rows)
        assert result.imported == 1
        assert result.skipped == 1

    def test_imported_rows_exist_in_db(self, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        rows = [_make_mapped_row(date="2026-03-01", amount=99.00, description="Import Test")]
        svc.execute_import(conn, account_id, rows)
        conn.commit()
        row = conn.execute(
            "SELECT * FROM transactions WHERE description = 'Import Test'"
        ).fetchone()
        assert row is not None
        assert row["amount"] == 99.00
        assert row["date"] == "2026-03-01"

    def test_all_duplicates_returns_zero_imported(self, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        rows = [_make_mapped_row(date="2026-03-01", amount=1.00, is_duplicate=True)]
        result = svc.execute_import(conn, account_id, rows)
        assert result.imported == 0
        assert result.skipped == 1

    def test_returns_import_result_dataclass(self, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        rows = [_make_mapped_row(date="2026-03-01", amount=1.00)]
        result = svc.execute_import(conn, account_id, rows)
        assert isinstance(result, ImportResult)


# ---------------------------------------------------------------------------
# Import Profile CRUD (service)
# ---------------------------------------------------------------------------


class TestImportProfileCrud:
    def test_list_empty(self, conn: sqlite3.Connection) -> None:
        assert svc.list_profiles(conn) == []

    def test_create_and_list(self, conn: sqlite3.Connection) -> None:
        svc.create_profile(conn, **_profile_kwargs())
        conn.commit()
        profiles = svc.list_profiles(conn)
        assert len(profiles) == 1
        assert profiles[0].name == "ING Girokonto"

    def test_created_profile_has_correct_fields(self, conn: sqlite3.Connection) -> None:
        profile = svc.create_profile(conn, **_profile_kwargs())
        conn.commit()
        assert profile.date_column == "Datum"
        assert profile.date_format == "%d.%m.%Y"
        assert profile.csv_delimiter == ";"

    def test_get_profile_by_id(self, conn: sqlite3.Connection) -> None:
        profile = svc.create_profile(conn, **_profile_kwargs())
        conn.commit()
        fetched = svc.get_profile(conn, profile.id)
        assert fetched is not None
        assert fetched.name == "ING Girokonto"

    def test_get_nonexistent_returns_none(self, conn: sqlite3.Connection) -> None:
        assert svc.get_profile(conn, 99999) is None

    def test_delete_profile(self, conn: sqlite3.Connection) -> None:
        profile = svc.create_profile(conn, **_profile_kwargs())
        conn.commit()
        svc.delete_profile(conn, profile.id)
        conn.commit()
        assert svc.get_profile(conn, profile.id) is None


# ---------------------------------------------------------------------------
# Router – upload page
# ---------------------------------------------------------------------------


class TestUploadPage:
    def test_returns_200(self, client: TestClient) -> None:
        assert client.get("/csv-import").status_code == 200

    def test_shows_file_input(self, client: TestClient) -> None:
        r = client.get("/csv-import")
        assert 'type="file"' in r.text

    def test_shows_account_select(self, client: TestClient) -> None:
        r = client.get("/csv-import")
        assert "Konto" in r.text

    def test_no_profiles_initially(self, client: TestClient) -> None:
        r = client.get("/csv-import")
        assert "ING Girokonto" not in r.text


# ---------------------------------------------------------------------------
# Router – map step
# ---------------------------------------------------------------------------


class TestMapStep:
    def test_returns_200_with_valid_csv(self, client: TestClient, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        r = client.post(
            "/csv-import/map",
            data={"account_id": str(account_id), "csv_delimiter": ";", "csv_encoding": "utf-8"},
            files={"file": ("export.csv", io.BytesIO(_CSV_SEMICOLON.encode()), "text/csv")},
        )
        assert r.status_code == 200

    def test_shows_csv_column_headers(self, client: TestClient, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        r = client.post(
            "/csv-import/map",
            data={"account_id": str(account_id), "csv_delimiter": ";", "csv_encoding": "utf-8"},
            files={"file": ("export.csv", io.BytesIO(_CSV_SEMICOLON.encode()), "text/csv")},
        )
        assert "Datum" in r.text
        assert "Betrag" in r.text
        assert "Beschreibung" in r.text

    def test_response_contains_temp_id_hidden_input(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        r = client.post(
            "/csv-import/map",
            data={"account_id": str(account_id), "csv_delimiter": ";", "csv_encoding": "utf-8"},
            files={"file": ("export.csv", io.BytesIO(_CSV_SEMICOLON.encode()), "text/csv")},
        )
        assert 'name="temp_id"' in r.text


# ---------------------------------------------------------------------------
# Router – preview step
# ---------------------------------------------------------------------------


class TestPreviewStep:
    def test_returns_200(self, client: TestClient, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        r = client.post("/csv-import/preview", data=_mapping_form(account_id, temp_id))
        assert r.status_code == 200

    def test_shows_mapped_row_descriptions(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        r = client.post("/csv-import/preview", data=_mapping_form(account_id, temp_id))
        assert "Supermarkt" in r.text
        assert "Gehalt" in r.text

    def test_contains_confirm_form(self, client: TestClient, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        r = client.post("/csv-import/preview", data=_mapping_form(account_id, temp_id))
        assert "/csv-import/confirm" in r.text


# ---------------------------------------------------------------------------
# Router – confirm step
# ---------------------------------------------------------------------------


class TestConfirmStep:
    def test_returns_200(self, client: TestClient, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        r = client.post("/csv-import/confirm", data=_mapping_form(account_id, temp_id))
        assert r.status_code == 200

    def test_shows_imported_count(self, client: TestClient, conn: sqlite3.Connection) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        r = client.post("/csv-import/confirm", data=_mapping_form(account_id, temp_id))
        assert "3" in r.text

    def test_transactions_persisted_in_db(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        client.post("/csv-import/confirm", data=_mapping_form(account_id, temp_id))
        count = conn.execute(
            "SELECT COUNT(*) FROM transactions WHERE account_id = ?", (account_id,)
        ).fetchone()[0]
        assert count == 3

    def test_description_override_is_persisted(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        data = _mapping_form(account_id, temp_id)
        # Override first row's description
        data["row_description"] = ["Angepasste Beschreibung", "Gehalt", ""]
        data["row_category_id"] = ["", "", ""]
        client.post("/csv-import/confirm", data=data)
        row = conn.execute(
            "SELECT description FROM transactions WHERE description = 'Angepasste Beschreibung'"
        ).fetchone()
        assert row is not None

    def test_category_override_is_persisted(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        cat_id = conn.execute("SELECT id FROM categories LIMIT 1").fetchone()[0]
        temp_id = _upload_csv(client, account_id)
        data = _mapping_form(account_id, temp_id)
        data["row_description"] = ["Supermarkt", "Gehalt", ""]
        data["row_category_id"] = [str(cat_id), "", ""]
        data["row_date"] = ["2026-03-01", "2026-03-15", "2026-03-20"]
        data["row_amount"] = ["49.99", "2500.00", "12.50"]
        data["row_type"] = ["expense", "income", "expense"]
        client.post("/csv-import/confirm", data=data)
        row = conn.execute(
            "SELECT category_id FROM transactions WHERE description = 'Supermarkt'"
        ).fetchone()
        assert row is not None
        assert row["category_id"] == cat_id

    def test_date_override_is_persisted(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        data = _mapping_form(account_id, temp_id)
        data["row_description"] = ["Supermarkt", "Gehalt", ""]
        data["row_category_id"] = ["", "", ""]
        data["row_date"] = ["2026-01-01", "2026-03-15", "2026-03-20"]
        data["row_amount"] = ["49.99", "2500.00", "12.50"]
        data["row_type"] = ["expense", "income", "expense"]
        client.post("/csv-import/confirm", data=data)
        row = conn.execute(
            "SELECT date FROM transactions WHERE description = 'Supermarkt'"
        ).fetchone()
        assert row is not None
        assert row["date"] == "2026-01-01"

    def test_amount_override_is_persisted(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        data = _mapping_form(account_id, temp_id)
        data["row_description"] = ["Supermarkt", "Gehalt", ""]
        data["row_category_id"] = ["", "", ""]
        data["row_date"] = ["2026-03-01", "2026-03-15", "2026-03-20"]
        data["row_amount"] = ["99.99", "2500.00", "12.50"]
        data["row_type"] = ["expense", "income", "expense"]
        client.post("/csv-import/confirm", data=data)
        row = conn.execute(
            "SELECT amount FROM transactions WHERE description = 'Supermarkt'"
        ).fetchone()
        assert row is not None
        assert row["amount"] == pytest.approx(99.99)

    def test_type_override_is_persisted(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        account_id = _first_account_id(conn)
        temp_id = _upload_csv(client, account_id)
        data = _mapping_form(account_id, temp_id)
        data["row_description"] = ["Supermarkt", "Gehalt", ""]
        data["row_category_id"] = ["", "", ""]
        data["row_date"] = ["2026-03-01", "2026-03-15", "2026-03-20"]
        data["row_amount"] = ["49.99", "2500.00", "12.50"]
        data["row_type"] = ["income", "income", "expense"]
        client.post("/csv-import/confirm", data=data)
        row = conn.execute(
            "SELECT type FROM transactions WHERE description = 'Supermarkt'"
        ).fetchone()
        assert row is not None
        assert row["type"] == "income"


# ---------------------------------------------------------------------------
# Router – profile endpoints
# ---------------------------------------------------------------------------


class TestProfileEndpoints:
    def test_create_profile_returns_200(self, client: TestClient) -> None:
        r = client.post("/csv-import/profiles", data=_profile_form_data())
        assert r.status_code == 200

    def test_created_profile_visible_on_upload_page(self, client: TestClient) -> None:
        client.post("/csv-import/profiles", data=_profile_form_data())
        r = client.get("/csv-import")
        assert "ING Girokonto" in r.text

    def test_delete_profile_returns_200(self, client: TestClient, conn: sqlite3.Connection) -> None:
        svc.create_profile(conn, **_profile_kwargs())
        conn.commit()
        profile_id = svc.list_profiles(conn)[0].id
        r = client.delete(f"/csv-import/profiles/{profile_id}")
        assert r.status_code == 200

    def test_deleted_profile_not_visible_on_upload_page(
        self, client: TestClient, conn: sqlite3.Connection
    ) -> None:
        svc.create_profile(conn, **_profile_kwargs())
        conn.commit()
        profile_id = svc.list_profiles(conn)[0].id
        client.delete(f"/csv-import/profiles/{profile_id}")
        r = client.get("/csv-import")
        assert "ING Girokonto" not in r.text
