#!/usr/bin/env python3
"""Regenerate the Notes table in Readme.md from the notes under docs/en."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote
import re

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "Readme.md"
DOCS = ROOT / "docs" / "en"

START_MARKER = "<!-- notes:start -->"
END_MARKER = "<!-- notes:end -->"
LEVEL_PATTERN = re.compile(r"[a-c][12]", re.IGNORECASE)


def escape_cell(value: str) -> str:
    return value.replace("|", r"\|")


def get_title(path: Path) -> str:
    """Build a short topic title from the note's first heading."""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            title = line[2:].split(" (", 1)[0].strip()
            if title.endswith(" in Finnish"):
                title = title[: -len(" in Finnish")]
            return title
    return path.stem.replace("_", " ").replace("-", " ").title()


def collect_notes() -> list[tuple[str, str, str]]:
    notes = []
    for path in DOCS.rglob("*.md"):
        relative = path.relative_to(DOCS)
        if len(relative.parts) < 2:
            continue
        if not LEVEL_PATTERN.fullmatch(relative.parts[0]):
            continue
        level = relative.parts[0].upper()
        title = get_title(path)
        link = quote(path.relative_to(ROOT).as_posix(), safe="/")
        notes.append((level, title, link))
    notes.sort(key=lambda note: (note[0], note[1].casefold()))
    return notes


def build_table(notes: list[tuple[str, str, str]]) -> str:
    rows = [
        (
            escape_cell(title),
            escape_cell(level),
            f"[{escape_cell(title.lower())}]({link})",
        )
        for level, title, link in notes
    ]
    headers = ("Topic", "Level", "Link")
    widths = [
        max(len(headers[i]), *(len(row[i]) for row in rows)) for i in range(3)
    ]

    def format_row(row: tuple[str, str, str]) -> str:
        return "| " + " | ".join(
            value.ljust(width) for value, width in zip(row, widths)
        ) + " |"

    separator = "| " + " | ".join("-" * width for width in widths) + " |"
    return "\n".join([format_row(headers), separator, *(format_row(row) for row in rows)])


def main() -> None:
    readme = README.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}", re.DOTALL
    )
    if not pattern.search(readme):
        raise SystemExit(
            f"Could not find {START_MARKER} and {END_MARKER} in {README.name}"
        )

    table = build_table(collect_notes())
    replacement = f"{START_MARKER}\n\n{table}\n\n{END_MARKER}"
    with README.open("w", encoding="utf-8", newline="\n") as file:
        file.write(pattern.sub(replacement, readme, count=1))


if __name__ == "__main__":
    main()
