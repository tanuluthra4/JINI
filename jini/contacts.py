"""Contact storage in SQLite."""

import re
import sqlite3
from contextlib import closing


class Contacts:
    def __init__(self, path: str, country_code: str = "+91"):
        self.path = path
        self.country_code = country_code
        self._run("CREATE TABLE IF NOT EXISTS contacts (name TEXT, phone TEXT)")

    def _run(self, sql: str, args: tuple = ()) -> list:
        with closing(sqlite3.connect(self.path)) as conn, conn:
            return conn.execute(sql, args).fetchall()

    def normalise(self, phone: str) -> str:
        digits = re.sub(r"[\s()-]", "", phone)
        if re.fullmatch(r"\d{10}", digits):
            digits = self.country_code + digits
        if not re.fullmatch(r"\+\d{8,15}", digits):
            raise ValueError(f"Not a valid phone number: {phone}")
        return digits

    def add(self, name: str, phone: str) -> None:
        name = name.strip().lower()
        number = self.normalise(phone)
        self._run("DELETE FROM contacts WHERE lower(name) = ?", (name,))
        self._run("INSERT INTO contacts (name, phone) VALUES (?, ?)", (name, number))

    def find(self, name: str) -> str | None:
        """Exact match only: a near match must never message the wrong person."""
        rows = self._run(
            "SELECT DISTINCT phone FROM contacts WHERE lower(name) = ?", (name.strip().lower(),)
        )
        if len(rows) != 1:
            return None
        return self.normalise(rows[0][0])
