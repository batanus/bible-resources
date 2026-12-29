import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / ".github/scripts/map_info.py"
PICTURE = "<!-- INCLUDE(1.jpg) -->"


def add_dictionary(root: Path, file_name: str, module_type: str, articles: list[tuple]) -> None:
    sqlite_path = root / ".SQLite3"
    sqlite_path.unlink(missing_ok=True)
    with sqlite3.connect(str(sqlite_path)) as conn:
        conn.execute("CREATE TABLE info (name TEXT, value TEXT)")
        conn.execute("INSERT INTO info VALUES ('type', ?)", (module_type,))
        conn.execute("CREATE TABLE dictionary (topic TEXT, definition TEXT)")
        conn.executemany("INSERT INTO dictionary VALUES (?, ?)", articles)
    with zipfile.ZipFile(root / "modules" / f"{file_name}.zip", "w") as archive:
        archive.write(sqlite_path, ".SQLite3")


class MapInfoTest(unittest.TestCase):
    def test_atlases_get_the_number_of_their_maps(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "modules").mkdir()
            contents = [("#00. Maps", PICTURE), ("#01. Exodus", PICTURE), ("#02. Rome", PICTURE), ("#03. Index", "A, B"), ("Rome", PICTURE)]
            add_dictionary(root, "Maps.dictionary", "Bible Atlas", contents)
            add_dictionary(root, "Letters.dictionary", "atlas", [("А.00. Оглавление", "А.01"), ("А.01. Исход", PICTURE), ("А.01.1. Синай", PICTURE)])
            add_dictionary(root, "Thai.dictionary", "atlas", [("#00. แผนที่", PICTURE), ("#๑. ดินแดน", PICTURE), ("#第1図", PICTURE)])
            add_dictionary(root, "КартыИБ.dictionary", "atlas", contents)
            add_dictionary(root, "Words.dictionary", "explanatory", contents)
            (root / "modules" / "Broken.dictionary.zip").write_bytes(b"PK")
            files = ["Maps", "Letters", "КартыИБ", "Thai", "Words", "Broken", "Gone"]
            registry = {
                "version": 1,
                "hosts": [],
                "downloads": [{"abr": name, "des": "Same", "fil": f"{name}.dictionary"} for name in files] + [{"abr": "KJV", "fil": "KJV"}],
            }
            (root / "registry.json").write_text(json.dumps(registry), encoding="utf-8")

            subprocess.run([sys.executable, str(SCRIPT)], cwd=root, check=True, capture_output=True)

            downloads = json.loads((root / "registry.json").read_text(encoding="utf-8"))["downloads"]
            self.assertEqual([download.get("map") for download in downloads], [2, 2, 2, 2, None, None, None, None])
            self.assertEqual([download.get("ttl") for download in downloads[:3]], [None, None, "Карты издательства «Библеист»"])
            self.assertEqual({download["des"] for download in downloads[:3]}, {"Same"})


if __name__ == "__main__":
    unittest.main()
