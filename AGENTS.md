# Working on EasyWarCrates

Instructions for agents and developers. Players read `README.md`; what the game client does is in `docs/CLIENT.md`, and `CONTRIBUTING.md` covers what the test suite can and cannot see.

## Layout

The repository root is the addon folder: `EasyWarCrates.toc` sits there and packaging adds the `EasyWarCrates/` folder. `EasyWarCrates.toc` is the one list of addon files: `scripts/deploy.py` and `scripts/package.py` copy exactly what it lists, so a new file only needs adding there. Its order matters: everything down to `UI/Manage.lua` loads under a plain Lua interpreter and is tested; the files below it create frames at load and are only parsed.

| Folder | Role |
| --- | --- |
| `Data/` | Zones, drop points, vignette ids, announcer names and phrases, locale strings. |
| `Detect/` | Reading the client: vignette scanner, transport heading, drop-point prediction, `Shard.lua`. |
| `Track/` | Timers, learned intervals and airtimes, route, phase memory, remote reports from the group. |
| `Core/` | Init, events and saved-variable migration (`Main.lua`), addon messages (`Comm.lua`), `/ewc` commands. |
| `UI/` | `Model.lua` builds the rows and is tested; `Window.lua`, minimap, data panel and settings draw them. |
| `Libs/` | Vendored LibStub, CallbackHandler, LibDataBroker, LibDBIcon. Not ours: never edit or lint. |
| `tests/` | `run.py` runs `spec_*.lua` under lupa, then a syntax pass and `lint.py`. |
| `scripts/` | Deploy, package, changelog check, `luacheck.py`, `firstrun.py` (whole addon on a stub client), `loglens.py`, logo. |
| `docs/` | What the client does, as measured. |
| `assets/` | Screenshots and logo for the CurseForge and Wago pages; not packaged. |

## Checks

Python venv in `.venv` with `requirements-dev.txt`. All of these must pass before a commit; `.github/workflows/check.yml` runs the same on every push:

```powershell
.venv\Scripts\python.exe -m ruff check scripts
.venv\Scripts\python.exe -m ruff format --check scripts
.venv\Scripts\python.exe scripts/luacheck.py
.venv\Scripts\python.exe tests/run.py
.venv\Scripts\python.exe scripts/firstrun.py
.venv\Scripts\python.exe scripts/package.py
```

Before a release also `scripts/changelog.py --check`, which validates the top `CHANGELOG.md` header against the `.toc` version.

Install into the game with `scripts/deploy.py`. The AddOns path comes from `EWC_ADDONS` or `scripts/deploy.local` (gitignored; copy `scripts/deploy.local.example`). A new file in the `.toc` needs a full client restart; changes to loaded Lua need only `/reload`.

Prove a new check can fail: break the code it guards once and watch it go red.

## Testing in game

Green specs do not prove client behavior. The addon keeps its own log in `EasyWarCratesDB.log`; `/ewc chatter` also prints it to chat. SavedVariables are written only on `/reload` or logout, so ask for one before reading them. `scripts/loglens.py errors|chat|data` reads the log, BugGrabber's errors and the chat log from disk; nothing needs pasting. In game, `/ewc scan`, `/ewc comm`, `/ewc phase` and `/ewc yells` explain most surprises.

Do not report a mechanism as working until the log shows it happening in game. An exit code or a green stub is not that evidence.

## Constraints that will bite

- Since retail 12.1.7 the server and spawn fields of creature and game-object GUIDs are scrambled per object, so no shard can be read. Every zone keeps one timer under `Shard.ZONE`; do not reintroduce per-shard keying or compare GUID fields across reads or clients.
- Many values the client hands an addon can be secret: unit names, GUIDs, some numbers. Indexing, concatenating or comparing one throws. Wrap string work on them in `pcall`, as `Detect/Shard.lua` and `Core/Comm.lua` do.
- The announcer's chat event carries no GUID. The zone the player is in is the only context it has.
- Only current-expansion crate zones are tracked (`Data/Zones.lua`).
- Other crate addons are read for their wire format only. RCT is "All Rights Reserved": describe what it does, never copy its code.
- The game runs a Lua 5.1 dialect and the tests run Lua 5.5: `goto` and other post-5.1 syntax pass here and fail in the client.
- Blizzard's UI source is Gethe/wow-ui-source, cloned next to this repository as `../wow-ui-source`. Check APIs and events there, and diff two builds to see what a patch changed.

## Conventions

- ASCII hyphen only: no em or en dashes anywhere.
- Comments only for what the code cannot say; one or two lines.
- `CHANGELOG.md` is the release note shown on CurseForge, Wago and GitHub, used verbatim. Write it for players, not as a commit log.
- Saved variables: `EasyWarCratesDB` per account, defaults in `applyDefaults` (`Core/Main.lua`). When a key changes meaning, convert old data on `ADDON_LOADED` there, as `Shard.Collapse` does.

## Releases

A release is an annotated tag pushed to GitHub (`git tag -a v0.4.0 -m "..."`); `.github/workflows/release.yml` runs the BigWigs packager. It uploads only to sites whose id is in the `.toc` (`X-Curse-Project-ID`, `X-Wago-ID`) and needs the `CF_API_KEY` and `WAGO_API_TOKEN` repository secrets. `.pkgmeta` lists what stays out of the package; `scripts/package.py` builds the same zip locally and refuses anything that should not ship.

Never push, tag or release without the owner's explicit go-ahead.
