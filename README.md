# NH Utilities quests for GT: New Horizons

Unofficial, optional quests for the items added by [NH Utilities](https://github.com/Keriils/NH-Utilities),
placed inside the official GTNH 2.9.2 questbook chapters where each item becomes useful. 14 quests, no rewards,
no official files changed. The mod is not included. Private project.

## Players
Get `dist/nhu-quests-<version>.zip` and follow `package/README.txt` (also inside the zip).

## Development
    python3 build.py                  # writes dist/nhu-quests-<version>.zip
    python3 build.py --allocate       # after adding a new quest slug
    python3 -m unittest discover -s tests

| Path | Contents |
|---|---|
| `quests/addon.json` | Quest text, items, requirements, positions; bump `version` for each release |
| `quests/id_registry.json` | Permanent quest IDs |
| `quests/chapters.json` | Official chapter folder names |
| `quests/machine_ids.json`, `item_registry.txt` | Items checked against |
| `package/` | Player script and instructions |

This repository does not carry the official questbook, so it cannot check that requirements still exist,
that positions are free, or that lines are clear. Positions and requirements were checked against the official
fixed 2.9.2 questbook when version 0.3.2 was made. Recheck new or moved quests in game.

## Status (version 0.3.2)
- In game (tester): placement and earlier quest versions approved; hiding by removing the files works, with a
  `/bq_admin default load` needed in existing worlds.
- Not confirmed in game: the final EV requirements, the later-tier item behaviour and metadata, the packaged
  script in a launcher, and Windows.
- Item behaviour and tier placement come from reading the NH Utilities 1.7.0 source; later-tier placement is an
  estimate. Tested only with NH Utilities 1.7.0.
