#!/usr/bin/env python3
"""Stops the publish if the catalog is broken or lists a module that only we host and that has no file here."""
import json
import sys
import zipfile
from pathlib import Path

OWN = ("batanus/bible-resources", "modules.study-bible.co")

registry = json.loads(Path("registry.json").read_text(encoding="utf-8-sig"))
with zipfile.ZipFile("registry.zip") as archive:
    zipped = json.loads(archive.read("registry.json").decode("utf-8-sig"))
if zipped != registry:
    sys.exit("registry.zip does not match registry.json")
if len(registry["downloads"]) < 3000:
    sys.exit(f"Only {len(registry['downloads'])} modules in registry.json")

own_aliases = {"{%s}" % host["alias"] for host in registry["hosts"] if any(own in host["path"] for own in OWN)}

errors = []
for module in registry["downloads"]:
    urls = [url.partition("}") for url in module.get("url", [])]
    if all(alias + "}" in own_aliases for alias, _, _ in urls) and not any(
        Path("modules", name + ".zip").is_file() for _, _, name in urls
    ):
        errors.append(module["fil"])

if errors:
    sys.exit("No file for: " + ", ".join(errors))
print(f"{len(registry['downloads'])} modules, the catalog is fine")
