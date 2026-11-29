<div align="center">

# 📖 NH Utilities: The Missing Questbook 📖

### *Because "figure it out yourself" is not documentation.*

**14 quests · 0 rewards · 0 mercy**

An unofficial, optional questbook add-on for **GregTech: New Horizons 2.9.2**
covering the items from [NH Utilities](https://github.com/Keriils/NH-Utilities).

</div>

> [!CAUTION]
> **NH Utilities negates GT: New Horizons' gated progression altogether.** Install it and you are no longer
> playing the pack as designed.
>
> **Do not ask the official GTNH developers for support** with this mod or these quests. It is not theirs, and
> it is not their problem. Quest add-on bugs go to [this repository's issues](https://github.com/robzombie91/gtnh-nhu-quests/issues);
> mod bugs go to [NH Utilities](https://github.com/Keriils/NH-Utilities/issues).

---

## 🤔 What is this?

NH Utilities hands you a bag of powerful toys and then wanders off without a word. No quests. No hints.
Just you, NEI, and a growing sense of unease.

This add-on puts quests **inside the official chapters**, right where each item starts to make sense.
No new tab to ignore. No official files touched. No mod included (go get it yourself, you can manage).

## 🎁 What you get

| Stage | Quest | In which we discuss... |
|---|---|---|
| 🌱 Beginnings | **Before You Begin** | What the mod changed without asking |
| 🪨 Stone Age | **Rings of Appetite** | Jewellery with a food obsession |
| ♨️ Steam | **A Bigger Lunch** | A double chest of snacks in your pocket |
| ⚡ LV | **Bottled Time** | Cheating, but in a bottle |
| 🔥 MV | **Blast Furnace, but Magic** | Your EBF, now with wizardry |
| 🪄 Thaumcraft | **Sticky Wizardry** | Duct tape. From a wand. |
| 💎 EV | **Warp Insurance** | Protection from your reading habits |
| 💎 EV | **Maintenance? Never Heard of It** | Skipping ahead *several* tiers |
| 💎 EV | **Egg-Powered Industry** | Plugging dragon eggs into the grid |
| 📡 EV | **Look Ma, No Cables** | Regretting every cable you ever laid |
| 📡 EV | **Amps From Thin Air** | One amp was never enough |
| ☢️ IV | **Spicy Sticks** | Reactor fuel, now with extra magic |
| 🍱 AE2 | **Catering by Wireless** | Room service for your lunch box |
| ♾️ UMV | **Bottled Forever** | For the truly impatient |

**Recipes are not included.** NEI exists. You two should talk.

> [!WARNING]
> **Some of these items are serious shortcuts.** The Time Vial and the maintenance hatch will happily
> shred the pack's pacing. Their quests tell you how to turn them off. What you do next is between you
> and your conscience.

## 🚀 Install (even a Steam Age player can do this)

**1.** Grab `nhu-quests-<version>.zip` from [Releases](https://github.com/robzombie91/gtnh-nhu-quests/releases)
(or build it with `python3 build.py`, you show-off).

> [!IMPORTANT]
> This is an **early pre-release**. Read the Honesty corner below before pointing it at a world you love.

**2.** Unzip it anywhere. No folder archaeology required.

**3.** With the game closed:

```bash
python3 nhu-quests/nhu_quests.py auto        # Linux / macOS
```
```powershell
py nhu-quests\nhu_quests.py auto             # Windows
```

The script finds your Prism Launcher GTNH instances and asks which one you mean. It will not guess.
We have all seen what guessing does to a base.

**4.** In each existing world, run `/bq_admin default load`.

Back up your world first. Yes, really. This is GregTech; you have suffered enough already.

### 🤖 Too lazy to run a script? Good news.

Unzip into the instance's `.minecraft` folder, and Prism Launcher can run it for you. **Edit instance → Settings → Custom commands → Pre-launch command:**

```bash
python3 "$INST_MC_DIR/nhu-quests/nhu_quests.py" auto
```

| Command | Effect |
|---|---|
| `auto` | Mod installed? Quests appear. Mod gone? Quests gone. |
| `add` | Adds or updates the quests (refuses if the mod is missing) |
| `remove` | Takes them away again. No hard feelings. |
| `status` | Tells you what is going on |
| `list` | Shows your GTNH instances and which have the mod |

The script only touches files it created, and refuses to delete any you have edited.
Needs **Python 3.8+**.

> [!NOTE]
> **Seeing placeholder items after disabling the mod?** Your world keeps its own copy of the questbook.
> Run `/bq_admin default load` and they will leave you alone.

## 🛠️ For tinkerers

```bash
python3 build.py                        # build dist/nhu-quests-<version>.zip
python3 build.py --allocate             # register IDs for new quests
python3 -m unittest discover -s tests   # prove you did not break it
```

| Path | Contents |
|---|---|
| `quests/addon.json` | Quest text, items, requirements, positions, version |
| `quests/id_registry.json` | Quest IDs. **Permanent. Do not touch.** Progress depends on them. |
| `quests/chapters.json` | Official chapter folder names |
| `quests/machine_ids.json`, `item_registry.txt` | Items checked against |
| `package/` | The player script and instructions |

The build cannot check positions, lines or requirements against the official questbook, because that
questbook is not in this repository. If you add or move a quest, look at it in game.

## 🧪 Honesty corner (the one part with no jokes)

Version **0.3.4**, tested only against **NH Utilities 1.7.0**.

- **Confirmed in game:** placement and earlier quest versions were approved; removing the quest files and
  then running a default load is how they are cleared from existing worlds.
- **Not yet confirmed in game:** the final EV requirements, later-tier item behaviour and item metadata,
  the packaged script in a launcher, instance detection outside Linux, and anything on Windows.
- Item behaviour and tier placement come from reading the mod's source. Later-tier placement is an estimate.
- Positions and requirements were checked against the official fixed 2.9.2 questbook.

---

## 📜 Licence

[MIT](LICENSE) for this project's own files. NH Utilities and GT: New Horizons belong to their authors and keep
their own licences.

<div align="center">

*Unofficial. Not affiliated with GT: New Horizons or the NH Utilities authors.*

**Now go automate something.**

</div>
