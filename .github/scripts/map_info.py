#!/usr/bin/env python3
"""Marks every atlas in registry.json with the number of its maps, so apps can offer maps apart from dictionaries.

"map": 14. A dictionary is an atlas when its own "type" says so.
"ttl" is our own name of the atlas. "des" stays as it came: the daily update compares it with the external registry.
"""
import json
import re
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path

# "#01. Exodus" or "А.12.1. Assyria" is a page of an atlas, "#00." is its table of contents.
PAGE = re.compile(r"(?:#|[^\W\d]\.(?=\d))(?!0+\b)")
PICTURE = re.compile(r"<img|\.(?:jpe?g|png|gif)\)", re.IGNORECASE)
# Three Russian atlases are all called "Библейские карты".
TITLES = {
    "Карты.dictionary": "Карты Синодального перевода",
    "КартыИБ.dictionary": "Карты издательства «Библеист»",
}


def count_maps(archive: Path) -> int:
    with zipfile.ZipFile(archive) as module_zip, tempfile.TemporaryDirectory() as temp_dir:
        database = max(module_zip.infolist(), key=lambda entry: entry.file_size)
        path = module_zip.extract(database, temp_dir)
        with closing(sqlite3.connect(path)) as conn:
            module_type = conn.execute("SELECT value FROM info WHERE name = 'type'").fetchone()
            if "atlas" not in str(module_type).lower():
                return 0
            articles = conn.execute("SELECT topic, definition FROM dictionary")
            return sum(bool(PAGE.match(topic) and PICTURE.search(definition)) for topic, definition in articles)


def main() -> None:
    registry_path = Path("registry.json")
    registry = json.loads(registry_path.read_text(encoding="utf-8-sig"))
    count = 0
    for download in registry["downloads"]:
        archive = Path("modules") / f"{download['fil']}.zip"
        if not download["fil"].endswith(".dictionary") or not zipfile.is_zipfile(archive):
            continue
        maps = count_maps(archive)
        if maps:
            download["map"] = maps
            if download["fil"] in TITLES:
                download["ttl"] = TITLES[download["fil"]]
            count += 1
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✅ Marked {count} atlases")


if __name__ == "__main__":
    main()
