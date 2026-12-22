"""Build an installable Decky ZIP from the compiled plugin directory."""

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = "github-plugin-updater"
FILES = (
    "plugin.json", "package.json", "main.py", "dist/index.js",
    "README.md", "README_EN.md", "CHANGELOG.md",
)


def main():
    manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    if manifest.get("name") != "Github Plugin Updater" or package.get("name") != FOLDER:
        raise ValueError("Plugin identity does not match the self-update checks")
    version = package.get("version")
    if not isinstance(version, str) or not version or "/" in version or ".." in version:
        raise ValueError("Invalid package version")
    for relative in FILES:
        if not (ROOT / relative).is_file() or not (ROOT / relative).stat().st_size:
            raise FileNotFoundError(f"Missing or empty plugin file: {relative}")
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / f"github-plugin-updater-v{version}.zip"
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for relative in FILES:
            archive.write(ROOT / relative, f"{FOLDER}/{relative}")
        source_map = ROOT / "dist" / "index.js.map"
        if source_map.is_file():
            archive.write(source_map, f"{FOLDER}/dist/index.js.map")
    with zipfile.ZipFile(output) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Corrupt archive entry: {bad}")
    print(output)


if __name__ == "__main__":
    main()
