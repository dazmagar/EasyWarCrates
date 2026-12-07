"""The first login on a profile that has never seen this addon.

    .venv/Scripts/python.exe scripts/firstrun.py

Loads the .toc in order under a stubbed client and runs every /ewc command with
no data at all. Two things it catches that nothing else does:

  - a store listed as nil in DEFAULTS and never seeded, which downstream reads
    as a module that quietly stops working rather than as an error
  - a game API called by a name the client does not have. C_Map's permission
    check was spelled CanSetUserWaypoint for the life of the file; the only
    callers were a failure branch and /ewc pin, so it threw only once something
    had already gone wrong, and /ewc pin died after two lines.

What it cannot tell you: whether anything is drawn. Frames are stubs, so this
proves the code runs, not that the window appears. That still needs a client.
"""

import pathlib
import re
import sys
import time

from lupa import LuaRuntime

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Enough client to get every file past its top level. Frames answer any method
# with another frame, which is what makes the UI files loadable at all.
CLIENT = """
NOW = __NOW__
TOC_VERSION = "__TOC_VERSION__"
GetServerTime = function() return NOW end
GetTime = function() return 0 end
SlashCmdList = {}
WAYPOINT = nil
local noop = function() end
local anyMT
-- Frames answer any method with another frame, which is what makes the UI
-- files loadable at all. Two things are real, both because LibDBIcon does
-- arithmetic on the answers instead of only passing them along: a frame
-- remembers its parent, so icon:GetParent().dataObject reaches the object the
-- button was registered with, and the minimap has sizes, because where the
-- button sits is computed from them.
local function any(parent)
    local t = setmetatable({}, anyMT)
    t.__parent = parent
    return t
end
anyMT = {
    __index = function(t, k)
        if k == "GetParent" then return function() return t.__parent end end
        return any(t)
    end,
    -- The first argument of a method call is the receiver, so a frame built by
    -- one is parented to it.
    __call = function(_, receiver)
        return any(type(receiver) == "table" and receiver or nil)
    end,
}
local frameMT = anyMT
CreateFrame = function(_, _, parent) return any(parent) end
local function sized(w, h)
    local t = any()
    t.GetWidth, t.GetHeight = function() return w end, function() return h end
    t.GetCenter = function() return w / 2, h / 2 end
    t.GetEffectiveScale = function() return 1 end
    return t
end
-- LibDBIcon takes Minimap into a local at load and hooks it there, so unlike
-- our own UI files it needs this to exist before anything calls it.
IsInInstance = function() return false end
Minimap = sized(140, 140)
UIParent = sized(1920, 1080)
C_Map = { GetBestMapForUnit = function() return 2437 end,
          GetPlayerMapPosition = noop, GetMapInfo = noop, GetMapRectOnMap = noop,
          GetUserWaypoint = function() return WAYPOINT end,
          SetUserWaypoint = function(p) WAYPOINT = p end,
          ClearUserWaypoint = function() WAYPOINT = nil end,
          GetUserWaypointHyperlink = function()
              return WAYPOINT and "|Hworldmap:1:1:1|h[Map Pin]|h" or nil
          end,
          GetWorldPosFromMapPos = noop,
          GetMapPosFromWorldPos = noop,
          CanSetUserWaypointOnMap = function(id) return id == 2437 end }
C_SuperTrack = { SetSuperTrackedUserWaypoint = noop, IsSuperTrackingUserWaypoint = noop }
C_Timer = { After = noop, NewTicker = function() return setmetatable({}, frameMT) end }
C_NamePlate = { GetNamePlates = function() return {} end }
-- Honor and conquest, which only ever rise here. CURRENCY_TOTALS is reachable
-- from the test so a run can put the player's bank where it wants it.
CURRENCY_TOTALS = { [1792] = 1000, [1602] = 500 }
Constants = { CurrencyConsts = { HONOR_CURRENCY_ID = 1792, CONQUEST_CURRENCY_ID = 1602 } }
C_CurrencyInfo = { GetCurrencyInfo = function(id)
    local q = CURRENCY_TOTALS[id]
    return q and { quantity = q, name = "stub" } or nil
end }
C_VignetteInfo = { GetVignettes = function() return {} end, GetVignetteInfo = noop,
                   GetVignettePosition = noop }
SENT_ADDON = {}
C_ChatInfo = { RegisterAddonMessagePrefix = noop,
               SendAddonMessage = function(prefix, payload, channel)
                   SENT_ADDON[#SENT_ADDON + 1] = { prefix = prefix, payload = payload }
               end,
               IsAddonMessagePrefixRegistered = function() return true end }
C_AddOns = { GetAddOnMetadata = function() return TOC_VERSION end }
Settings = { OpenToCategory = noop, RegisterAddOnCategory = noop,
             RegisterVerticalLayoutCategory = noop, CreateCheckbox = noop,
             RegisterAddOnSetting = noop, CreateControlTextContainer = noop }
UiMapPoint = { CreateFromCoordinates = function(z, x, y)
    return { uiMapID = z, position = { x = x, y = y } }
end }
StaticPopupDialogs, UISpecialFrames = {}, {}
StaticPopup_Show, StaticPopup_Hide = noop, noop
GameTooltip = any()
UnitExists = function() return false end
UnitAffectingCombat, UnitIsDeadOrGhost = noop, noop
GetAddOnMetadata = function() return TOC_VERSION end
InterfaceOptions_AddCategory, ReloadUI = noop, noop
UnitName = function() return "Player" end
UnitGUID, UnitIsGroupLeader, UnitIsGroupAssistant = noop, noop, noop
IsInGroup, IsInRaid = function() return false end, function() return false end
GetNumGroupMembers = function() return 0 end
SENT = {}
SendChatMessage = function(text, channel) SENT[#SENT + 1] = channel end
-- No LibStub stub any more: Libs/LibStub/LibStub.lua is in the .toc and
-- loads for real. A stub here shadowed it, and LibStub's own version check
-- indexes whatever global it finds -- so a function in that slot threw at
-- load, taking LibDataBroker and LibDBIcon down behind it.
--
-- strmatch is LibStub's, securecallfunction is CallbackHandler's. Both are
-- WoW globals with plain Lua equivalents.
strmatch = string.match
securecallfunction = function(fn, ...) return fn(...) end
CHAT, LINES = {}, {}
print = function(line)
    CHAT[#CHAT + 1] = line
    LINES[#LINES + 1] = line
end
string.join = function(sep, ...) return table.concat({...}, sep) end
tostringall = function(...) return ... end
-- WoW's global aliases. Real API, and code written against them looks like a
-- typo here without them.
tinsert, tremove, tContains = table.insert, table.remove, nil
sort, wipe = table.sort, function(t) for k in pairs(t) do t[k] = nil end return t end
format, strsub, strupper, strlower = string.format, string.sub, string.upper, string.lower
strtrim = function(v) return (tostring(v):gsub("^%s*(.-)%s*$", "%1")) end
strsplit = function(sep, str)
    local out = {}
    for piece in tostring(str):gmatch("[^" .. sep .. "]+") do out[#out + 1] = piece end
    return unpack(out)
end
max, min, abs, floor, ceil = math.max, math.min, math.abs, math.floor, math.ceil
"""

# Stores DEFAULTS lists as nil, which means the key is absent from that table
# and applyDefaults' loop never sees it. Seeded by hand there, and here.
SEED = """
function FRESH(ns)
    local db = {}
    ns.db = db
    db.crates = ns.Timers.New()
    db.phase = ns.Phase.New()
    db.learned, db.gaps, db.route = {}, {}, {}
    db.descent, db.flight, db.linger, db.release, db.log = {}, {}, {}, {}, {}
    db.enabled, db.share, db.waypoint, db.minimap = true, true, true, true
    db.minimapIcon = {}
    ns.remote = ns.Remote.New()
    return db
end
"""

# Nothing here should be typed by a player testing a fresh profile: one talks
# to the raid, the other throws away what the run just proved.
SKIP = ("announce", "wipe")
STRIP = re.compile(r"\|c[0-9a-fA-F]{8}|\|r")
API = re.compile(r"(?<![\w.])(C_\w+)\.(\w+)")


