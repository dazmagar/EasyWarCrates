"""Run checksum-pinned Luacheck through Lua 5.1 over the addon files in the .toc, without a system Lua install."""

import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "tmp"
ARCHIVE = CACHE / "luacheck-1.2.0.zip"
SHA256 = "955a172a64dfaceb52d824ca71aab7cbdf4a89012a24164870600800a350e96b"
CACHE.mkdir(exist_ok=True)
if not ARCHIVE.exists():
    ARCHIVE.write_bytes(
        urllib.request.urlopen(
            "https://github.com/lunarmodules/luacheck/archive/refs/tags/v1.2.0.zip", timeout=60
        ).read()
    )
data = ARCHIVE.read_bytes()
assert hashlib.sha256(data).hexdigest() == SHA256, "Luacheck archive checksum mismatch"
with zipfile.ZipFile(io.BytesIO(data)) as archive:
    for name in archive.namelist():
        if "/src/" in name and name.endswith(".lua"):
            target = (CACHE / "luacheck" / name.split("/src/", 1)[1]).resolve()
            assert target.is_relative_to((CACHE / "luacheck").resolve())
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))
lua = LuaRuntime(unpack_returned_tuples=True)
lua.globals().lint_path = (CACHE / "luacheck").as_posix()
lua.execute("package.path=lint_path..'/?.lua;'..lint_path..'/?/init.lua;'..package.path")
check = lua.eval("require('luacheck').check_strings")
options = lua.execute(
    (ROOT / ".luacheckrc").read_text()
    + "\nreturn {std=std,globals=globals,read_globals=read_globals,ignore=ignore,max_line_length=max_line_length}"
)
control = check(lua.table_from(["return undefined_negative_control"]), options)
assert control[1][1], "Luacheck failed its negative control"
toc = (ROOT / "EasyWarCrates.toc").read_text().splitlines()
paths = [ROOT / n.strip() for n in toc if n.strip() and not n.startswith(("#", "Libs/"))]
assert paths, "no addon files in EasyWarCrates.toc"
report = check(lua.table_from([p.read_text(encoding="utf-8") for p in paths]), options)
failed = False
for i, path in enumerate(paths, 1):
    for _, issue in report[i].items():
        if lua.eval("type")(issue) != "table":
            continue
        failed = True
        name = path.relative_to(ROOT).as_posix()
        print(f"{name}:{issue['line']}:{issue['column']} code={issue['code']} name={issue['name']}")
if failed:
    raise SystemExit(1)
print(f"PASS: Luacheck 1.2.0, {len(paths)} addon files; undefined-global negative control")
