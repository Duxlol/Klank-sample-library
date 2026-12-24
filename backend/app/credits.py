"""Saves who to credit for the sounds of a collection, as text and as an Excel file."""

import re
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import xlsxwriter

REQUIRED = "Required"
NOT_REQUIRED = "Not required"
CHECK = "Check the license"

# Only plain CC BY. "CC-BY-NC-4.0" starts the same way, but does not allow every use.
CREDIT_REQUIRED_LICENSE = re.compile(r"CC-BY-\d+\.\d+")
FREE_LICENSES = {"CC0-1.0", "PDM-1.0"}

SECTIONS = (
    (REQUIRED, "Credit these. The sounds may have been edited."),
    (NOT_REQUIRED, "No credit needed"),
    (CHECK, "Check these before you release anything. Their license is unknown or has limits."),
)
COLUMNS = (
    ("File name", 45),
    ("Author", 28),
    ("Credit", 18),
    ("Credit to paste", 70),
    ("Title", 40),
    ("License", 14),
    ("Source", 36),
    ("License link", 48),
)


@dataclass(frozen=True)
class Credit:
    """One source of one sound. A sound that came from two places has two."""

    sample_id: int
    filename: str
    title: str | None
    author: str | None
    source_url: str | None
    license_id: str
    license_url: str | None

    @property
    def need(self) -> str:
        if CREDIT_REQUIRED_LICENSE.fullmatch(self.license_id):
            return REQUIRED
        return NOT_REQUIRED if self.license_id in FREE_LICENSES else CHECK

    @property
    def line(self) -> str:
        by = self.author or "an unknown author"
        parts = (
            f'"{self.title}" by {by}' if self.title else self.filename,
            self.source_url,
            f"license {self.license_id}",
            self.license_url,
        )
        return ", ".join(part for part in parts if part)


def read_credits(connection: sqlite3.Connection, collection_id: int) -> list[Credit]:
    # This includes sounds whose file was edited later, because a song may still use them.
    rows = connection.execute(
        """
        SELECT samples.id AS sample_id, filename, title, author, source_url, license_url,
            coalesce(license_id, 'unknown') AS license_id
        FROM collection_samples
        JOIN samples ON samples.id = collection_samples.sample_id
        LEFT JOIN sample_sources ON sample_sources.sample_id = samples.id
        LEFT JOIN sources ON sources.id = source_id
        WHERE collection_id = ?
        ORDER BY filename COLLATE NOCASE, samples.id, sources.id
        """,
        (collection_id,),
    )
    return [Credit(**dict(row)) for row in rows]


def credit_files(folder: Path, collection: str) -> tuple[Path, Path]:
    """The text file and the Excel file for a collection."""
    # Windows does not allow these characters, and a slash would lead out of the folder.
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", collection)
    return folder / f"{name} credits.txt", folder / f"{name} credits.xlsx"


def save_credits(credits: list[Credit], collection: str, files: tuple[Path, Path]) -> None:
    text_file, excel_file = files
    partial_text = text_file.with_name(f"{text_file.name}.part")
    partial_excel = excel_file.with_name(f"{excel_file.name}.part")
    try:
        partial_text.write_text(_as_text(credits, collection), encoding="utf-8")
        _write_excel(credits, partial_excel)
        # Excel locks a file that is open in it, so this one fails first and both stay as they were.
        partial_excel.replace(excel_file)
        partial_text.replace(text_file)
    finally:
        partial_text.unlink(missing_ok=True)
        partial_excel.unlink(missing_ok=True)


def _as_text(credits: list[Credit], collection: str) -> str:
    parts = [f"Credits for {collection}"]
    for need, heading in SECTIONS:
        lines = _unique(
            f"{credit.filename}: {credit.line}" if need == CHECK and credit.title else credit.line
            for credit in credits
            if credit.need == need
        )
        if lines:
            parts.append("\n".join([heading, "", *lines]))
    return "\n\n\n".join(parts) + "\n"


def _unique(lines: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(lines))


def _write_excel(credits: list[Credit], path: Path) -> None:
    # Titles come from strangers, so nothing may turn into a formula or a live link.
    options = {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False}
    with xlsxwriter.Workbook(path, options) as book:
        sheet = book.add_worksheet("Credits")
        heading = book.add_format({"bold": True, "bg_color": "#DDE6F0", "bottom": 1})
        for column, (name, width) in enumerate(COLUMNS):
            sheet.set_column(column, column, width)
            sheet.write_string(0, column, name, heading)
        for row, credit in enumerate(credits, start=1):
            cells = (
                credit.filename,
                credit.author,
                credit.need,
                credit.line,
                credit.title,
                credit.license_id,
                credit.source_url,
                credit.license_url,
            )
            for column, value in enumerate(cells):
                sheet.write_string(row, column, value or "")
        sheet.freeze_panes(1, 1)
        sheet.autofilter(0, 0, max(len(credits), 1), len(COLUMNS) - 1)
