from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json

root = Path(__file__).resolve().parents[1]
package = json.loads((root / "package.json").read_text())
name = package["name"]
target = root / "build" / f"{name}-v{package['version']}.zip"
target.parent.mkdir(exist_ok=True)
with ZipFile(target, "w") as archive:
    for path in ("main.py", "plugin.json", "package.json", "dist/index.js",
                 "README.md", "README_EN.md", "CHANGELOG.md"):
        archive.writestr(ZipInfo(f"{name}/{path}"), (root / path).read_bytes(), ZIP_DEFLATED)
print(target)
