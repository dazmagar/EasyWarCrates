"""Build the zip that gets published, and prove what is in it.

    .venv/Scripts/python.exe scripts/package.py

Same rule as deploy.py: the .toc and exactly the files it lists, nothing else.
The zip is then reopened and read back, because a packaging script that reports
what it meant to write is not evidence -- the addon that reaches a stranger is
the archive, so the archive is what gets inspected.

The repo carries things that must not ship: screenshots for the listing, the
test suite, these scripts, and the working notes in tmp/. Any of them appearing
in the archive fails this, whether or not they were listed in the .toc.
"""

import pathlib
import re
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOC = ROOT / "EasyWarCrates.toc"
ADDON = TOC.stem
DIST = ROOT / "dist"

# Nothing matching these belongs in a published addon, however it got there.
FORBIDDEN = re.compile(
    r"(^|/)(assets|tests|scripts|tmp|dist|\.git|\.github|\.venv|__pycache__)/"
    r"|\.(py|jpg|jpeg|png|gif|md|pyc|zip|bak|log)$"
    r"|(^|/)(deploy\.local|\.env|\.gitignore|\.gitattributes|\.pkgmeta|requirements\.txt)$",
    re.I,
)


# Files the game never loads and that have to ship regardless. Ace3's licence
# requires its copyright notice to travel with any redistribution of
# CallbackHandler-1.0, and leaving that to whichever tool happened to build the
# archive is not a licence condition being met, it is one being assumed.
ALSO_SHIP = ["Libs/CallbackHandler-1.0/Ace3-LICENSE.txt"]


def toc_files() -> list[str]:
    out = []
    for raw in TOC.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            out.append(line.replace("\\", "/"))
    return out


def toc_field(name: str, fallback: str) -> str:
    m = re.search(rf"^##\s*{name}:\s*(.+)$", TOC.read_text(encoding="utf-8"), re.M)
    return m.group(1).strip() if m else fallback


def main() -> int:
    listed = toc_files() + ALSO_SHIP
    missing = [f for f in listed if not (ROOT / f).is_file()]
    for f in missing:
        print(f"meant to ship but not on disk: {f}")
    if missing:
        return 1

    # The same syntax gate deploy.py has. A broken build is worse published
    # than deployed: one person reloads, the other leaves a review.
    sys.path.insert(0, str(ROOT / "scripts"))
    import deploy

    broken = deploy.unparseable(listed)
    if broken:
        print("refusing to package: this would not load in the game")
        for rel, err in broken:
            print(f"  {rel}\n    {err}")
        return 1

    DIST.mkdir(exist_ok=True)
    out = DIST / f"{ADDON}-{toc_field('Version', '0.0.0')}.zip"
    # WoW expects the addon folder at the root of the archive.
    want = sorted([f"{ADDON}/{TOC.name}"] + [f"{ADDON}/{f}" for f in listed])

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(TOC, f"{ADDON}/{TOC.name}")
        for rel in listed:
            z.write(ROOT / rel, f"{ADDON}/{rel}")

    # Read the archive back rather than trusting the loop that wrote it.
    with zipfile.ZipFile(out) as z:
        got = sorted(z.namelist())
        bad = z.testzip()

    problems = []
    if bad:
        problems.append(f"corrupt entry in the archive: {bad}")
    for name in got:
        if FORBIDDEN.search(name):
            problems.append(f"must not be published: {name}")
    for name in set(got) - set(want):
        problems.append(f"in the archive and neither in the .toc nor ALSO_SHIP: {name}")
    for name in set(want) - set(got):
        problems.append(f"meant to ship and not in the archive: {name}")

    if problems:
        for p in problems:
            print("  PROBLEM  " + p)
        out.unlink(missing_ok=True)
        return 1

    print(f"{out.relative_to(ROOT)}  ({out.stat().st_size / 1024:.0f} KB, {len(got)} files)")
    print(f"  version {toc_field('Version', '?')}, interface {toc_field('Interface', '?')}")
    print("  read back from the archive: nothing but the .toc and the files it lists")
    return 0


if __name__ == "__main__":
    sys.exit(main())
