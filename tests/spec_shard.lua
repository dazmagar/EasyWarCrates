local ns, t = ...
local Shard = ns.Shard

-- Creature-0-<server>-<instance>-<zone uid>-<npc>-<spawn>. Since 12.1.7 the
-- zone uid is scrambled per object, so whatever sits in it means nothing.
local REAL = "Creature-0-3299-2444-128-231088-00003AB2C1"

t.test("a creature GUID gives the one shard there is, and its instance", function()
    local shard, instance = Shard.FromGUID(REAL)
    t.eq(shard, Shard.ZONE)
    t.eq(instance, 2444, "field four is the instance")
end)

-- Voidstorm, 5 Dec: 10794218 announced, 12791361 falling, 13124108 on the
-- ground, one crate. Read as shards, that was three re-shards in a minute.
t.test("scrambled zone fields from one crate all land on the same shard", function()
    t.eq(Shard.FromGUID("Creature-0-3299-2444-10794218-231088-0000"), Shard.ZONE)
    t.eq(Shard.FromGUID("Vignette-0-3299-2444-12791361-0-0000"), Shard.ZONE)
    t.eq(Shard.FromGUID("Vignette-0-3299-2444-13124108-0-0000"), Shard.ZONE)
end)

t.test("a GUID without the five-field head is still refused", function()
    t.eq(Shard.FromGUID("Player-3299-0A1B2C3D"), nil)
end)

t.test("junk is refused without throwing", function()
    t.eq(Shard.FromGUID(nil), nil)
    t.eq(Shard.FromGUID(12345), nil)
    t.eq(Shard.FromGUID({}), nil)
    t.eq(Shard.FromGUID(""), nil)
    t.eq(Shard.FromGUID("nonsense"), nil)
    t.eq(Shard.FromVignetteGUID(nil), nil)
    t.eq(Shard.FromVignetteGUID(""), nil)
end)

-- Midnight hands back strings that throw on any operation while tainted. The
-- addon has to fail quiet: RCT shipped this as a Lua error spamming in
-- populated zones.
t.test("a string that throws when touched fails quietly", function()
    local secret = setmetatable({}, {
        __index = function() error("secret string value") end,
        __concat = function() error("secret string value") end,
        __tostring = function() error("secret string value") end,
    })
    t.eq(Shard.FromGUID(secret), nil)
    t.eq(Shard.FromVignetteGUID(secret), nil)
    t.eq(Shard.Label(secret), "<unreadable guid>", "even the debug label must not throw")
end)

t.test("Label round-trips a normal GUID", function()
    t.eq(Shard.Label(REAL), REAL)
end)

t.test("any readable vignette GUID is the zone's shard", function()
    t.eq(Shard.FromVignetteGUID("Vignette-999"), Shard.ZONE)
    t.eq(Shard.FromVignetteGUID(REAL), Shard.ZONE)
end)

-- What a profile from before the patch holds: Zul'Aman under two real shards,
-- Eversong under the scrambled numbers read since.
t.test("collapsing keeps each zone's latest entry under the one shard", function()
    local store = {
        [2437] = { [31] = { ts = 100, source = "flying" }, [4412] = { ts = 1200, source = "ground" } },
        [2395] = { [5447617] = { ts = 50 }, [6599726] = { ts = 60 } },
    }
    t.eq(Shard.Collapse(store), 2, "one dropped in each zone")
    t.eq(store[2437][Shard.ZONE].ts, 1200, "a cycle later, the newer crate wins whatever its source")
    t.eq(store[2437][31], nil)
    t.eq(store[2395][Shard.ZONE].ts, 60)
end)

-- Voidstorm, 5 Dec: one crate filed three times. The midfall is the latest
-- and the least trustworthy, late by however long the fall had run.
t.test("of one crate's sightings, the best anchored is kept", function()
    local store = { [2405] = {
        [10794218] = { ts = 1000, source = "yell" },
        [12791361] = { ts = 1090, source = "midfall" },
        [13124108] = { ts = 1150, source = "ground" },
    } }
    Shard.Collapse(store)
    t.eq(store[2405][Shard.ZONE].source, "yell")
    t.eq(store[2405][Shard.ZONE].ts, 1000)
end)

t.test("a later crate beats a better-anchored older one", function()
    local store = { [2405] = {
        [7] = { ts = 1000, source = "yell" },
        [8] = { ts = 2100, source = "ground" },
    } }
    Shard.Collapse(store)
    t.eq(store[2405][Shard.ZONE].ts, 2100, "a cycle later is a different crate")
end)

t.test("collapsing twice changes nothing", function()
    local store = { [2437] = { [31] = { ts = 100 }, [44] = { ts = 200 } } }
    Shard.Collapse(store)
    t.eq(Shard.Collapse(store), 0)
    t.eq(store[2437][Shard.ZONE].ts, 200)
end)

t.test("a zone with nothing dated in it goes", function()
    local store = { [2437] = { [31] = { note = "no ts" } } }
    t.eq(Shard.Collapse(store), 1)
    t.eq(store[2437], nil)
    t.eq(Shard.Collapse(nil), 0)
end)
