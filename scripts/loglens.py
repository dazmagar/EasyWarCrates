"""Read what the game left on disk, instead of asking for it to be pasted.

    .venv/Scripts/python.exe scripts/loglens.py          everything, recent first
    .venv/Scripts/python.exe scripts/loglens.py errors   Lua errors from this addon
    .venv/Scripts/python.exe scripts/loglens.py chat     our own chat output
    .venv/Scripts/python.exe scripts/loglens.py data     what the addon has learned

Three sources, and they answer different questions.

SavedVariables hold the addon's own measurements, but the game only writes
them on /reload or logout, so they are a snapshot of the last time the client
stopped -- never of what is happening now.

BugGrabber (its own SavedVariables) holds every Lua error, with the stack and
the locals. This is the only way to see a crash in the frame code the test
suite cannot reach, and it survives without anybody noticing the error.

Logs/WoWChatLog.txt is the live one, written as the game runs, and it holds
everything this addon prints. It exists only while /chatlog is on, which is
off by default and does not survive a patch.

The tables are read by running them through Lua rather than by pattern
matching, because they ARE Lua and a regex over a nested table is a guess.
"""

import pathlib
import re
import sys
import time

from lupa import LuaRuntime

# WoW colour escapes. Useful in the chat frame, noise in a terminal.
COLOUR = re.compile(r"\|c[0-9a-fA-F]{8}|\|r|\|T.-\|t")


def plain(text: str) -> str:
    return COLOUR.sub("", text or "")


ROOT = pathlib.Path(__file__).resolve().parent.parent
ADDON = "EasyWarCrates"


