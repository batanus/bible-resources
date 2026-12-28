import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / ".github/scripts/plan_info.py"


def add_plan(root: Path, file_name: str, readings: list[tuple]) -> None:
    sqlite_path = root / ".SQLite3"
    sqlite_path.unlink(missing_ok=True)
    with sqlite3.connect(str(sqlite_path)) as conn:
        conn.execute(
            "CREATE TABLE reading_plan (day INTEGER, evening INTEGER, item INTEGER, book_number INTEGER, "
            "start_chapter INTEGER, start_verse INTEGER, end_chapter INTEGER, end_verse INTEGER)"
        )
        conn.executemany("INSERT INTO reading_plan VALUES (?, 0, ?, ?, ?, ?, ?, ?)", readings)
    with zipfile.ZipFile(root / "modules" / f"{file_name}.zip", "w") as archive:
        archive.write(sqlite_path, ".SQLite3")


class PlanInfoTest(unittest.TestCase):
    def test_visible_plans_get_days_readings_and_testaments(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "modules").mkdir()
            add_plan(root, "NT-p.plan", [(1, 1, 470, 1, None, 2, None), (1, 2, 480, 1, None, None, None), (2, 1, 470, 3, "", "", ""), (2, 2, 480, 2, None, None, None)])
            add_plan(root, "Mix-p.plan", [(1, 1, 10, 1, None, None, None), (2, 1, 500, 3, 16, None, None)])
            add_plan(root, "Hidden-p.plan", [(1, 1, 10, 1, None, None, None)])
            registry = {
                "version": 1,
                "hosts": [],
                "downloads": [
                    {"abr": "NT-p", "fil": "NT-p.plan"},
                    {"abr": "Mix-p", "fil": "Mix-p.plan"},
                    {"abr": "Hidden-p", "fil": "Hidden-p.plan", "hid": True},
                    {"abr": "Gone-p", "fil": "Gone-p.plan"},
                    {"abr": "KJV", "fil": "KJV"},
                ],
            }
            (root / "registry.json").write_text(json.dumps(registry), encoding="utf-8")

            subprocess.run([sys.executable, str(SCRIPT)], cwd=root, check=True, capture_output=True)

            downloads = json.loads((root / "registry.json").read_text(encoding="utf-8"))["downloads"]
            self.assertEqual(
                [download.get("pln") for download in downloads],
                [{"day": 2, "itm": 2, "tst": "nt"}, {"day": 2, "itm": 1, "tst": "mix"}, None, None, None],
            )


if __name__ == "__main__":
    unittest.main()
