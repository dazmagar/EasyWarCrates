"""Copy the addon into WoW's AddOns folder.

    .venv/Scripts/python.exe scripts/deploy.py

Copies the .toc and exactly the files it lists -- nothing else. So the
deployed folder is always precisely what the game loads, with no venv, tests
or research data riding along, and a file that is not in the .toc can never
appear to work because a stale copy of it is sitting there.
"""

import os
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def addons_dir() -> pathlib.Path | None:
    """Where this machine keeps its AddOns folder.

    Read from the environment or from scripts/deploy.local, never hardcoded: the
    path is one person's install and has no business in a file anybody else
    might read or publish.
    """
    from_env = os.environ.get("EWC_ADDONS")
    if from_env:
        return pathlib.Path(from_env)
    local = pathlib.Path(__file__).resolve().parent / "deploy.local"
    if local.is_file():
        line = local.read_text(encoding="utf-8").strip()
        if line:
            return pathlib.Path(line)
    return None


TOC = ROOT / "EasyWarCrates.toc"


def toc_files():
    for raw in TOC.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        yield line.replace("\\", "/")


def unparseable(listed: list[str]) -> list[tuple[str, str]]:
    """Which of these files Lua cannot read.

    The test suite checks this, and the test suite is not what runs before a
    deploy. A file with an unfinished string was copied into the live AddOns
    folder once, and the only thing that noticed was the game, which noticed by
    not loading the addon at all.
    """
    from lupa import LuaRuntime

    lua = LuaRuntime(unpack_returned_tuples=True)
    loadfile = lua.eval("function(p) local f, err = loadfile(p) return f ~= nil, err end")
    out = []
    for rel in listed:
        if not rel.endswith(".lua"):
            continue
        okay, err = loadfile(str(ROOT / rel))
        if not okay:
            out.append((rel, err))
    return out


def main() -> int:
    DEST = addons_dir()
    if DEST is None:
        print("No AddOns folder configured. Set EWC_ADDONS, or put the path in")
        print("scripts/deploy.local; scripts/deploy.local.example shows the shape.")
        return 1
    if not DEST.parent.is_dir():
        print(f"AddOns folder not found: {DEST.parent}")
        return 1

    listed = list(toc_files())
    missing = [f for f in listed if not (ROOT / f).is_file()]
    if missing:
        for f in missing:
            print(f"listed in the .toc but not on disk: {f}")
        return 1

    broken = unparseable(listed)
    if broken:
        print("refusing to deploy: this would not load in the game")
        for rel, err in broken:
            print("  " + rel)
            print("    " + str(err))
        return 1

    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)

    shutil.copy2(TOC, DEST / TOC.name)
    for rel in listed:
        target = DEST / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, target)

    # Read back what actually landed rather than trusting the copy loop.
    on_disk = sorted(p.relative_to(DEST).as_posix() for p in DEST.rglob("*") if p.is_file())
    expected = sorted([TOC.name] + listed)
    if on_disk != expected:
        print("deployed tree does not match the .toc")
        for f in set(on_disk) ^ set(expected):
            print("  differs:", f)
        return 1

    size = sum(p.stat().st_size for p in DEST.rglob("*") if p.is_file())
    print(f"deployed {len(on_disk)} files ({size / 1024:.0f} KB) -> {DEST}")
    for f in on_disk:
        print("   ", f)
    # A running client keeps the Lua it loaded at login. Nothing in game can
    # notice these files changed, so the only way the player finds out is being
    # told -- which is easy to forget at the end of a long message.
    print()
    print("=" * 52)
    print("  TELL THE PLAYER TO /reload -- the running client is")
    print("  still on the previous build until they do.")
    print("=" * 52)
    return 0


if __name__ == "__main__":
    sys.exit(main())
