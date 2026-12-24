"""Writes Credits.xlsx, which links every file name to its author and license."""

from pathlib import Path, PurePosixPath

import xlsxwriter

from catalog import Record

COLUMNS = [
    ("File name", 45),
    ("Author", 28),
    ("Credit required", 15),
    ("Credit to paste", 70),
    ("Title", 40),
    ("License", 14),
    ("Source", 36),
    ("License link", 48),
    ("Folder", 32),
    ("Tags", 60),
]


def write_credits(records: list[Record], path: Path) -> None:
    partial = path.with_name("Credits.part.xlsx")
    # Titles come from strangers, so nothing may turn into a formula or a live link.
    options = {"constant_memory": True, "strings_to_formulas": False, "strings_to_urls": False}
    with xlsxwriter.Workbook(partial, options) as book:
        sheet = book.add_worksheet("Credits")
        heading = book.add_format({"bold": True, "bg_color": "#DDE6F0", "bottom": 1})
        for column, (name, width) in enumerate(COLUMNS):
            sheet.set_column(column, column, width)
            sheet.write_string(0, column, name, heading)
        for row, record in enumerate(records, start=1):
            for column, value in enumerate(_cells(record)):
                sheet.write_string(row, column, value)
        sheet.freeze_panes(1, 1)
        sheet.autofilter(0, 0, max(len(records), 1), len(COLUMNS) - 1)
    partial.replace(path)


def _cells(record: Record) -> list[str]:
    file = PurePosixPath(record.filepath)
    return [
        file.name,
        record.author or "Unknown",
        "Yes" if record.license_id.startswith("CC-BY") else "No",
        credit_line(record),
        record.title,
        record.license_id,
        record.source_url,
        record.license_url,
        str(file.parent),
        ", ".join(record.tags)[:1000],
    ]


def credit_line(record: Record) -> str:
    author = record.author or "Unknown"
    return f'"{record.title}" by {author}, {record.source_url}, {record.license_id}'