def toc_version() -> str:
    m = re.search(r"^##\s*Version:\s*(.+)$", (ROOT / "EasyWarCrates.toc").read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit("the .toc has no Version line")
    return m.group(1).strip()


def unstubbed(lua, toc):
    """Namespaced game APIs the addon calls that this harness does not declare.

    The stub set above is the client's API surface as far as this file is
    concerned, so a name missing from it is one of two things and both want
    looking at: a typo in the addon, or a stub that needs adding.

    This is the check that catches a renamed API, and it has to exist
    separately because the addon guards these calls now. C_Map's permission
    check was spelled CanSetUserWaypoint for the life of the file; guarding it
    stopped it throwing, which is right, and also stopped anything noticing.
    """
    out = []
    for rel in toc:
        # Vendored libraries are not ours to rename. They arrive and leave
        # wholesale from upstream, so a name this harness has not stubbed
        # is news about the stub set, not a typo worth reporting.
        if rel.startswith("Libs/"):
            continue
        text = re.sub(r"--[^\n]*", "", (ROOT / rel).read_text(encoding="utf-8"))
        for m in API.finditer(text):
            space, field = m.group(1), m.group(2)
            table = lua.globals()[space]
            if table is None:
                out.append(f"{rel} calls {space}.{field}, and {space} is not stubbed at all")
            elif table[field] is None:
                out.append(
                    f"{rel} calls {space}.{field}, which this harness does not stub -- wrong name, or a stub to add"
                )
    return sorted(set(out))


def main() -> int:
    toc = [
        line.strip()
        for line in (ROOT / "EasyWarCrates.toc").read_text(encoding="utf-8").splitlines()
        if line.strip().endswith(".lua")
    ]

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(CLIENT.replace("__NOW__", str(int(time.time()))).replace("__TOC_VERSION__", toc_version()))
    ns = lua.eval("{}")

    problems = []
    for rel in toc:
        try:
            lua.eval("function(p) return assert(loadfile(p)) end")(str(ROOT / rel))("EasyWarCrates", ns)
        except Exception as e:
            problems.append(f"{rel} would not load: {e}")
    print(f"loaded {len(toc) - len([p for p in problems if 'load' in p])} of {len(toc)} files in .toc order")

    problems += unstubbed(lua, toc)

    lua.execute(SEED)
    db = lua.globals().FRESH(ns)

    # The three ways the addon speaks, checked for existence before anything
    # calls them. A rename that takes a definition with it leaves every caller
    # calling nil, which in the client is silence rather than an error.
    for name in ("Print", "Say", "Debug"):
        if ns[name] is None:
            problems.append(f"ns.{name} is not defined -- every caller of it is a nil call")

    # The log is how something that happened an hour ago gets explained, so
    # what reaches it cannot depend on a display setting having been switched
    # on beforehand. Debug wrote nothing at all with verbose off, and the
    # record of what a client had sent did not survive a reload because of it.
    db.verbose, db.chatter = False, False
    db.log = lua.eval("{}")
    ns.Debug("a thing that happened")  # before attempt() exists, so called plainly
    kept = [str(db.log[i].text) for i in range(1, len(list(db.log)) + 1)]
    if kept != ["a thing that happened"]:
        problems.append(
            f"Debug remembered {kept} with verbose off -- the log has to hold it"
            " whether or not anybody asked to read it on screen"
        )
    said = len(list(lua.globals().CHAT))
    if said != 0:
        problems.append(f"Debug printed {said} lines with verbose off")
    db.log = lua.eval("{}")

    # The version was written in Core/Init.lua as well as in the .toc, and the
    # two drifted the moment the .toc was bumped: a 0.2.0 build said v0.1.0 at
    # login. That line is the one a player reads to tell two builds apart, so
    # the addon has to get it from the .toc and not from a copy.
    said = ns.Version() if ns.Version is not None else None
    if said != toc_version():
        problems.append(
            f"ns.Version() says {said!r} and the .toc says {toc_version()!r} -- the version is written down twice"
        )
    now = lua.globals().NOW
    zones = sorted(int(z) for z in ns.ZONES)

    def attempt(what, fn):
        try:
            return fn()
        except Exception as e:
            problems.append(f"{what}: {str(e).splitlines()[0]}")

    print("\nwhat the window renders with nothing to show")
    attempt("Model.BuildRows on an empty route", lambda: ns.Model.BuildRows(db.crates, db.route, now))
    attempt("Model.Headline outside any tracked zone", lambda: ns.Model.Headline(None, now))
    for z in zones:
        attempt(f"Model.Headline in {z}", lambda z=z: ns.Model.Headline(z, now))
        attempt(f"Model.LiveFor in {z}", lambda z=z: ns.Model.LiveFor(z, now))
        attempt(f"GetZoneInterval {z}", lambda z=z: ns.GetZoneInterval(z))
        attempt(f"Phase.Drift {z}", lambda z=z: ns.Phase.Drift(db.gaps, z, ns.Timers.GapCluster))
        attempt(
            f"Phase.Recall {z} on a shard never seen",
            lambda z=z: ns.Phase.Recall(db.phase, z, 1, ns.GetZoneInterval(z), now, 8),
        )
        attempt(f"GetDropPoints {z}", lambda z=z: ns.GetDropPoints(z))

    print("housekeeping that runs at login")
    attempt("Phase.Absorb on empty timers", lambda: ns.Phase.Absorb(db.phase, db.crates))
    attempt("Phase.Forget on an empty store", lambda: ns.Phase.Forget(db.phase, now))
    interval = lua.eval("function(z) return 1095 end")
    attempt("Timers.Prune on empty timers", lambda: ns.Timers.Prune(db.crates, interval, now))
    attempt("Timers.Sorted on empty timers", lambda: ns.Timers.Sorted(db.crates, interval, now))
    attempt("Route.Plan with no route set", lambda: ns.Route.Plan(db.crates, db.route, ns.GetZoneInterval, None, now))

    # The tooltip names the channel a click would use and AnnounceRow sends on
    # it. If those two ever disagree, the window promises one audience and the
    # message reaches another -- in somebody else's raid, that is the whole
    # point of naming it.
    print("where a click says it will go, against where it goes")
    STATES = [
        ("alone", "false", "false", "false", None, 2437),
        ("in a party", "true", "false", "false", "PARTY", 2395),
        ("a raid member", "true", "true", "false", "RAID", 2405),
        ("leading a raid", "true", "true", "true", "RAID_WARNING", 2413),
    ]
    for label, grouped, raid, lead, want, zone in STATES:
        row = lua.eval(
            "function(z) return { zoneID = z, shardID = 1, remaining = 300, entry = { source = 'yell' } } end"
        )(zone)
        lua.execute(f"""
            IsInGroup = function() return {grouped} end
            IsInRaid = function() return {raid} end
            UnitIsGroupLeader = function() return {lead} end
            UnitIsGroupAssistant = function() return false end
            SENT = {{}}
        """)
        said = attempt(f"RowChannel while {label}", lambda: ns.Comm.RowChannel())
        # two return values: the channel, and the wording the tooltip shows
        channel = said[0] if isinstance(said, tuple) else said
        if channel != want:
            problems.append(f"RowChannel while {label}: says {channel}, expected {want}")
        # and what a click actually does from that same state
        attempt(f"AnnounceRow while {label}", lambda r=row: ns.Comm.AnnounceRow(r))
        sent = lua.globals().SENT
        used = sent[1] if len(list(sent)) else None
        if used is not None and used != channel:
            problems.append(f"while {label} the tooltip says {channel} and the send used {used}")

    # A closed window means the player has put this away, and a pin takes the
    # map marker and the minimap arrow with it. Automatic pins stop; the ones
    # the player asks for do not.
    # The game holds one user waypoint, and this addon used to decide whether
    # to place one by consulting its own per-zone memory instead. So a pin set
    # in another zone since had replaced this zone's, and the next call refused
    # to put it back. Voidstorm's drop point repeated three cycles running on
    # 2 Oct and the third flight went unmarked, with the one waypoint sitting
    # in Slayer's Rise.
    print("a pin moved away by another zone is put back")
    spot = lua.eval("function(x, y) return { x = x, y = y } end")
    lua.execute("WAYPOINT = nil")
    attempt("the crate in ZA is pinned", lambda: ns.OnHovering(2437, spot(0.40, 0.40), 0.01))
    first = lua.globals().WAYPOINT
    if first is None or int(first.uiMapID) != 2437:
        problems.append(f"the first pin did not land in ZA: {first and dict(first)}")

    # Deliberately the same coordinates: two zones can hold a drop point at
    # the same fraction of their own map, and then only the zone tells them
    # apart.
    attempt("a crate in VS takes the waypoint", lambda: ns.OnHovering(2405, spot(0.40, 0.40), 0.01))
    moved = lua.globals().WAYPOINT
    if moved is None or int(moved.uiMapID) != 2405:
        problems.append(f"the waypoint did not move to VS: {moved and dict(moved)}")

    # The same spot in ZA as the first call. The memory says it is already
    # pinned there; the game says the pin is in Voidstorm.
    attempt("ZA comes round again at the same spot", lambda: ns.OnHovering(2437, spot(0.40, 0.40), 0.01))
    back = lua.globals().WAYPOINT
    if back is None or int(back.uiMapID) != 2437:
        problems.append(
            "a repeated drop point went unpinned because another zone had taken the"
            f" waypoint: it is still on {back and int(back.uiMapID)}"
        )

    # Putting the pin back after another zone took it has to be said out loud.
    # It is the only way to watch the thing that was broken: a repeated drop
    # point went unmarked for a whole flight and nothing was printed either
    # way. Read from db.log, which ns.Say always writes whatever the chat
    # setting is.
    def pinLines():
        return [
            STRIP.sub("", str(db.log[i].text))
            for i in range(1, len(list(db.log)) + 1)
            if "map pin set on" in str(db.log[i].text)
        ]

    db.log = lua.eval("{}")
    lua.execute("WAYPOINT = nil")
    attempt("first pin in ZA", lambda: ns.OnHovering(2437, spot(0.40, 0.40), 0.01))
    attempt("VS takes the waypoint", lambda: ns.OnHovering(2405, spot(0.40, 0.40), 0.01))
    attempt("ZA comes round again", lambda: ns.OnHovering(2437, spot(0.40, 0.40), 0.01))
    lines = pinLines()
    if len(lines) != 3:
        problems.append(
            f"{len(lines)} pin lines for three placements, expected 3 -- the third is the"
            f" pin coming back after VS took it, and it is the only way to see that: {lines}"
        )

    # But a parachute drifting across the zone it is already pinned in stays
    # quiet, which is what the once-per-zone rule was for in the first place.
    db.log = lua.eval("{}")
    for step in (0.42, 0.44, 0.46):
        attempt(f"the parachute drifts to {step}", lambda v=step: ns.OnHovering(2437, spot(v, 0.40), 0.01))
    drift = pinLines()
    if drift:
        problems.append(
            f"a parachute drifting across one zone printed {len(drift)} pin lines,"
            " which is the forty-lines-in-eighty-seconds problem again"
        )

    # Hand the next check the state it expects: the pin back on the spot it
    # drives, so "already in place" really is in place.
    attempt("the pin returns to the spot the next check uses", lambda: ns.OnHovering(2437, spot(0.40, 0.40), 0.01))
    db.log = lua.eval("{}")

    # And a pin already where it should be is left alone, or a drifting crate
    # would rewrite the waypoint on every sweep.
    lua.execute("SET_CALLS = 0")
    realSet = ns.SetCratePin
    ns.SetCratePin = lua.eval("function(...) SET_CALLS = SET_CALLS + 1 return REAL_SET(...) end")
    lua.globals().REAL_SET = realSet
    attempt("ZA again, unmoved", lambda: ns.OnHovering(2437, spot(0.40, 0.40), 0.01))
    if int(lua.globals().SET_CALLS) != 0:
        problems.append(f"a pin already in place was rewritten {lua.globals().SET_CALLS} times")
    ns.SetCratePin = realSet
    lua.execute("WAYPOINT = nil")

    print("a closed window stops the pins the addon places by itself")
    lua.execute("PINNED = {}")
    ns.SetCratePin = lua.eval("""
        function(zoneID, x, y, quiet) PINNED[#PINNED + 1] = zoneID return true, nil end
    """)
    makeSpot = lua.eval("function(x, y) return { x = x, y = y } end")
    for i, (shown, want) in enumerate(((True, 1), (False, 0), (True, 1))):
        lua.execute("PINNED = {}")
        db.windowShown = shown
        attempt(
            f"OnHovering with the window {'open' if shown else 'closed'}",
            lambda i=i: ns.OnHovering(2437, makeSpot(0.2 + i * 0.2, 0.3 + i * 0.2), 0.01),
        )
        got = len(list(lua.globals().PINNED))
        if got != want:
            problems.append(f"window shown={shown}: placed {got} pins, expected {want}")
    db.windowShown = True

    # The switch must silence chat without silencing the log. db.log is what a
    # failure gets diagnosed from afterwards, and trading that for quiet would
    # give up a real capability to gain a cosmetic one.
    print("what the chat switch silences, and what it must not")
    for chatter, verbose, want_chat in ((False, False, 0), (True, False, 1), (False, True, 1)):
        lua.execute("CHAT = {}")
        db.log = lua.eval("{}")
        db.chatter, db.verbose = chatter, verbose
        attempt(f"Say with chatter={chatter} verbose={verbose}", lambda: ns.Say("a crate landed somewhere"))
        said = len(list(lua.globals().CHAT))
        logged = len(list(db.log))
        label = f"chatter={chatter} verbose={verbose}"
        if said != want_chat:
            problems.append(f"{label}: printed {said} chat lines, expected {want_chat}")
        if logged != 1:
            problems.append(f"{label}: wrote {logged} log lines, expected 1 -- the log must not be silenced")
    db.chatter, db.verbose = False, False

    # Naming the addon is not worth interrupting twenty people, so it must never
    # take the privileged channel even when this client could. And it holds a
    # cooldown, because a button that speaks to a group and can be held down is
    # a button that will be.
    # What goes on the wire has to say when the stage began, not when the
    # message was sent. The receiver counts the descent from it, so a send-time
    # stamp restarts that countdown on every re-send -- which is what a friend's
    # parachute did eight times in two minutes on 26 Sep.
    print("the wire carries when it happened, not when it was sent")
    lua.execute("""
        IsInGroup = function() return true end
        IsInRaid = function() return true end
        SENT_ADDON = {}
    """)
    began = now - 40
    for zone, stage, field in ((2437, "falling", "since"), (2395, "ground", "groundAt")):
        lua.execute(f"""
            ns_scanner_live = {{ {field} = {began}, x = 0.5, y = 0.5 }}
        """)
        prev = ns.Scanner
        ns.Scanner = lua.eval("{ LiveCrate = function() return ns_scanner_live end }")
        attempt(
            f"Comm.Report {stage}", lambda z=zone, st=stage: ns.Comm.Report(z, 99, st, lua.eval("{ x = 0.5, y = 0.5 }"))
        )
        ns.Scanner = prev

    sent = lua.globals().SENT_ADDON
    if len(list(sent)) != 2:
        problems.append(f"Comm.Report put {len(list(sent))} messages on the wire, expected 2")
    for i in range(1, len(list(sent)) + 1):
        decoded = ns.Remote.Decode(sent[i]["prefix"], sent[i]["payload"], "Someone")
        if not decoded:
            problems.append("a report this addon sent cannot be decoded by it")
        elif decoded["at"] != began:
            problems.append(
                f"{decoded['stage']} went out stamped {decoded['at'] - began:+d}s "
                f"from when it began -- the receiver counts the descent from this"
            )

    print("naming the addon stays out of the raid warning")
    lua.execute("""
        IsInGroup = function() return true end
        IsInRaid = function() return true end
        UnitIsGroupLeader = function() return true end
        UnitIsGroupAssistant = function() return false end
        SENT = {}
    """)
    said, channel = attempt("AnnounceAddon while leading a raid", lambda: ns.Comm.AnnounceAddon()) or (None, None)
    if channel != "RAID":
        problems.append(f"AnnounceAddon while leading used {channel}, expected RAID")
    sent = lua.globals().SENT
    if len(list(sent)) != 1 or sent[1] != "RAID":
        problems.append(f"AnnounceAddon sent on {list(sent)}, expected one RAID")
    again = attempt("AnnounceAddon twice in a row", lambda: ns.Comm.AnnounceAddon())
    again = again[0] if isinstance(again, tuple) else again
    if again != "too-soon":
        problems.append(f"AnnounceAddon repeated immediately and returned {again}")

    lua.execute("IsInGroup = function() return false end")
    alone = attempt("AnnounceAddon alone", lambda: ns.Comm.AnnounceAddon())
    alone = alone[0] if isinstance(alone, tuple) else alone
    if alone != "alone":
        problems.append(f"AnnounceAddon alone returned {alone}, expected 'alone'")

    cmds = re.findall(r"^HANDLERS\.(\w+)", (ROOT / "Core/Commands.lua").read_text(encoding="utf-8"), re.M)
    run = [c for c in sorted(set(cmds)) if c not in SKIP]
    print(f"every one of the {len(run)} commands a fresh player might type")
    for cmd in run + ["route ZA VS", "route"]:
        lua.execute("LINES = {}")
        attempt(f"/ewc {cmd}", lambda c=cmd: lua.globals().SlashCmdList["EASYWARCRATES"](c))
        # The dispatcher catches a broken handler now, so a command that fails
        # says so in its own output instead of reaching the caller.
        lines = lua.globals().LINES
        for i in range(1, len(list(lines)) + 1):
            if "broke partway" in lines[i]:
                problems.append(f"/ewc {cmd} -> {STRIP.sub('', lines[i])}")

    # One parachute must not be announced once every twenty seconds. Supersede
    # drops their report the moment this client sees the crate, so their next
    # re-send finds an empty store and Note calls it new -- correctly. What has
    # to stay quiet is the chat line, and only when the crate is in view.
    print("a crate this client can see is not announced on every re-send")
    # The receive path checks the sender really is in the group, which is
    # the guard against anyone on the realm handing this client a timer.
    lua.execute("""
        IsInGroup = function() return true end
        UnitInRaid = function() return 1 end
        UnitInParty = function() return true end
    """)
    seen = {}

    def hear(zone, shard, at, live_shard):
        lua.execute("CHAT = {}")
        ns.Scanner.LiveCrate = lua.eval(
            "function() return nil end"
            if live_shard is None
            else f"function() return {{ zoneID = {zone}, shard = {live_shard},"
            f" phase = 'falling', since = {at}, seen = NOW }} end"
        )
        wire = ns.Remote.Encode(lua.eval(f"{{ stage = 'falling', zoneID = {zone}, shardID = {shard}, at = {at} }}"))
        attempt(
            f"a falling report for shard {shard} with {live_shard} in view",
            lambda: ns.Comm.OnAddonMessage("EWC1", wire, "RAID", "Scout-Realm"),
        )
        said = [STRIP.sub("", v) for v in dict(lua.globals().CHAT).values()]
        return len([v for v in said if "says a crate is" in v])

    # Nothing in view: their report is the only thing there is, so it is said.
    seen["unseen"] = hear(2437, 7, now - 10, None)
    # The same crate, in view, after this client has seen it for itself.
    ns.Remote.Supersede(ns.remote, 2437, 7, "falling")
    seen["in view"] = hear(2437, 7, now - 10, ns.Shard.ZONE)

    if seen["unseen"] != 1:
        problems.append(f"a crate nobody here can see was announced {seen['unseen']} times, expected 1")
    if seen["in view"] != 0:
        problems.append(f"a crate in view was announced {seen['in view']} times, expected silence")

    # The log tag has to credit the rule that actually kept it quiet. An anchor
    # is never announced whatever is in front of the player -- RANK has no
    # entry for it -- so labelling one "in view, not announced" blames the
    # in-view rule for silence it had nothing to do with. Seen in a player's log
    # against a CrateTrackerZK anchor in Eversong.
    def tagOf(stage, shard, live_shard):
        while len(list(ns.Comm.heard)) > 0:
            lua.eval("function(h) table.remove(h) end")(ns.Comm.heard)
        ns.Scanner.LiveCrate = lua.eval(
            f"function() return {{ zoneID = 2437, shard = {live_shard},"
            f" phase = 'falling', since = NOW, seen = NOW }} end"
        )
        wire = ns.Remote.Encode(lua.eval(f"{{ stage = '{stage}', zoneID = 2437, shardID = {shard}, at = {now - 10} }}"))
        ns.Remote.Supersede(ns.remote, 2437, shard, stage)
        attempt(
            f"a {stage} report with shard {live_shard} in view",
            lambda: ns.Comm.OnAddonMessage("EWC1", wire, "RAID", "Scout-Realm"),
        )
        rows = list(ns.Comm.heard)
        return bool(rows and ns.Comm.heard[1].inView)

    if not tagOf("falling", 11, ns.Shard.ZONE):
        problems.append("a falling crate in view was not tagged, so the log cannot say why it stayed quiet")
    if tagOf("anchor", 12, ns.Shard.ZONE):
        problems.append(
            "an anchor in view was tagged 'not announced', which credits the in-view rule for silence that RANK decides"
        )

    # A sender the client will not let the addon read. 12.1 made senders secret
    # in some circumstances and 12.1.5 widened the mechanism: tostring keeps the
    # secret, and cutting the realm off one by indexing it throws. That happens
    # inside isSelf, which is the first line of both handlers, so a single
    # unreadable sender took down the reader for every addon's traffic in that
    # event, not just for its own message. Seen in a player's BugSack on 10 Oct
    # at Comm.lua:64.
    print("a sender this client is not allowed to read")
    lua.execute("""
        SECRET_SENDER = setmetatable({}, {
            __tostring = function() error("a secret string cannot be read") end,
            __index = function() error("a secret string cannot be read") end,
        })
        issecretvalue = function(v) return v == SECRET_SENDER end
    """)
    secret = lua.globals().SECRET_SENDER
    ns.Comm.secretSenders = 0
    hidden = ns.Remote.Encode(lua.eval(f"{{ stage = 'falling', zoneID = 2437, shardID = 21, at = {now - 10} }}"))
    attempt(
        "an addon message from a sender the client keeps secret",
        lambda: ns.Comm.OnAddonMessage("EWC1", hidden, "RAID", secret),
    )
    attempt(
        "a chat line from a sender the client keeps secret",
        lambda: ns.Comm.OnChat(
            "Hated Gaming - War Crate Alert! Flying in Zul'Aman - Shard: 21", secret, "RAID_WARNING"
        ),
    )
    if (ns.Comm.secretSenders or 0) != 2:
        problems.append(
            f"{ns.Comm.secretSenders or 0} of 2 unreadable senders were counted, so the refusal is one nobody can see"
        )

    # And a sender that can be read still gets through, or the guard has eaten
    # the feature it was added to protect.
    lua.execute("CHAT = {}")
    ns.Scanner.LiveCrate = lua.eval("function() return nil end")
    ns.remote = ns.Remote.New()
    plain = ns.Remote.Encode(lua.eval(f"{{ stage = 'falling', zoneID = 2437, shardID = 22, at = {now - 10} }}"))
    attempt(
        "an ordinary sender after one that was secret",
        lambda: ns.Comm.OnAddonMessage("EWC1", plain, "RAID", "Scout-Realm"),
    )
    said = [STRIP.sub("", v) for v in dict(lua.globals().CHAT).values()]
    if len([v for v in said if "says a crate is" in v]) != 1:
        problems.append("a readable sender was refused along with the secret one")
    lua.execute("issecretvalue = nil")

    # Their predicted-drop line, end to end: the chat event, the pin, the held
    # report, and the row the window would draw from it. The parse itself is
    # covered in tests/spec_remote.lua; what only this can prove is that the
    # handler is wired to it and that the row comes out with the position on it.
    print("a drop point read out of somebody else's map pin")
    ns.remote = ns.Remote.New()
    ns.Scanner.LiveCrate = lua.eval("function() return nil end")
    pin = "|cffffff00|Hworldmap:2437:4690:6220|h[Map Pin Location]|h|r"
    attempt(
        "RCT's predicted drop location in the raid",
        lambda: ns.Comm.OnChat(
            "Hated Gaming War Supply Crate - Predicted Drop Location: Zul'Aman " + pin, "Rdy-Whisperwind", "RAID_LEADER"
        ),
    )
    # Both of these return several values, and lupa hands back a tuple where
    # Lua would have dropped all but the first.
    first = lua.eval("function(f, a, b, c) return (f(a, b, c)) end")
    held = first(ns.Remote.For, ns.remote, 2437, now)
    if not held:
        problems.append("a predicted drop location in the raid was not held at all")
    else:
        if (held["x"], held["y"]) != (0.469, 0.622):
            problems.append(f"the pin came out at {held['x']}, {held['y']}, expected 0.469, 0.622")
        if held["stage"] != "flying":
            problems.append(f"a predicted drop is stage {held['stage']}, expected flying")
    row = ns.Model.LiveFor(2437, now)
    if not row or row["phase"] != "inbound" or not row["x"]:
        problems.append(f"the window would draw {row and dict(row)} for a zone somebody else has a drop point for")
    # And it must not have answered a question it says nothing about.
    if first(ns.Remote.ShardFor, ns.remote, 2437, now) is not None:
        problems.append("a shardless report was handed back as the shard the raid is in")

    # His, 18 Oct: the crate in Zul'Aman looted, and the row still counting
    # down to its landing while he flew to Eversong. RCT announces the claimed
    # crate in the same words as the parachute, so their line arrives after the
    # loot -- and a reload had emptied the store, leaving the repeat rule no
    # earlier line of theirs to recognise it against. What the handler has
    # instead is the scanner: a crate this client watched land and took.
    print("their account of a crate we looted ourselves")
    ns.remote = ns.Remote.New()
    ns.Scanner.LiveCrate = lua.eval(
        "function(z) if z == 2437 then return { phase = 'ground', mine = true,"
        " claimedAt = NOW - 20, groundAt = NOW - 40, seen = NOW, shard = 44,"
        " x = 0.3675, y = 0.6790 } end end"
    )
    attempt(
        "RCT announcing the crate we just took",
        lambda: ns.Comm.OnChat(
            "Hated Gaming War Supply Crate Dropped - Location: Zul'Aman "
            "|cffffff00|Hworldmap:2437:3675:6790|h[Map Pin Location]|h|r",
            "Rdy-Whisperwind",
            "RAID_LEADER",
        ),
    )
    if first(ns.Remote.For, ns.remote, 2437, now) is not None:
        problems.append(
            "their account of a crate this client looted was stored as a fresh"
            " sighting, so the row counts down to a landing that has happened"
        )
    row = ns.Model.LiveFor(2437, now)
    if not row or row["phase"] != "ground":
        problems.append(
            f"the window draws {row and dict(row)} for a zone whose crate is on the ground in front of the player"
        )
    ns.Scanner.LiveCrate = lua.eval("function() return nil end")
    ns.remote = ns.Remote.New()

    # What the hour pays, through the real sampling path: the currency read,
    # the ticker's sample and the figure the window strip is built from. The
    # maths is covered in tests/spec_earn.lua; this is the wiring, the currency
    # ids and the clock.
    print("what the hour is paying")
    # This scenario is the only one that moves the clock, and everything after
    # it dates reports against the same clock, so it puts both back when done.
    was_now = lua.globals().NOW
    ns.earn = ns.Earn.New()
    lua.execute("CURRENCY_TOTALS = { [1792] = 1000, [1602] = 500 }")
    ns.SampleEarnings()
    for _minute in range(11):
        lua.execute(
            "NOW = NOW + 60"
            " CURRENCY_TOTALS[1792] = CURRENCY_TOTALS[1792] + 100"
            " CURRENCY_TOTALS[1602] = CURRENCY_TOTALS[1602] + 25"
        )
        ns.SampleEarnings()
    honor, conquest, span = ns.Earn.Rate(ns.earn, lua.globals().NOW)
    if not conquest:
        problems.append(f"eleven minutes of earning produced no rate at all (span {span})")
    # 100 honor and 25 conquest a minute is 6000 and 1500 an hour.
    elif abs(honor - 6000) > 60 or abs(conquest - 1500) > 15:
        problems.append(f"the hour reads {honor} honor and {conquest} conquest, expected about 6000 and 1500")
    # Buying a piece of gear takes 1750 conquest out of the bank in one tick.
    lua.execute("NOW = NOW + 60 CURRENCY_TOTALS[1602] = CURRENCY_TOTALS[1602] - 1750")
    ns.SampleEarnings()
    spent = ns.Earn.Rate(ns.earn, lua.globals().NOW)[1]
    if spent is None or spent < 0:
        problems.append(f"buying a piece of gear read as {spent} conquest an hour")
    lua.execute(f"NOW = {was_now}")
    ns.earn = ns.Earn.New()

    lua.execute("""
        IsInGroup = function() return false end
        UnitInRaid, UnitInParty = function() end, function() end
    """)

    # Twenty messages per five seconds per sender, and going over used to be a
    # silent return -- so a real sighting arriving inside somebody's burst of
    # RCT token handshakes was dropped without a trace. And /ewc comm said
    # "alone you will see nothing" on the same screen as 122 counted messages.
    print("traffic that arrives and says nothing is still traffic")
    lua.execute("""
        IsInGroup = function() return true end
        UnitInRaid = function() return 1 end
        UnitInParty = function() return true end
    """)
    ns.Comm.handshakes, ns.Comm.rateLimited, ns.Comm.secretSenders = 0, 0, 0
    ns.remote = ns.Remote.New()
    db.unknownZones = lua.eval("{}")
    while len(list(ns.Comm.heard)) > 0:
        lua.eval("function(h) table.remove(h) end")(ns.Comm.heard)

    # GetTime is pinned at 0 in this harness, so the window never advances and
    # all of these land in one.
    # Twenty about Zul'Aman, then five about Harandar: if the limit holds, the
    # last five never reach the store. The log alone cannot tell 20 accepted
    # from 25: HEARD_MAX is also 20, so both saturate it.
    for i in range(25):
        zone = 2437 if i < 20 else 2413
        wire = ns.Remote.Encode(lua.eval(f"{{ stage = 'falling', zoneID = {zone}, shardID = 1, at = {now - 30 + i} }}"))
        attempt(
            f"message {i + 1} of 25 from one sender",
            lambda w=wire: ns.Comm.OnAddonMessage("EWC1", w, "RAID", "Flooder-Realm"),
        )
    dropped = int(ns.Comm.rateLimited or 0)
    if dropped != 5:
        problems.append(
            f"25 messages from one sender in one window dropped {dropped}, expected 5"
            " -- the limit is 20, and going over has to be counted rather than silent"
        )
    # The count is not the point on its own: the message has to actually be
    # refused. Twenty distinct reports should be held, not twenty-five.
    if ns.Remote.For(ns.remote, 2413, now) is not None:
        problems.append(
            "a message past the limit still reached the store -- counting a drop while"
            " still letting the message through is not a rate limit"
        )

    lua.execute("LINES = {}")
    attempt("/ewc comm after the burst", lambda: lua.globals().SlashCmdList["EASYWARCRATES"]("comm"))
    said = [STRIP.sub("", lua.globals().LINES[i]) for i in range(1, len(list(lua.globals().LINES)) + 1)]
    if not any("over 20 messages in 5s" in v for v in said):
        problems.append(f"/ewc comm did not mention the dropped messages: {said}")

    # Now the other silence: counted traffic, nothing logged.
    while len(list(ns.Comm.heard)) > 0:
        lua.eval("function(h) table.remove(h) end")(ns.Comm.heard)
    ns.Comm.handshakes = 122
    lua.execute("LINES = {}")
    attempt(
        "/ewc comm with counted traffic and an empty log", lambda: lua.globals().SlashCmdList["EASYWARCRATES"]("comm")
    )
    said = [STRIP.sub("", lua.globals().LINES[i]) for i in range(1, len(list(lua.globals().LINES)) + 1)]
    if any("alone you will see nothing" in v for v in said):
        problems.append("/ewc comm blamed being alone while 122 messages had been counted")
    if not any("the channel" in v and "alive" in v for v in said):
        problems.append(f"/ewc comm did not say the channel is alive: {said}")

    # And with nothing at all counted, being alone is the right answer.
    ns.Comm.handshakes, ns.Comm.rateLimited, ns.Comm.secretSenders = 0, 0, 0
    lua.execute("LINES = {}")
    attempt(
        "/ewc comm with nothing heard and nothing counted", lambda: lua.globals().SlashCmdList["EASYWARCRATES"]("comm")
    )
    said = [STRIP.sub("", lua.globals().LINES[i]) for i in range(1, len(list(lua.globals().LINES)) + 1)]
    if not any("alone you will see nothing" in v for v in said):
        problems.append(f"/ewc comm stopped explaining a genuinely empty log: {said}")

    lua.execute("""
        IsInGroup = function() return false end
        UnitInRaid, UnitInParty = function() end, function() end
    """)
    ns.remote = ns.Remote.New()

    # Nothing left this client until the crate was already under its parachute,
    # so a scout watching a transport cross Eversong knew everything and said
    # nothing -- the prediction, which is the point of the addon, was spent
    # locally. The landing spot goes out now while the transport is still in
    # the air.
    print("the predicted landing spot goes to the group")
    lua.execute("""
        IsInGroup = function() return true end
        UnitInRaid = function() return 1 end
        UnitInParty = function() return true end
    """)
    db.share, db.announce, db.waypoint = True, False, True
    ns.Scanner.CurrentShard = lua.eval("function() return 4242 end")
    # Earlier checks left a live crate stubbed and moved NOW on. LiveFor prefers
    # what this client can see over what it was told, so the sighting has to go
    # or it answers instead of the report.
    ns.Scanner.LiveCrate = lua.eval("function() return nil end")
    now = int(lua.globals().NOW)

    def sent():
        out = []
        for i in range(1, len(list(lua.globals().SENT_ADDON)) + 1):
            row = lua.globals().SENT_ADDON[i]
            if str(row.prefix) == "EWC1":
                out.append(str(row.payload))
        return out

    # Circling its drop point: about to release, and the spot is as good as it
    # gets. Zul'Aman, because the pin checks above left a waypoint there.
    lua.execute("SENT_ADDON = {}")
    attempt("a transport circling 44.0, 51.0", lambda: ns.OnHovering(2437, spot(0.44, 0.51), 0.01))
    wire = sent()
    if len(wire) != 1:
        problems.append(f"circling sent {len(wire)} reports, expected 1: {wire}")

    # Nothing recorded that this client had said anything, so testing the
    # sharing between two people meant reading the receiver's log and inferring
    # the sender's half -- and when nothing arrived there was no way to tell
    # "never sent" from "sent and lost".
    outgoing = [ns.Comm.heard[i] for i in range(1, len(list(ns.Comm.heard)) + 1) if ns.Comm.heard[i].sent]
    if len(outgoing) != 1:
        problems.append(
            f"{len(outgoing)} outgoing lines in the log for one send -- /ewc comm cannot show the sender their own half"
        )
    elif str(outgoing[0].verdict) != "sent":
        problems.append(f"the outgoing line says {outgoing[0].verdict!r}, expected 'sent'")
    elif "ZA" not in str(outgoing[0].text):
        problems.append(f"the outgoing line does not name the zone: {outgoing[0].text!r}")
    else:
        r = ns.Remote.Decode("EWC1", wire[0], "Scout-Realm")
        if r is None:
            problems.append(f"what went out does not decode: {wire[0]!r}")
        else:
            if str(r.stage) != "flying":
                problems.append(f"the report says stage {r.stage}, expected flying")
            if int(r.shardID) != int(ns.Shard.ZONE):
                problems.append(f"the report carries shard {r.shardID}, expected the zone's one")
            if abs(float(r.x) - 0.44) > 0.0001 or abs(float(r.y) - 0.51) > 0.0001:
                problems.append(
                    f"the report carries {r.x},{r.y} -- it has to be the predicted"
                    " landing spot, not where the transport is"
                )
            # And the receiving side has to turn it into a row it can act on.
            ns.remote = ns.Remote.New()
            # Note hands back the verdict and the stored entry together.
            verdict = ns.Remote.Note(ns.remote, r, now)
            verdict = verdict[0] if isinstance(verdict, tuple) else verdict
            if str(verdict) != "new":
                problems.append(f"a receiver would not keep the report: {verdict}")
            live = ns.Model.LiveFor(2437, now)
            if live is None or str(live.phase) != "inbound":
                problems.append(f"a receiver draws no inbound row from it: {live and str(live.phase)}")
            elif abs(float(live.x) - 0.44) > 0.0001:
                problems.append("the row lost the spot, so clicking it would pin nothing")
            ns.remote = ns.Remote.New()

    aim = lua.eval(
        "function(x, y, ok) return { ok = ok, aim = { spot = { x = x, y = y },"
        " p = 0.4, tan = 0.02 }, contenders = {} } end"
    )
    fit = lua.eval("function() return { n = 5 } end")

    # The moment a transport is seen, before anything is known about where it
    # will land. Committing takes five or six sightings and that window used to
    # be silence: the one zone with a crate inbound looked like the five
    # without one.
    lua.execute("SENT_ADDON = {}")
    # 4242 is what CurrentShard answers, so the follow-up prediction lands on
    # the same cooldown key. With two different shards the key never collides
    # and the test cannot fail however the key is built.
    attempt("a transport spotted in Harandar", lambda: ns.OnTransportSpotted(2413, 4242))
    wire = sent()
    if len(wire) != 1:
        problems.append(f"spotting a transport sent {len(wire)} reports, expected 1")
    else:
        r = ns.Remote.Decode("EWC1", wire[0], "Scout-Realm")
        if r is None or str(r.stage) != "flying" or int(r.shardID) != int(ns.Shard.ZONE):
            problems.append(f"the bare sighting does not decode as a flying report: {wire[0]!r}")
        elif r.x is not None:
            problems.append("the bare sighting carries coordinates it cannot have yet")
        else:
            ns.remote = ns.Remote.New()
            ns.Remote.Note(ns.remote, r, now)
            live = ns.Model.LiveFor(2413, now)
            if live is None or str(live.phase) != "inbound":
                problems.append("a receiver draws no row from a transport with no spot yet")
            ns.remote = ns.Remote.New()

    # And the spot that follows a few seconds later must not be swallowed by
    # the cooldown the bare sighting just started.
    lua.execute("SENT_ADDON = {}")
    attempt("the call firms up moments later", lambda: ns.OnPrediction(2413, aim(0.43, 0.46, True), fit()))
    wire = sent()
    if len(wire) != 1:
        problems.append(
            f"the landing spot sent {len(wire)} reports, expected 1 -- one cooldown key"
            " for both would drop whichever came second"
        )
    elif ns.Remote.Decode("EWC1", wire[0], "Scout-Realm").x is None:
        problems.append("the follow-up carries no spot, which is the half worth having")

    # Through the scanner, because the wiring is the part that can go missing:
    # calling ns.OnTransportSpotted by hand proves the function and nothing
    # about whether a transport in the world reaches it.
    lua.execute("""
        SENT_ADDON = {}
        VIG_FLY = "Vignette-0-3299-2512-5150-0-00004F1A77"
        C_VignetteInfo = {
            GetVignettes = function() return { VIG_FLY } end,
            GetVignetteInfo = function()
                return { vignetteID = 3689, name = "War Supply Crate",
                         atlasName = "Vehicle-Air-Occupied", onWorldMap = true,
                         onMinimap = true, objectGUID = VIG_FLY }
            end,
            GetVignettePosition = function() return { x = 0.5, y = 0.5 } end,
        }
        C_Map.GetBestMapForUnit = function() return 2512 end
    """)
    attempt("a transport appears in the world", ns.Scanner.OnVignettesUpdated)
    wire = sent()
    if len(wire) != 1:
        problems.append(
            f"a transport seen in the world sent {len(wire)} reports, expected 1 --"
            " the scanner has to reach OnTransportSpotted, not just the function exist"
        )
    else:
        r = ns.Remote.Decode("EWC1", wire[0], "Scout-Realm")
        if r is None or str(r.stage) != "flying":
            problems.append(f"the world sighting did not go out as flying: {wire[0]!r}")
        elif int(r.shardID) != int(ns.Shard.ZONE):
            problems.append(
                f"the report carries shard {r.shardID}, expected the zone's one, whatever"
                " the transport's scrambled GUID says"
            )
    lua.execute("""
        C_VignetteInfo = { GetVignettes = function() return {} end,
                           GetVignetteInfo = function() end,
                           GetVignettePosition = function() end }
        C_Map.GetBestMapForUnit = function() return 2437 end
        SENT_ADDON = {}
    """)
    # The track outlives the stub, and a live transport makes BuildRows return a
    # row -- which changes which branch the tooltip check below takes.
    attempt("the transport leaves", lambda: ns.Scanner.EndTracks(2512))

    # A call that has not resolved is worth printing for whoever can watch it
    # resolve, and is not worth putting in somebody else's window as a fact.
    lua.execute("SENT_ADDON = {}")
    # A zone that has sent nothing yet: in Zul'Aman the circling report above
    # would be swallowed by SEND_COOLDOWN and this would pass without the firm
    # test doing any of the work.
    attempt("a prediction that has not resolved", lambda: ns.OnPrediction(2444, aim(0.30, 0.30, False), fit()))
    if sent():
        problems.append("an unresolved prediction was put on the wire as a fact")

    # A firm one is. Different spot, or the cooldown from the circling report
    # would swallow it.
    lua.execute("SENT_ADDON = {}")
    attempt("a firm prediction", lambda: ns.OnPrediction(2405, aim(0.61, 0.22, True), fit()))
    wire = sent()
    if len(wire) != 1:
        problems.append(f"a firm prediction sent {len(wire)} reports, expected 1: {wire}")

    # With no shard there is no timer to key, so nothing goes out rather than
    # something unusable.
    ns.Scanner.CurrentShard = lua.eval("function() return nil end")
    lua.execute("SENT_ADDON = {}")
    attempt(
        "a firm prediction in a zone whose shard is unknown",
        lambda: ns.OnPrediction(2413, aim(0.70, 0.30, True), fit()),
    )
    if sent():
        problems.append("a report went out with no shard, which no receiver can key")

    lua.execute("""
        IsInGroup = function() return false end
        UnitInRaid, UnitInParty = function() end, function() end
        SENT_ADDON = {}
    """)

    # The minimap button is LibDBIcon's now, and registering it is the whole
    # of the new code. PLAYER_LOGIN is what runs it in game and this harness
    # cannot fire events, so ns.SetupMinimap is named for exactly this.
    print("the minimap button registers, answers a click and fills a tooltip")
    lua.execute("""
        TIPLINES = {}
        FAKETIP = { AddLine = function(self, text) TIPLINES[#TIPLINES + 1] = text end }
        CLICKED = {}
    """)
    ns.ToggleWindow = lua.eval('function() CLICKED[#CLICKED + 1] = "window" end')
    Settings = lua.globals().Settings
    Settings.OpenToCategory = lua.eval('function() CLICKED[#CLICKED + 1] = "settings" end')

    # Nobody's button moves because the library under it changed. A dragged
    # angle carries across; a profile that never dragged one keeps the spot the
    # hand-rolled button defaulted to, rather than LibDBIcon's 225.
    for label, angle, want in (("carrying a dragged angle", 137, 137), ("that never dragged it", None, 200)):
        db.minimapIcon = lua.eval("{}")
        db.minimapAngle = angle
        attempt(f"SetupMinimap on a profile {label}", ns.SetupMinimap)
        got = db.minimapIcon.minimapPos
        if got != want:
            problems.append(f"a profile {label} put the button at {got}, expected {want}")
        if db.minimapAngle is not None:
            problems.append(f"a profile {label} kept minimapAngle, so it migrates again every login")

    # Parenthesised in Lua: LibStub's __call is GetLibrary, which returns the
    # library and its minor, and this runtime unpacks that into a tuple.
    ldb = lua.eval('(LibStub("LibDataBroker-1.1"))')
    icon = lua.eval('(LibStub("LibDBIcon-1.0"))')
    if not icon.IsRegistered(icon, "EasyWarCrates"):
        problems.append("SetupMinimap ran but LibDBIcon has no button registered")

    obj = ldb.GetDataObjectByName(ldb, "EasyWarCrates")
    if obj is None:
        problems.append("no LibDataBroker object named EasyWarCrates")
    else:
        if obj.icon is None:
            problems.append("the data object has no icon, and Register refuses one without")
        # The tooltip is what Leatrix Plus was replacing, so it is the thing
        # worth proving still fills.
        # The route survives from the command loop above, so the empty-profile
        # branch has to be asked for rather than assumed.
        db.route = lua.eval("{}")
        db.crates = ns.Timers.New()
        attempt("OnTooltipShow with nothing timed", lambda: obj.OnTooltipShow(lua.globals().FAKETIP))
        lines = [STRIP.sub("", v) for v in dict(lua.globals().TIPLINES).values()]
        if not any("EasyWarCrates" in v for v in lines):
            problems.append(f"the tooltip did not name the addon: {lines}")
        if not any("no timers yet" in v for v in lines):
            problems.append(f"the tooltip did not say the profile is empty: {lines}")

        for pressed, want in (("LeftButton", "window"), ("RightButton", "settings")):
            lua.execute("CLICKED = {}")
            attempt(f"OnClick {pressed}", lambda b=pressed: obj.OnClick(None, b))
            got = list(dict(lua.globals().CLICKED).values())
            if got != [want]:
                problems.append(f"{pressed} on the minimap button did {got}, expected ['{want}']")

    # The setting and what LibDBIcon stores must not drift apart: the library
    # reads hide when it builds the button and its own Show and Hide never
    # write it back.
    for show in (False, True):
        attempt(f"SetMinimapShown({show})", lambda v=show: ns.SetMinimapShown(v))
        if bool(db.minimap) != show or bool(db.minimapIcon.hide) != (not show):
            problems.append(f"SetMinimapShown({show}) left minimap={db.minimap} and hide={db.minimapIcon.hide}")

    # Reports nobody can read any more were filtered at every read and never
    # removed, because Remote.Expire had no caller outside its own spec. A
    # window refresh is where it belongs: Settle promotes a landed crate to an
    # anchor first, so only what is truly past its life is dropped.
    print("a refresh drops the reports nothing can read any more")
    ns.remote = ns.Remote.New()
    live = lua.eval(
        "function(z, s, at) return { stage = 'falling', zoneID = z, shardID = s, at = at, from = 'Scout' } end"
    )
    ns.Remote.Note(ns.remote, live(2437, 7, now - 10), now)
    ns.Remote.Note(ns.remote, live(2405, 9, now - 10), now)
    if int(ns.Remote.Count(ns.remote, now)) != 2:
        problems.append("the two fresh reports were not held")

    # Both are falling, whose lifetime is 200s, so an hour on neither can say
    # anything -- and a falling report never becomes an anchor.
    attempt("a refresh an hour later", lambda: ns.Model.BuildRows(db.crates, db.route, now + 3600))
    left = sum(len(list(dict(ns.remote)[z])) for z in dict(ns.remote))
    if left != 0:
        problems.append(
            f"{left} unreadable report(s) still in the store after a refresh, so it only"
            " ever grows while the group lasts"
        )

    # And a landed crate is not dropped, it is kept as the anchor its drop time
    # makes it. That distinction is the reason Settle runs first.
    ns.remote = ns.Remote.New()
    ns.Remote.Note(
        ns.remote,
        lua.eval(
            "function(z, s, at) return { stage = 'ground', zoneID = z, shardID = s, at = at, from = 'Scout' } end"
        )(2437, 7, now - 10),
        now,
    )
    attempt("a refresh past a landed crate's life", lambda: ns.Model.BuildRows(db.crates, db.route, now + 300))
    kept = dict(ns.remote).get(2437)
    kept = dict(kept).get(7) if kept is not None else None
    if kept is None or str(kept.stage) != "anchor":
        problems.append(f"a landed crate was dropped instead of being kept as an anchor: {kept and str(kept.stage)}")
    ns.remote = ns.Remote.New()

    # The descent is read at the drop point, so the listing is per drop point,
    # and the only code that renders that is this command. Two spots: one pair
    # that agrees, and the corrupt pair from the real store, which has to say
    # it is handing the question back to the zone rather than average 8 and 45.
    print("airtime shows each drop point's own fall, and says when it cannot")
    db.descent = lua.eval("{}")
    seedDescent = lua.eval("""
        function(Airtime, store, zoneID, secs, x, y)
            return Airtime.NoteDescent(store, zoneID, secs, { pos = { x = x, y = y } })
        end
    """)
    for secs in (129, 129, 129):
        seedDescent(ns.Airtime, db.descent, 2437, secs, 0.469, 0.622)
    for secs in (8, 45):
        seedDescent(ns.Airtime, db.descent, 2437, secs, 0.601, 0.341)

    lua.execute("LINES = {}")
    attempt(
        "/ewc airtime with readings at two drop points", lambda: lua.globals().SlashCmdList["EASYWARCRATES"]("airtime")
    )
    body = [
        STRIP.sub("", lua.globals().LINES[i]).split("]", 1)[-1].strip()
        for i in range(1, len(list(lua.globals().LINES)) + 1)
    ]
    if not any("spot unknown" in v for v in body):
        problems.append(f"the zone figure is not labelled as the fallback: {body}")
    if not any(v.startswith("129s") and "46.9, 62.2" in v for v in body):
        problems.append(f"the agreeing drop point does not report its own fall: {body}")
    # Anchored on the verdict, not on the coordinates: with verbose on, the
    # numbered per-reading list carries the same coordinates further down.
    silent = next((v for v in body if "the zone answers here" in v), None)
    if not silent:
        problems.append(f"8 and 45 were treated as one fall: {body}")
    elif "60.1, 34.1" not in silent:
        problems.append(f"the wrong drop point was handed back to the zone: {silent!r}")
    db.descent = lua.eval("{}")

    # /ewc airtime closed with "the other leg is computed from its speed, not
    # learned" for as long as Airtime.Flight has existed. It was 145 readings
    # wrong, and UI/Model has been reading the measured figure for the second
    # column all along.
    print("airtime reports the leg it measures instead of denying it")
    db.flight = lua.eval("{}")
    seedFlight = lua.eval("""
        function(store, zoneID, secs, partial)
            store[zoneID] = store[zoneID] or {}
            local list = store[zoneID]
            list[#list + 1] = { secs = secs, partial = partial or nil }
        end
    """)
    for secs in (84, 85, 86):
        seedFlight(db.flight, 2437, secs, None)
    seedFlight(db.flight, 2437, 300, True)

    lua.execute("LINES = {}")
    attempt("/ewc airtime with a measured flight leg", lambda: lua.globals().SlashCmdList["EASYWARCRATES"]("airtime"))
    said = [STRIP.sub("", lua.globals().LINES[i]) for i in range(1, len(list(lua.globals().LINES)) + 1)]
    body = [v.split("]", 1)[-1].strip() for v in said]

    if any("computed from its speed" in v for v in body):
        problems.append("/ewc airtime still says the flight leg is not learned")
    if not any("spawn to parachute" in v for v in body):
        problems.append(f"/ewc airtime did not report the flight leg at all: {body}")
    # Scoped to the flight section: the descent block above prints a "ZA" line
    # too, and matching on the abbreviation alone picked that one up.
    head = next((i for i, v in enumerate(body) if "spawn to parachute" in v), None)
    leg = [v for v in body[head + 1 :] if v.startswith("ZA ")] if head is not None else []
    if not leg:
        problems.append(f"no flight line for the zone with readings: {body}")
    else:
        if "85s" not in leg[0]:
            problems.append(f"the flight figure is not the middle of 84/85/86: {leg[0]!r}")
        if "3 readings" not in leg[0]:
            problems.append(f"the flight line miscounts the readings: {leg[0]!r}")
        if "1 caught mid-air" not in leg[0]:
            problems.append(f"the mid-air reading is not reported as left out: {leg[0]!r}")

    # And with nothing measured anywhere, it has to say what it needs.
    db.flight = lua.eval("{}")
    lua.execute("LINES = {}")
    attempt("/ewc airtime with no flight readings", lambda: lua.globals().SlashCmdList["EASYWARCRATES"]("airtime"))
    body = [
        STRIP.sub("", lua.globals().LINES[i]).split("]", 1)[-1].strip()
        for i in range(1, len(list(lua.globals().LINES)) + 1)
    ]
    if not any("needs an announcer heard" in v for v in body):
        problems.append(f"an unmeasured flight leg did not say what it needs: {body}")

    # Zul'Aman held eight phase records of which one could answer, and the
    # seven that could not printed a cycle count each. A player read "27 cycles"
    # against the zone and took it for the addon having lost it. The usable
    # ones get a line; the aged-out ones get counted.
    print("phase lists what can answer and counts what cannot")
    # The real spread from a player's store: one inside the tolerance, seven
    # aged past it. Plus two refused for reasons that are not time passing,
    # which have to keep their own line because they are faults.
    ages = [3478, 30488, 176985, 435757, 528517, 532150, 534176, 601881]
    seed = lua.eval("""
        function(db, now, ages)
            db.phase = {}
            db.phase[2437] = {}
            for i = 1, #ages do
                db.phase[2437][1000 + i] = { ts = now - ages[i], source = "yell" }
            end
            -- A clock that disagrees, and a record past KEEP that no login has
            -- swept yet.
            db.phase[2437][2001] = { ts = now + 600, source = "yell" }
            db.phase[2437][2002] = { ts = now - (8 * 24 * 3600), source = "yell" }
        end
    """)
    seed(db, now, lua.table_from(ages))
    lua.execute("LINES = {}")
    attempt(
        "/ewc phase with one live record and seven aged out",
        lambda: lua.globals().SlashCmdList["EASYWARCRATES"]("phase"),
    )
    said = [STRIP.sub("", lua.globals().LINES[i]) for i in range(1, len(list(lua.globals().LINES)) + 1)]

    # Every line carries the addon prefix, so the test looks past it.
    body = [v.split("]", 1)[-1].strip() for v in said]
    perShard = [v for v in body if v.startswith("shard ")]
    collapsed = [v for v in body if "drifted too far to use" in v]
    if len(perShard) != 3:
        problems.append(
            f"/ewc phase printed {len(perShard)} per-shard lines, expected 3 -- the one"
            f" inside the drift tolerance plus the two refused for other reasons:"
            f" {perShard}"
        )
    else:
        for want in ("in the future", "too old to keep"):
            if not any(want in v for v in perShard):
                problems.append(
                    f"a record refused for {want!r} was collapsed into the age count,"
                    " where a fault reads as time passing"
                )
    if len(collapsed) != 1:
        problems.append(f"the aged-out records were not collapsed into one line: {body}")
    elif not collapsed[0].startswith("7 other shards"):
        problems.append(f"the collapsed line miscounts: {collapsed[0]!r}")
    db.phase = ns.Phase.New()

    # db.linger held nothing after eighteen claims. Two reasons stacked, and
    # both are in the path below rather than in any one function: the claim
    # time was reassigned on every sighting so the interval was a poll gap, and
    # a zone change clears the record the sum needs. Driven end to end here
    # because that is where it went wrong.
    print("looting a crate and flying on leaves a floor behind")
    db.linger = lua.eval("{}")
    lua.execute("""
        VIG = "Vignette-0-3299-2437-20393-0-00004F1A22"
        C_VignetteInfo = {
            GetVignettes = function() return { VIG } end,
            GetVignetteInfo = function(guid)
                return { vignetteID = 6067, name = "War Supply Crate",
                         atlasName = "VignetteLoot", onWorldMap = true,
                         onMinimap = true, objectGUID = VIG }
            end,
            GetVignettePosition = function() return { x = 0.5, y = 0.5 } end,
        }
    """)
    attempt("the claimed marker is first seen", ns.Scanner.OnVignettesUpdated)
    # Forty-two seconds of standing there, then the player leaves.
    lua.execute("NOW = NOW + 42")
    attempt("the claimed marker is still there 42s later", ns.Scanner.OnVignettesUpdated)
    attempt("the player leaves the zone", ns.Scanner.Reset)

    held = dict(db.linger).get(2437)
    if held is None:
        problems.append(
            "db.linger has nothing for Zul'Aman -- a claim was seen, held 42s, then"
            " abandoned, which is the whole of what this store is for"
        )
    else:
        rows = [dict(held[i]) for i in range(1, len(list(held)) + 1)]
        if len(rows) != 1:
            problems.append(f"db.linger holds {len(rows)} readings for one claim, expected 1")
        elif rows[0].get("secs") != 42:
            problems.append(
                f"the floor reads {rows[0].get('secs')}s, expected 42 -- the claim time is"
                " being moved forward on every sighting"
            )
        elif not rows[0].get("partial"):
            problems.append("the floor is not flagged partial, so it will skew the figure")
    lua.execute(
        "C_VignetteInfo = { GetVignettes = function() return {} end,"
        " GetVignetteInfo = function() end, GetVignettePosition = function() end }"
    )

    # The row for the zone the player is standing in exists only if the frame
    # code passes that zone down, and no spec can see whether it does: nothing
    # outside the game calls refresh(). So this watches the call itself.
    print("the window asks about the zone the player is standing in")
    lua.globals().NS = ns
    lua.execute("""
        SAW = {}
        REAL_BUILDROWS = NS.Model.BuildRows
        NS.Model.BuildRows = function(db, route, now, hereZone)
            SAW.called, SAW.zone = (SAW.called or 0) + 1, hereZone
            return REAL_BUILDROWS(db, route, now, hereZone)
        end
    """)
    attempt("RefreshWindow", ns.RefreshWindow)
    saw = dict(lua.globals().SAW)
    lua.execute("NS.Model.BuildRows = REAL_BUILDROWS")
    if not saw.get("called"):
        problems.append(
            "refresh() never reached BuildRows, so this proves nothing"
            " -- the window was not built by the commands above"
        )
    elif saw.get("zone") != 2437:
        problems.append(
            f"the window asked for rows with hereZone={saw.get('zone')!r}, expected 2437"
            " -- the zone the player is in gets no row and no shard"
        )

    # A name taught to Data/Zones.lua has to leave the unresolved list, which
    # nothing used to take it out of: six of ten entries on 2 Oct were names
    # this client could already read, all still listed as being dropped.
    print("a zone name this client has learned leaves the unresolved list")
    db.unknownZones = lua.eval("""{
        ["Leerensturm"] = { n = 3, first = 1, shards = {} },
        ["Nachtwald"]   = { n = 1, first = 1, shards = {} },
    }""")
    attempt("ForgetResolved", ns.Comm.ForgetResolved)
    left = sorted(dict(db.unknownZones).keys())
    if left != ["Nachtwald"]:
        problems.append(
            f"the unresolved list holds {left}, expected only ['Nachtwald'] -- Leerensturm is in ZONE_NAMES_FOREIGN"
        )

    # And the curly-apostrophe name, which is the same zone this client ships
    # and was being filed as foreign six times over.
    curly = "Zul" + chr(0x2019) + "Aman"
    db.unknownZones = lua.eval('{ ["' + curly + '"] = { n = 6, first = 1, shards = {} } }')
    attempt("ForgetResolved on the curly apostrophe", ns.Comm.ForgetResolved)
    if list(dict(db.unknownZones).keys()):
        problems.append("Zul'Aman spelled with U+2019 stayed on the unresolved list")
    db.unknownZones = lua.eval("{}")

    # The record of untracked vignettes is a budget, not a ceiling: 30 of 30 on
    # 2 Oct, raised to 60, full again the same evening on ordinary Midnight
    # content. So a newcomer displaces the oldest record that was never seen
    # twice, and anything that has repeated -- which is what this store exists
    # to catch -- is kept.
    # A crate lying on the ground writes the same line every two seconds, about
    # thirty a crate, and his log on 18 Oct reached forty minutes back and no
    # further because of it.
    print("a line that repeats is counted rather than written again")
    was_now = lua.globals().NOW
    db.log = lua.eval("{}")
    for _ in range(6):
        ns.Debug("crate falling in Zul'Aman shard 26055 -> duplicate")
    lua.execute("NOW = NOW + 12")
    for _ in range(6):
        ns.Debug("crate falling in Zul'Aman shard 26055 -> duplicate")
    ns.Debug("something else entirely")
    ns.Debug("crate falling in Zul'Aman shard 26055 -> duplicate")
    kept = [dict(db.log[i]) for i in range(1, len(list(db.log)) + 1)]
    if len(kept) != 3:
        problems.append(
            f"twelve identical lines and two others wrote {len(kept)} entries,"
            " expected 3 -- a flooded log cannot explain anything an hour old"
        )
    elif kept[0].get("n") != 12:
        problems.append(f"the repeated line is counted {kept[0].get('n')}, expected 12")
    elif kept[0].get("at") != was_now or kept[0].get("last") != was_now + 12:
        problems.append(
            f"the entry runs {kept[0].get('at')}..{kept[0].get('last')},"
            f" expected {was_now}..{was_now + 12} -- when it started and when"
            " it last happened are both needed, and in that order"
        )
    lua.execute(f"NOW = {was_now}")
    db.log = lua.eval("{}")

    # Collapsing a run is not enough on its own, because the run is broken up:
    # the sighting alternates with the broadcast that follows it. So the line
    # that floods is not written twice in the first place. 191 of the 400 lines
    # in his log on 18 Oct were this one, about crates already reported.
    print("a crate still lying where it was does not say so again")
    db.log = lua.eval("{}")
    spot = lua.eval("{ x = 0.328, y = 0.775 }")

    def sighted(zone, shard, stage, verdict):
        attempt(
            f"a {verdict} {stage} crate in {zone} shard {shard}",
            lambda: ns.OnCrateSighted(zone, shard, stage, spot, verdict),
        )

    def retold():
        # Counted in lines, not entries: a run of identical ones collapses to a
        # single entry, so entries alone would pass with the line written every
        # time. Only the count on it moves.
        return [
            (STRIP.sub("", str(db.log[i].text)), int(db.log[i].n or 1))
            for i in range(1, len(list(db.log)) + 1)
            if "timer left alone" in str(db.log[i].text)
        ]

    for _ in range(8):
        sighted(2437, 7771, "falling", "duplicate")
    for _ in range(4):
        sighted(2437, 7771, "ground", "duplicate")
    sighted(2395, 7772, "falling", "duplicate")
    said = retold()
    if sum(n for _, n in said) != 3:
        problems.append(
            f"the same crate sighted twelve times wrote"
            f" {sum(n for _, n in said)} lines about a timer left alone,"
            f" expected 3 -- two stages and another zone: {said}"
        )
    # The next crate is news, and nothing else in here says it arrived: the
    # line that does is the one being suppressed. Same stage as the sightings
    # above it on purpose -- that is the case the clearing is needed for.
    sighted(2437, 7771, "ground", "new")
    sighted(2437, 7771, "ground", "duplicate")
    if sum(n for _, n in retold()) != 4:
        problems.append(f"a fresh crate in the zone did not get a line of its own: {retold()}")
    db.log = lua.eval("{}")

    # The store for unknown announcer names was fed from every line heard in a
    # crate zone, so it filled with quest givers: 40 of 40 on 18 Oct, Arator 80
    # times, not one of them announcing a crate. Now a speaker has to have
    # spoken near a cycle's start, which is what an announcer does.
    print("a speaker is kept only when a cycle started around them")
    db.unknownSpeakers = lua.eval("{}")
    attempt(
        "an unknown NPC speaking in a crate zone",
        lambda: ns.Scanner.OnAnnouncement("The Void gathers in great strength.", "Arator", "Creature-0-1-2-3-4-5"),
    )
    if list(dict(db.unknownSpeakers).keys()):
        problems.append("a speaker reached disk before any cycle judged them")
    cur = lua.globals().NOW
    kept = ns.Scanner.PromoteSpeakers(2437, cur - ns.Scanner.ANNOUNCER_LEAD - 60)
    if kept != 0 or list(dict(db.unknownSpeakers).keys()):
        problems.append("a line four minutes from the cycle's start was kept as a candidate")
    attempt(
        "the same NPC speaking again",
        lambda: ns.Scanner.OnAnnouncement("The Void gathers in great strength.", "Arator", "Creature-0-1-2-3-4-5"),
    )
    kept = ns.Scanner.PromoteSpeakers(2437, lua.globals().NOW - 30)
    held = dict(db.unknownSpeakers)
    if kept != 1 or "Arator" not in held:
        problems.append(f"a speaker 30s from the cycle's start was not kept: {list(held)}")
    elif dict(held["Arator"]).get("lead") != 30:
        problems.append(
            f"the lead reads {dict(held['Arator']).get('lead')}, expected 30"
            " -- without it an announcer cannot be told from a quest giver"
        )
    if ns.Scanner.StrangersHeard() < 2:
        problems.append(
            "the count of lines heard is not kept, so /ewc yells cannot tell"
            " 'nobody spoke' from 'nobody spoke near a cycle'"
        )
    # And the leavings of the rule that kept everything, which fill the cap and
    # would keep the name this is for out of it.
    db.unknownSpeakers["Zul'jarra"] = lua.eval("{ n = 64, first = 1, last = 2, zoneID = 2437, text = 'de murlocs' }")
    dropped = ns.Scanner.ForgetUnjudgedSpeakers(db.unknownSpeakers)
    left = sorted(dict(db.unknownSpeakers).keys())
    if dropped != 1 or left != ["Arator"]:
        problems.append(
            f"clearing what the old rule collected dropped {dropped} and left {left}, expected 1 and ['Arator']"
        )
    db.unknownSpeakers = lua.eval("{}")

    print("a new vignette id displaces the cheapest record, never a repeat")
    pick = ns.Scanner.WeakestStranger
    cases = [
        ("the oldest of those never seen twice", {7: (1, 500), 8: (1, 300), 9: (5, 100)}, 8),
        ("age only decides among equals, so a repeat outranks an older single", {7: (2, 100), 8: (1, 900)}, 8),
        ("nothing cheap left, so the newcomer waits rather than costing a repeat", {7: (2, 100), 8: (9, 200)}, None),
        ("an empty store has nothing to spend", {}, None),
    ]
    for label, held, want in cases:
        table = lua.eval("{}")
        for key, (n, last) in held.items():
            table[key] = lua.eval(f"{{ n = {n}, last = {last}, first = {last}, zones = {{}} }}")
        got = pick(table)
        got = int(got) if got is not None else None
        if got != want:
            problems.append(f"WeakestStranger: {label} -> chose {got}, expected {want}")

    # Both research stores ran full and said nothing: 30 of 30 vignette ids and
    # 12 of 12 speaker names on 2 Oct, every later find refused in silence.
    # Driven at the cap and one below it, because a notice that cannot be absent
    # proves as little as one that cannot appear.
    print("a research store that has run full says so")
    seed = lua.eval("""
        function(db, strangers, speakers)
            db.strangers, db.unknownSpeakers = {}, {}
            for i = 1, strangers do
                db.strangers[900000 + i] = { n = 1, first = 1, zones = {} }
            end
            for i = 1, speakers do
                db.unknownSpeakers["Speaker " .. i] = { n = 1, first = 1, zoneID = 2437 }
            end
        end
    """)
    for cmd, cap_field, full in (
        ("scan seen", "STRANGER_IDS", True),
        ("scan seen", "STRANGER_IDS", False),
        ("yells", "UNKNOWN_SPEAKERS", True),
        ("yells", "UNKNOWN_SPEAKERS", False),
    ):
        cap = int(ns.Scanner[cap_field])
        n = cap if full else cap - 1
        seed(db, n if cap_field == "STRANGER_IDS" else 1, n if cap_field == "UNKNOWN_SPEAKERS" else 1)
        lua.execute("LINES = {}")
        attempt(f"/ewc {cmd} with {n} of {cap}", lambda c=cmd: lua.globals().SlashCmdList["EASYWARCRATES"](c))
        lines = [STRIP.sub("", lua.globals().LINES[i]) for i in range(1, len(list(lua.globals().LINES)) + 1)]
        said = any("that is the cap" in line for line in lines)
        if said != full:
            problems.append(f"/ewc {cmd} with {n} of {cap}: cap notice {'missing' if full else 'printed anyway'}")
    db.strangers, db.unknownSpeakers = lua.eval("{}"), lua.eval("{}")

    print()
    if problems:
        for p in problems:
            print("  PROBLEM  " + p)
        return 1
    print(f"  clean: {len(toc)} files loaded, {len(run) + 2} commands run, nothing broke")
    return 0


if __name__ == "__main__":
    sys.exit(main())
