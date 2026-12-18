# /// script
# requires-python = ">=3.12"
# dependencies = ["pyarrow"]
# ///
"""Build the Parquet version of the dataset, one row per chapter.

Run from anywhere: uv run scripts/build_parquet.py [output.parquet]
"""

import re
import sys
from itertools import pairwise
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT: Path = Path(__file__).resolve().parent.parent
BASE: Path = ROOT / "二十六史"
TOC: str = "目录.md"
DIGITS: dict[str, int] = {c: i for i, c in enumerate("〇一二三四五六七八九")} | {"零": 0}
SCHEMA: pa.Schema = pa.schema(
    [
        ("book", pa.string()),
        ("book_index", pa.int32()),
        ("chapter_index", pa.int32()),
        ("chapter", pa.string()),
        ("title", pa.string()),
        ("text", pa.string()),
        ("path", pa.string()),
    ]
)


def volume(name: str) -> int | None:
    """Parse the number in a leading 卷N, or return None."""
    match = re.match(r"卷([〇零一二三四五六七八九十百]+)", name)
    if not match:
        return None
    total = current = 0
    for char in match[1]:
        if char in "十百":
            total += (current or 1) * (10 if char == "十" else 100)
            current = 0
        else:
            current = DIGITS[char]
    return total + current


def read_toc(book: str) -> dict[str, str]:
    """Return {file name: label} in reading order, failing on a broken table of contents."""
    files = {p.name for p in (BASE / book).glob("*.md")} - {TOC}
    order: dict[str, str] = {}
    for label, name in re.findall(r"\[([^\]]*)\]\((.*?\.md)\)", (BASE / book / TOC).read_text(encoding="utf-8")):
        if name == "../总目录.md":
            continue
        if name not in files:
            raise ValueError(f"{book}: broken link {name}")
        if name in order:
            raise ValueError(f"{book}: duplicate link {name}")
        order[name] = label.strip()
    for name in sorted(files - order.keys()):
        if volume(name):
            raise ValueError(f"{book}: {name} is missing from {TOC}")
        print(f"warning: {book}/{name} is not in {TOC}, placed last")
        order[name] = name.removesuffix(".md")
    volumes = [v for v in map(volume, order) if v]
    if any(not 0 <= b - a <= 1 for a, b in pairwise(volumes)):
        raise ValueError(f"{book}: volumes are out of order or missing in {TOC}")
    return order


def build_rows() -> list[dict[str, str | int | None]]:
    """Build one row per chapter, in reading order."""
    books = re.findall(r"\]\(二十六史/(.+?)/目录\.md\)", (ROOT / "README.md").read_text(encoding="utf-8"))
    if sorted(books) != sorted(p.name for p in BASE.iterdir() if p.is_dir()):
        raise ValueError("README.md does not list exactly the books on disk")
    rows: list[dict[str, str | int | None]] = []
    for book_index, book in enumerate(books, 1):
        for chapter_index, (name, label) in enumerate(read_toc(book).items(), 1):
            head, sep, tail = label.partition("·")
            is_volume = bool(sep) and re.match(r"卷|志第", head) is not None
            path = BASE / book / name
            rows.append(
                {
                    "book": book,
                    "book_index": book_index,
                    "chapter_index": chapter_index,
                    "chapter": head if is_volume else None,
                    "title": tail.strip() if is_volume else label,
                    "text": path.read_text(encoding="utf-8"),
                    "path": path.relative_to(ROOT).as_posix(),
                }
            )
    return rows


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "train-00000-of-00001.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = build_rows()
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), out, compression="zstd", row_group_size=500)
    print(f"wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()
