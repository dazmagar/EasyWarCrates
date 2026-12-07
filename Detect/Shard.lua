local ADDON, ns = ...

-- Which copy of a zone a GUID belongs to: since retail 12.1.7, always Shard.ZONE.
-- 12.1.7 scrambles the zone UID in field five per object (one Voidstorm crate
-- read 10794218, 12791361, 13124108 on 5 Dec), so the zone-and-shard keying
-- elsewhere now runs on one shard per zone, as RCT 14.6.0 does.

local Shard = {}
ns.Shard = Shard

-- A number, because remote reports and saved tables have always keyed by one.
Shard.ZONE = 1

local GUID_HEAD = "^([^-]*)-([^-]*)-([^-]*)-([^-]*)-([^-]*)"

-- Returns Shard.ZONE and the instance id, or nil, nil when the GUID is not
-- one. Never throws: type() is the only test allowed outside the pcall.
function Shard.FromGUID(guid)
    if type(guid) ~= "string" then return nil, nil end
    local ok, kind, instance = pcall(function()
        local k, _, _, inst = string.match(guid, GUID_HEAD)
        return k, tonumber(inst)
    end)
    if not ok or not kind then return nil, nil end
    return Shard.ZONE, instance
end

-- A vignette GUID is the game's own handle on a vignette on this client's
-- map, so any readable one is in the zone being looked at.
function Shard.FromVignetteGUID(guid)
    if type(guid) ~= "string" then return nil end
    local ok, empty = pcall(function() return guid == "" end)
    if not ok or empty then return nil end
    return Shard.ZONE
end

-- Safe for a debug print: tostring on a secret string can itself throw.
function Shard.Label(guid)
    local ok, s = pcall(tostring, guid)
    return ok and s or "<unreadable guid>"
end

-- Collapses a store keyed zone THEN shard to one entry per zone. Saved timers
-- and phases are filed under pre-12.1.7 shards and the scrambled numbers read
-- since, and none of them is found under Shard.ZONE. Keeps the latest crate,
-- and of that crate's sightings the best anchored: one crate read on 5 Dec as
-- a yell, a midfall and a ground sighting, and the midfall is the latest.
-- Returns how many were dropped.
local function rank(entry)
    local precision = ns.Timers and ns.Timers.PRECISION
    return precision and precision[entry.source] or 0
end

function Shard.Collapse(store)
    if type(store) ~= "table" then return 0 end
    local sameCrate = ns.Timers and ns.Timers.SAME_CRATE or 300
    local dropped = 0
    for zoneID, shards in pairs(store) do
        if type(shards) == "table" then
            local latest
            for _, entry in pairs(shards) do
                if type(entry) == "table" and tonumber(entry.ts)
                    and (not latest or entry.ts > latest) then
                    latest = entry.ts
                end
            end
            local best
            for _, entry in pairs(shards) do
                if type(entry) == "table" and tonumber(entry.ts) and entry.ts >= (latest or 0) - sameCrate
                    and (not best or rank(entry) > rank(best)
                         or (rank(entry) == rank(best) and entry.ts > best.ts)) then
                    best = entry
                end
            end
            local n = 0
            for _ in pairs(shards) do n = n + 1 end
            if best then
                store[zoneID] = { [Shard.ZONE] = best }
                dropped = dropped + n - 1
            else
                store[zoneID] = nil
                dropped = dropped + n
            end
        end
    end
    return dropped
end
