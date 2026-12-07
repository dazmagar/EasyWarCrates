# War crates: what the client gives an addon

Retail Midnight, interface 120107 (12.1.7). Figures are from the addon's own log unless a source is named.

## Vignettes

A crate's life is four vignette ids, read in `Data/Vignettes.lua`:

| id | stage |
| --- | --- |
| 3689 | transport in flight, carrying the crate; its position moves, which is what prediction fits |
| 2967 | crate falling under its parachute |
| 6066 | crate on the ground, lootable |
| 6067, 6068 | claimed |

The client draws only your own faction's claimed marker, so either claimed id means your side took it, and no marker means the other side did. Read the faction from the player, never from the id.

## Announcers

An NPC in the zone says a line when a cycle starts (`CHAT_MSG_MONSTER_SAY` or `_YELL`). The event carries no speaker GUID, only the text and the name, and both are localized. `Data/Announcers.lua` holds the names and phrases.

## Shards

Before 12.1.7 the fifth field of a creature or game-object GUID identified the copy of the zone and was stable (31, 4412, 25533). Since 12.1.7 the server and spawn fields are obfuscated per object and per session: one Voidstorm crate read 10794218, 12791361 and 13124108 within a minute on 5 Dec 2026. Blizzard's 12.1.7 addon notes, quoted in AllTheThings issue #2817, say the same. Nothing in the client identifies the copy any more, so every zone keeps one timer (`Shard.ZONE`).

## Secret values

Some values handed to addons are secret: unit names, GUIDs, some numbers. Indexing, concatenating or comparing one throws. String work on them is wrapped in `pcall`.

## Timings

The cycle defaults to 1100 seconds per zone until measured. Slayer's Rise, 6 Dec 2026: 29 measured gaps, mean 1088 s, range 1035-1125. The fall under the parachute takes about 129 s in Slayer's Rise and about 87 s in Harandar and Voidstorm.
