"""Seed bundled extensions without replacing extensions already chosen by the user."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile


def seed(source, target):
    source = Path(source)
    target = Path(target)
    bundled = json.loads((source / "extensions.json").read_text(encoding="utf-8"))
    target.mkdir(parents=True, exist_ok=True)
    manifest = target / "extensions.json"
    installed = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else []
    if not isinstance(installed, list) or not isinstance(bundled, list):
        raise ValueError("Invalid extension manifest")
    ids = {entry["identifier"]["id"].lower() for entry in installed}
    by_id = {entry["identifier"]["id"].lower(): entry for entry in installed}
    # Also preserve manually installed extension directories absent from the manifest.
    for package in target.glob("*/package.json"):
        data = json.loads(package.read_text(encoding="utf-8"))
        ids.add((data["publisher"] + "." + data["name"]).lower())
    added = 0
    for entry in bundled:
        extension_id = entry["identifier"]["id"].lower()
        existing = by_id.get(extension_id)
        replace = False
        if extension_id in ids:
            # DevForge's own bundled extension is updated without touching any other extension.
            if extension_id != "devforge.assistant-devforge" or existing is None:
                continue
            def version_tuple(value):
                parts = value.split(".")
                return tuple(int(part) for part in parts) if all(part.isdigit() for part in parts) else ()
            previous, new = version_tuple(existing.get("version", "")), version_tuple(entry.get("version", ""))
            if not previous or not new or new <= previous:
                continue
            replace = True
        relative = entry["relativeLocation"]
        if not relative or Path(relative).name != relative:
            raise ValueError("Invalid bundled extension path")
        src, dst = source / relative, target / relative
        if not src.is_dir():
            raise ValueError("Bundled extension directory missing: " + relative)
        if dst.exists():
            raise ValueError("Existing extension directory is not registered: " + relative)
        shutil.copytree(src, dst, symlinks=True)
        location = entry["location"]
        location["fsPath"] = str(dst)
        location["path"] = str(dst)
        location["external"] = dst.as_uri()
        if replace:
            installed = [item for item in installed if item["identifier"]["id"].lower() != extension_id]
        installed.append(entry)
        by_id[extension_id] = entry
        ids.add(extension_id)
        added += 1
    if added:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target, delete=False) as handle:
            temp = Path(handle.name)
            try:
                json.dump(installed, handle, ensure_ascii=False, separators=(",", ":"))
                handle.flush()
            except BaseException:
                temp.unlink(missing_ok=True)
                raise
        os.replace(temp, manifest)
    return added


if __name__ == "__main__":
    try:
        count = seed("/opt/devforge/default-extensions", "/home/coder/.local/share/code-server/extensions")
        print(f"DevForge: {count} extension(s) initialisée(s).", flush=True)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"DevForge: impossible de préparer les extensions : {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