def retail_dir() -> pathlib.Path | None:
    """The _retail_ folder, worked back from wherever deploy puts the addon."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import deploy

    dest = deploy.addons_dir()
    if dest is None:
        return None
    # .../_retail_/Interface/AddOns/EasyWarCrates
    for parent in dest.parents:
        if parent.name == "_retail_":
            return parent
    return None


def load_lua(path: pathlib.Path, global_name: str):
    if not path.is_file():
        return None
    lua = LuaRuntime(unpack_returned_tuples=True)
    try:
        lua.execute(path.read_text(encoding="utf-8", errors="replace"))
    except Exception as exc:  # a half-written file during a logout
        print(f"could not read {path.name}: {exc}")
        return None
    return lua.globals()[global_name]


def ago(ts: float) -> str:
    seconds = int(time.time() - ts)
    if seconds < 0:
        return "in the future"
    for size, unit in ((86400, "d"), (3600, "h"), (60, "m")):
        if seconds >= size:
            return f"{seconds // size}{unit} ago"
    return f"{seconds}s ago"


def saved_dir(retail: pathlib.Path) -> pathlib.Path | None:
    accounts = retail / "WTF" / "Account"
    if not accounts.is_dir():
        return None
    for account in accounts.iterdir():
        candidate = account / "SavedVariables"
        if (candidate / f"{ADDON}.lua").is_file():
            return candidate
    return None


def show_errors(retail: pathlib.Path, limit: int = 10) -> int:
    saved = saved_dir(retail)
    if not saved:
        print("no SavedVariables folder found")
        return 1
    db = load_lua(saved / "!BugGrabber.lua", "BugGrabberDB")
    if db is None:
        print("BugGrabber is not installed, or has saved nothing yet.")
        print("It is the only way a Lua error in the frame code gets recorded.")
        return 0

    ours = []
    for err in (db["errors"] or {}).values():
        text = (err["message"] or "") + (err["stack"] or "")
        if ADDON in text:
            ours.append(err)
    ours.sort(key=lambda e: e["time"] or 0, reverse=True)

    if not ours:
        print("no Lua errors from this addon on record.")
        return 0

    print(f"{len(ours)} recorded error(s) from {ADDON}, newest first:\n")
    for err in ours[:limit]:
        print(f"  {ago(err['time'])}  (seen {err['counter'] or 1}x)")
        print(f"    {err['message']}")
        for line in (err["stack"] or "").split("\n"):
            if ADDON in line:
                print(f"    | {line.strip()}")
        print()
    return 0


def show_chat(retail: pathlib.Path, limit: int = 60) -> int:
    """What the addon said, and what the crate addons said in chat.

    Two sources, and only one of them carries the addon's own output.
    /chatlog records the CHAT_MSG_* stream; an addon's print goes straight to
    the frame through AddMessage and never becomes a chat message, so it is
    not in that file and never will be. The addon keeps its own copy in
    SavedVariables instead, which costs a /reload to read but misses nothing.

    The file is still worth reading: RCT announces crates as real raid chat,
    so its calls do land there and can be checked against ours.
    """
    saved = saved_dir(retail)
    db = load_lua(saved / f"{ADDON}.lua", f"{ADDON}DB") if saved else None
    log = (db["log"] if db is not None else None) or {}
    rows = sorted(log.values(), key=lambda r: r["at"] or 0)
    if rows:
        stamp = (saved / f"{ADDON}.lua").stat().st_mtime
        print(f"the addon's own log, {len(rows)} lines, written {ago(stamp)}:")
        print()
        for row in rows[-limit:]:
            when = time.strftime("%H:%M", time.localtime(row["at"]))
            # A line that repeated carries the count and when it stopped, so
            # the two are printed rather than the entry reading as one event.
            n = int(row["n"] or 1)
            span = f"  x{n} to " + time.strftime("%H:%M", time.localtime(row["last"] or row["at"])) if n > 1 else ""
            print(f"  {when}  {plain(row['text'])}{span}")
    else:
        print("the addon has kept no log yet -- it needs a /reload to write one.")

    path = retail / "Logs" / "WoWChatLog.txt"
    if not path.is_file():
        print()
        print("No WoWChatLog.txt. /chatlog turns it on. It will not carry this")
        print("addon's output, but it does carry RCT's raid announcements.")
        return 0
    text = path.read_text(encoding="utf-8", errors="replace")
    hits = [ln.rstrip() for ln in text.splitlines() if "War Crate Alert" in ln or "[EWC]" in ln]
    print()
    print(f"WoWChatLog.txt: {len(text.splitlines())} lines, {len(hits)} about crates")
    for line in hits[-15:]:
        print("  " + line)
    return 0


def show_data(retail: pathlib.Path) -> int:
    saved = saved_dir(retail)
    if not saved:
        print("no SavedVariables folder found")
        return 1
    db = load_lua(saved / f"{ADDON}.lua", f"{ADDON}DB")
    if db is None:
        print("the addon has not written its SavedVariables yet (needs a /reload)")
        return 0

    zones = {2395: "ES", 2405: "VS", 2413: "HA", 2437: "ZA", 2444: "SR", 2512: "CI"}
    stamp = (saved / f"{ADDON}.lua").stat().st_mtime
    print(f"written {ago(stamp)} -- a /reload is what refreshes this\n")

    print("descent readings, per zone:")
    for zone_id, abbr in sorted(zones.items(), key=lambda kv: kv[1]):
        rows = (db["descent"] or {})[zone_id]
        if not rows:
            continue
        full, partial, far = [], 0, []
        for row in rows.values():
            if row["partial"]:
                partial += 1
            else:
                full.append(int(row["secs"]))
            if row["dist"] is not None:
                far.append((int(row["secs"]), round(row["dist"], 1), bool(row["partial"])))
        note = f", {partial} partial" if partial else ""
        print(f"  {abbr}  full={sorted(full)}{note}")
        # The open question: does a reading taken from further away read short?
        for secs, dist, part in far:
            print(f"      {secs:3d}s at {dist:5.1f}% away{'  (partial)' if part else ''}")

    print("\nobserved cycle gaps, per zone:")
    for zone_id, abbr in sorted(zones.items(), key=lambda kv: kv[1]):
        rows = (db["gaps"] or {})[zone_id]
        if not rows:
            continue
        per = [round(r["per"]) for r in rows.values()]
        print(f"  {abbr}  {sorted(per)}")

    print("\nrelease-leg error, per zone:")
    for zone_id, abbr in sorted(zones.items(), key=lambda kv: kv[1]):
        acc = (db["release"] or {})[zone_id]
        if not acc:
            continue
        n = int(acc["n"] or 0)
        if n:
            mean = acc["sum"] / n
            lo, hi = acc["lo"], acc["hi"]
            # lo and hi were added to the record after n and sum, so on an old
            # profile they cover fewer samples than the mean does. Slayer's
            # Rise reads mean +64 with a range of +26 to +57, which is
            # arithmetically impossible for one set of numbers.
            suspect = lo is not None and hi is not None and not (lo <= mean <= hi)
            span = f"{lo:+.0f} to {hi:+.0f}" if lo is not None else "no range recorded"
            print(
                f"  {abbr}  mean {mean:+.0f}s over {n}  (range {span})"
                + ("   <- range predates the mean, different sample sets" if suspect else "")
            )

    crates = db["crates"] or {}
    held = sum(len(dict(shards)) for shards in crates.values())
    print(f"\ntimers held: {held}")
    return 0


def main() -> int:
    retail = retail_dir()
    if retail is None:
        print("Could not find the game folder. scripts/deploy.local must hold the")
        print("path to the AddOns directory; see scripts/deploy.py.")
        return 1

    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("errors", "all"):
        print("=" * 60)
        print("LUA ERRORS")
        print("=" * 60)
        show_errors(retail)
    if what in ("data", "all"):
        print("=" * 60)
        print("WHAT THE ADDON HAS LEARNED")
        print("=" * 60)
        show_data(retail)
    if what in ("chat", "all"):
        print("=" * 60)
        print("CHAT OUTPUT")
        print("=" * 60)
        show_chat(retail)
    return 0


if __name__ == "__main__":
    sys.exit(main())
