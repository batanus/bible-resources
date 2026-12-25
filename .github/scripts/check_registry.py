#!/usr/bin/env python3
"""Stops the publish if the catalog is broken or lists a module that nobody else hosts and that has no file here."""
import json
import sys
import zipfile
from pathlib import Path

OWN_HOST = "https://modules.study-bible.co/"

registry = json.loads(Path("registry.json").read_text(encoding="utf-8-sig"))
with zipfile.ZipFile("registry.zip") as archive:
    zipped = json.loads(archive.read("registry.json").decode("utf-8-sig"))
if zipped != registry:
    sys.exit("registry.zip does not match registry.json")
if len(registry["downloads"]) < 3000:
    sys.exit(f"Only {len(registry['downloads'])} modules in registry.json")

hosts = {"{%s}" % host["alias"]: host["path"] for host in registry["hosts"]}
own = f"{OWN_HOST}modules/%s.zip"
if own not in hosts.values():
    sys.exit(f"No host with the path {own}")

errors = []
for module in registry["downloads"]:
    paths = {}
    for url in module.get("url", []):
        alias, _, name = url.partition("}")
        if alias + "}" in hosts:
            paths[hosts[alias + "}"]] = name
    if own not in paths or Path("modules", paths[own] + ".zip").is_file():
        continue
    if all(path.startswith(OWN_HOST) for path in paths):
        errors.append(module["fil"])
    else:
        print(f"No file for {module['fil']}, only other mirrors have it")

if errors:
    sys.exit("No file for: " + ", ".join(errors))
print(f"{len(registry['downloads'])} modules, the catalog is fine")
