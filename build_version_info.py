"""Generate PyInstaller Windows VERSIONINFO from release-config.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
config = json.loads((ROOT / "release-config.json").read_text(encoding="utf-8"))
version = str(config["version"])
parts = version.split(".")
if len(parts) not in (3, 4) or any(not p.isdecimal() or int(p) > 65535 for p in parts):
    raise ValueError("Unsupported Windows file version")
numbers = tuple(map(int, parts)) + (0,) * (4 - len(parts))
output = ROOT / "build" / "version_info.txt"
output.parent.mkdir(parents=True, exist_ok=True)
fields = {
    "CompanyName": "mburakharput",
    "FileDescription": "RunDows - Windows kurulum ve yonetim merkezi",
    "FileVersion": version,
    "InternalName": "RunDows",
    "OriginalFilename": "RunDows.exe",
    "ProductName": "RunDows",
    "ProductVersion": version,
}
strings = ",\n".join(f"                    StringStruct({key!r}, {value!r})" for key, value in fields.items())
text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers!r}, prodvers={numbers!r},
                    mask=0x3f, flags=0, OS=0x40004, fileType=0x1,
                    subtype=0, date=(0, 0)),
  kids=[
    StringFileInfo([
      StringTable('040904b0', [
{strings}
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
output.write_text(text, encoding="utf-8")
print(output)
