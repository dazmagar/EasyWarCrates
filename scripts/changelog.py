"""Keep the changelog's header honest.

    .venv/Scripts/python.exe scripts/changelog.py --check
    .venv/Scripts/python.exe scripts/changelog.py --stamp

With manual-changelog set, the BigWigs packager uses CHANGELOG.md verbatim --
so it no longer writes the addon name, the dated version heading or the two
links. Those live in the file, which means the version, the date and both tag
URLs are hand-maintained and can go out with last release's date on them.

--check says whether the header matches the .toc version and today's date.
--stamp rewrites it from them. Run --check before cutting a tag.
"""

import datetime
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOC = ROOT / "EasyWarCrates.toc"
LOG = ROOT / "CHANGELOG.md"
REPO = "https://github.com/dazmagar/EasyWarCrates"

HEADING = re.compile(r"^## \[v(?P<ver>[\d.]+)\]\((?P<tree>\S+)\) \((?P<date>[\d-]+)\)$", re.M)
LINKS = re.compile(r"^\[Full Changelog\]\((?P<full>\S+)\) \[Previous Releases\]\((?P<prev>\S+)\)$", re.M)


def toc_version() -> str:
    m = re.search(r"^##\s*Version:\s*(.+)$", TOC.read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit("the .toc has no Version line")
    return m.group(1).strip()


def header(version: str, date: str) -> str:
    return (
        f"## [v{version}]({REPO}/tree/v{version}) ({date})\n"
        f"[Full Changelog]({REPO}/commits/v{version}) "
        f"[Previous Releases]({REPO}/releases)"
    )


def read_log() -> tuple[str, bool]:
    """The file with its line endings normalised, and whether they were CRLF.

    Read as bytes and converted by hand rather than through read_text, which
    normalises on the way in and then writes os.linesep on the way out -- so
    stamping one header rewrote every line ending in the file.
    """
    raw = LOG.read_bytes()
    crlf = raw.count(b"\r\n") > 0
    return raw.decode("utf-8").replace("\r\n", "\n"), crlf


def main() -> int:
    want_ver = toc_version()
    today = datetime.date.today().isoformat()
    text, crlf = read_log()

    head = HEADING.search(text)
    links = LINKS.search(text)
    if not head or not links:
        print("  PROBLEM  CHANGELOG.md has no version heading and links in the expected shape")
        print(f"           expected, under the title:\n\n{header(want_ver, today)}\n")
        return 1

    wrong = []
    if head.group("ver") != want_ver:
        wrong.append(f"heading says v{head.group('ver')}, the .toc says {want_ver}")
    if head.group("date") != today:
        wrong.append(f"dated {head.group('date')}, today is {today}")
    for name, got in (("tree", head.group("tree")), ("commits", links.group("full"))):
        if f"v{want_ver}" not in got:
            wrong.append(f"the {name} link does not point at v{want_ver}: {got}")

    if "--stamp" in sys.argv:
        if not wrong:
            print(f"  nothing to stamp: already v{want_ver}, {today}")
            return 0
        start, end = head.start(), links.end()
        out = text[:start] + header(want_ver, today) + text[end:]
        if crlf:
            out = out.replace("\n", "\r\n")
        LOG.write_bytes(out.encode("utf-8"))
        for line in wrong:
            print(f"  stamped: {line}")
        return 0

    if wrong:
        for line in wrong:
            print(f"  PROBLEM  {line}")
        print("           scripts/changelog.py --stamp rewrites the header from the .toc")
        return 1
    print(f"  header matches: v{want_ver}, {today}, both links on the tag")
    return 0


if __name__ == "__main__":
    sys.exit(main())
