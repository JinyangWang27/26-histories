# /// script
# requires-python = ">=3.12"
# ///
"""Check 干支 in the text against the cycle of sixty, allowing what 校勘.csv already lists.

Two checks:

1. Day records: a 干支 standing alone between punctuation (e.g. "五月巳卯，") must be one of the sixty.
   Look-alikes 已, 巳 and 己 are scanned in both places so that 巳卯 or 丁己 are caught; 戊己 (the two
   earth stems named together) is skipped.
2. Year headings in 本纪: a line opening with "N年干支" (optionally after an era name) must follow the
   previous such heading in the same chapter by N years.

A hit fails the check unless a row of 校勘.csv for the same chapter has 原文 covering it on that line.
The check uses only the text and the cycle of sixty, no calendar table.

Run from anywhere: uv run scripts/check_ganzhi.py
"""

import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT: Path = Path(__file__).resolve().parent.parent
BASE: Path = ROOT / "二十六史"
TABLE: Path = ROOT / "校勘.csv"
TOC: str = "目录.md"

STEMS: str = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: str = "子丑寅卯辰巳午未申酉戌亥"
CYCLE: list[str] = [STEMS[i % 10] + BRANCHES[i % 12] for i in range(60)]
BEFORE: str = "月朔，。；、年日春夏秋冬晦"
AFTER: str = "，。；、朔晦日夜"
DAY: re.Pattern[str] = re.compile(rf"(?:(?<=[{BEFORE}])|^)([{STEMS}已巳][{BRANCHES}己已])(?=[{AFTER}])", re.MULTILINE)
YEAR: re.Pattern[str] = re.compile(rf"^(\S{{0,6}}?)([元一二三四五六七八九十有]+)年([{STEMS}已巳][{BRANCHES}己已])")
NUMERALS: dict[str, int] = {c: i for i, c in enumerate("〇一二三四五六七八九")}


@dataclass(frozen=True)
class Hit:
    book: str
    chapter: str
    line: int
    start: int
    end: int
    text: str
    reason: str


def year_number(numeral: str) -> int:
    """Parse 元, 十一, 二十三, 十有一 and the like."""
    if numeral == "元":
        return 1
    total = current = 0
    for char in numeral.replace("有", ""):
        if char == "十":
            total += (current or 1) * 10
            current = 0
        else:
            current = NUMERALS[char]
    return total + current


def is_benji(chapter: str) -> bool:
    return "纪" in chapter and "志" not in chapter and "传" not in chapter


def check_days(book: str, chapter: str, lines: list[str]) -> list[Hit]:
    hits = []
    for number, line in enumerate(lines, 1):
        for match in DAY.finditer(line):
            if match.group(1) == "戊己":  # the two earth stems named together, as in 戊己校尉
                continue
            if match.group(1) not in CYCLE:
                hits.append(Hit(book, chapter, number, match.start(1), match.end(1), line, "非法干支"))
    return hits


def check_years(book: str, chapter: str, lines: list[str]) -> list[Hit]:
    """Compare each 本纪 year heading with the last good one; a bad heading is not used as a reference."""
    hits = []
    previous: tuple[int, int] | None = None
    era = ""
    for number, line in enumerate(lines, 1):
        offset = len(line) - len(line.lstrip())
        match = YEAR.match(line.lstrip())
        if not match:
            continue
        prefix, numeral, ganzhi = match.groups()
        start, end = offset + match.start(3), offset + match.end(3)
        if ganzhi not in CYCLE:
            hits.append(Hit(book, chapter, number, start, end, line, "非法年干支"))
            continue
        year, index = year_number(numeral), CYCLE.index(ganzhi)
        new_era = bool(prefix) and prefix != era
        if prefix:
            era = prefix
        if previous is None or new_era or year < previous[0]:
            previous = (year, index)
            continue
        expected = CYCLE[(previous[1] + year - previous[0]) % 60]
        if expected != ganzhi:
            hits.append(Hit(book, chapter, number, start, end, line, f"年干支不接上文，按上文当作{expected}"))
            continue
        previous = (year, index)
    return hits


def load_table() -> dict[tuple[str, str], list[dict[str, str]]]:
    rows: dict[tuple[str, str], list[dict[str, str]]] = {}
    with TABLE.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            rows.setdefault((row["书"], row["卷"]), []).append(row)
    return rows


def covered(hit: Hit, rows: list[dict[str, str]]) -> bool:
    for row in rows:
        original = row["原文"]
        position = hit.text.find(original)
        while position != -1:
            if position <= hit.start and hit.end <= position + len(original):
                return True
            position = hit.text.find(original, position + 1)
    return False


def main() -> int:
    table = load_table()
    texts: dict[tuple[str, str], str] = {}
    unlisted: list[Hit] = []
    listed = 0
    for path in sorted(BASE.glob("*/*.md")):
        if path.name == TOC:
            continue
        book, chapter = path.parent.name, path.stem
        text = path.read_text(encoding="utf-8")
        texts[(book, chapter)] = text
        lines = text.splitlines()
        hits = check_days(book, chapter, lines)
        if is_benji(chapter):
            hits += check_years(book, chapter, lines)
        for hit in hits:
            if covered(hit, table.get((book, chapter), [])):
                listed += 1
            else:
                unlisted.append(hit)

    for (book, chapter), rows in table.items():
        text = texts.get((book, chapter))
        for row in rows:
            if text is None or row["原文"] not in text:
                print(f"::warning::校勘.csv 有一行在正文中找不到：{book} {chapter} 原文「{row['原文']}」")

    for hit in unlisted:
        context = hit.text[max(0, hit.start - 12) : hit.end + 12].strip()
        path = f"二十六史/{hit.book}/{hit.chapter}.md"
        print(f"::error file={path},line={hit.line}::{hit.reason}「{hit.text[hit.start : hit.end]}」：{context}")
    print(f"命中 {listed + len(unlisted)} 处，校勘.csv 已收 {listed} 处，未收 {len(unlisted)} 处。")
    return 1 if unlisted else 0


if __name__ == "__main__":
    sys.exit(main())
