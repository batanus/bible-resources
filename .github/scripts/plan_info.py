#!/usr/bin/env python3
"""Writes a short summary of every visible reading plan into registry.json, so apps can show it before the plan is downloaded.

"pln": {"day": days in the plan, "itm": passages a day on average, "tst": "all" (whole Bible) | "ot" | "nt" | "mix" (parts of both)}
"""
import json
import sqlite3
import tempfile
import zipfile
from pathlib import Path

FIRST_NEW_TESTAMENT_BOOK = 470
CHAPTERS = {
    10: 50, 20: 40, 30: 27, 40: 36, 50: 34, 60: 24, 70: 21, 80: 4, 90: 31, 100: 24, 110: 22, 120: 25, 130: 29, 140: 36,
    150: 10, 160: 13, 190: 10, 220: 42, 230: 150, 240: 31, 250: 12, 260: 8, 290: 66, 300: 52, 310: 5, 330: 48, 340: 12,
    350: 14, 360: 3, 370: 9, 380: 1, 390: 4, 400: 7, 410: 3, 420: 3, 430: 3, 440: 2, 450: 14, 460: 4,
    470: 28, 480: 16, 490: 24, 500: 21, 510: 28, 520: 16, 530: 16, 540: 13, 550: 6, 560: 6, 570: 4, 580: 4, 590: 5,
    600: 3, 610: 6, 620: 4, 630: 3, 640: 1, 650: 13, 660: 5, 670: 5, 680: 3, 690: 5, 700: 1, 710: 1, 720: 1, 730: 22,
}
WHOLE_BIBLE_SHARE = 0.95


def read_plan(archive: Path) -> list[tuple]:
    with zipfile.ZipFile(archive) as module_zip, tempfile.TemporaryDirectory() as temp_dir:
        database = max(module_zip.infolist(), key=lambda entry: entry.file_size)
        path = module_zip.extract(database, temp_dir)
        with sqlite3.connect(path) as conn:
            return conn.execute("SELECT day, book_number, start_chapter, end_chapter FROM reading_plan").fetchall()


def plan_info(readings: list[tuple]) -> dict:
    chapters = set()
    for _, book, start, end in readings:
        if book not in CHAPTERS:
            continue
        first = int(start or 1)
        last = int(end or first) if start else CHAPTERS[book]
        chapters.update((book, chapter) for chapter in range(first, min(last, CHAPTERS[book]) + 1))

    has_old = any(book < FIRST_NEW_TESTAMENT_BOOK for book, _ in chapters)
    has_new = any(book >= FIRST_NEW_TESTAMENT_BOOK for book, _ in chapters)
    if len(chapters) >= WHOLE_BIBLE_SHARE * sum(CHAPTERS.values()):
        testaments = "all"
    elif has_old and has_new:
        testaments = "mix"
    else:
        testaments = "ot" if has_old else "nt"
    days = len({day for day, *_ in readings})
    return {"day": days, "itm": max(1, round(len(readings) / days)), "tst": testaments}


def main() -> None:
    registry_path = Path("registry.json")
    registry = json.loads(registry_path.read_text(encoding="utf-8-sig"))
    count = 0
    for download in registry["downloads"]:
        archive = Path("modules") / f"{download['fil']}.zip"
        if not download["fil"].endswith(".plan") or download.get("hid") or not archive.exists():
            continue
        readings = read_plan(archive)
        if readings:
            download["pln"] = plan_info(readings)
            count += 1
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✅ Described {count} reading plans")


if __name__ == "__main__":
    main()
