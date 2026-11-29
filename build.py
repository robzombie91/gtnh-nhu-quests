#!/usr/bin/env python3
"""Build the player package from quests/: dist/nhu-quests-<version>.zip. Standard library only.

    python3 build.py [--allocate]     --allocate registers IDs for new quest slugs
Quest IDs in quests/id_registry.json are permanent: never edit or reuse them (progress is stored by ID).
"""
import argparse, base64, hashlib, json, re, sys, uuid, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PREFIX = "§d§l"

class Invalid(Exception): pass

def read(name): return json.loads((ROOT / "quests" / name).read_text(encoding="utf-8"))
def dump(obj): return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
def b64(i): return base64.urlsafe_b64encode(uuid.UUID(int=i).bytes).decode()
def id_int(text): return uuid.UUID(bytes=base64.urlsafe_b64decode(text)).int
def indexed(entries): return {f"{n}:10": e for n, e in enumerate(entries)}
def stack(iid, damage=0, count=1): return {"Count:3": count, "Damage:2": damage, "OreDict:8": "", "id:8": iid}

def high_low(i):
    signed = lambda v: v - (1 << 64) if v >= 1 << 63 else v
    return {"questIDHigh:4": signed(i >> 64), "questIDLow:4": signed(i & ((1 << 64) - 1))}

def properties(q):
    return {
        "autoClaim:1": 0, "completion_animation:8": "default", "completion_particle:8": "default",
        "confetti_icon:10": stack("minecraft:stick", 0, 0), "countAsQuest:1": 1,
        "desc:8": "\n\n".join(q["desc"]), "globalShare:1": 1, "icon:10": stack(*q["icon"]),
        "isGlobal:1": 0, "isMain:1": int(q["main"]), "isSilent:1": 0, "lockedProgress:1": 0,
        "name:8": PREFIX + q["name"],
        "notification_duration:5": -1.0, "notification_effect:3": -1, "notification_fade_in:5": -1.0,
        "notification_fade_out:5": -1.0, "notification_icon_offset_y:3": -2147483648,
        "notification_icon_scale:5": -1.0, "notification_pos_x:3": -2147483648,
        "notification_pos_y:3": -2147483648, "notification_show_icon:8": "default",
        "notification_style:8": "default", "notification_subtitle:8": "",
        "notification_subtitle_scale:5": -1.0, "notification_title:8": "",
        "notification_title_scale:5": -1.0, "particle_count:3": -1, "partySingleReward:1": 0,
        "questLogic:8": "AND", "repeatTime:3": -1, "repeat_relative:1": 1, "simultaneous:1": 0,
        "snd_complete:8": "random.levelup", "snd_update:8": "random.levelup", "taskLogic:8": "AND",
        "visibility:8": "NORMAL"}

def task(t):
    if t is None: return {"index:3": 0, "taskID:8": "bq_standard:checkbox"}
    return {"autoConsume:1": 0, "consume:1": 0, "groupDetect:1": 0, "ignoreNBT:1": 1, "index:3": 0,
            "partialMatch:1": 1, "requireOnlyOneItem:1": int(t.get("any_one", False)),
            "requiredItems:9": indexed([stack(*i) for i in t["items"]]), "taskID:8": "bq_standard:retrieval"}

def build(addon=None, registry=None, allocate=False):
    """Return ({path under DefaultQuests: bytes}, manifest)."""
    addon = addon or read("addon.json"); registry = registry or read("id_registry.json")
    chapters = read("chapters.json"); machines = read("machine_ids.json")
    items = set((ROOT / "quests/item_registry.txt").read_text().split())
    retired = registry.get("retired", {}); files, used = {}, {id_int(i) for i in retired.values()}
    slugs = [q["slug"] for q in addon["quests"]]
    if len(slugs) != len(set(slugs)): raise Invalid("duplicate slug")
    for q in addon["quests"]:
        s = q["slug"]
        if s in retired: raise Invalid(f"{s} is retired")
        if s not in registry["ids"]:
            if not allocate: raise Invalid(f"{s} has no registered id (use --allocate)")
            registry["ids"][s] = b64(uuid.uuid5(uuid.UUID(registry["namespace"]), s).int)
        i = id_int(registry["ids"][s])
        if i in used: raise Invalid(f"{s}: id already used")
        used.add(i)
        if q["chapter"] not in chapters: raise Invalid(f"{s}: unknown chapter")
        for item in [q["icon"]] + (q["task"]["items"] if q["task"] else []):
            if item[0] not in items: raise Invalid(f"{s}: unregistered item {item[0]}")
            if item[0] in machines and item[1] not in machines[item[0]]: raise Invalid(f"{s}: unverified metadata {item[0]}:{item[1]}")
        if not q["requires"] or any(set(r) - {"line"} != {"original", "name"} for r in q["requires"]):
            raise Invalid(f"{s}: requirements must name official quests")
        text = " ".join(q["desc"])
        if any(text.count(f"[{t}]") != text.count(f"[/{t}]") for t in ("note", "warn")): raise Invalid(f"{s}: unbalanced tag")
        pre = [dict(high_low(id_int(r["original"])), **({"type:1": 1} if r.get("line") == "implicit" else {})) for r in q["requires"]]
        size = 48 if q["main"] else 24
        body = {"preRequisites:9": indexed(pre), "rewards:9": {}, "tasks:9": indexed([task(q["task"])]),
                "properties:10": {"betterquesting:10": properties(q)}, **high_low(i)}
        entry = {**high_low(i), "sizeX:3": size, "sizeY:3": size, "x:3": q["x"], "y:3": q["y"]}
        name = f"{re.sub(r'[^a-zA-Z0-9]', '', q['name'])[:16]}-{b64(i)}.json"
        for kind, data in (("Quests", body), ("QuestLines", entry)):
            files[f"{kind}/{chapters[q['chapter']]}/{name}"] = dump(data).encode("utf-8")
    manifest = {"addon": "nhu", "version": addon["version"],
                "files": {p: hashlib.sha256(b).hexdigest() for p, b in sorted(files.items())}}
    return files, manifest

def package(dest=None, built=None):
    """One zip; fixed timestamps so the same input gives the same bytes."""
    files, manifest = built or build()
    dest = Path(dest or ROOT / f"dist/nhu-quests-{manifest['version']}.zip"); dest.parent.mkdir(parents=True, exist_ok=True)
    entries = {f.name: f.read_bytes() for f in (ROOT / "package").iterdir() if f.is_file()}
    entries["manifest.json"] = dump(manifest).encode()
    entries.update({"DefaultQuests/" + p: b for p, b in files.items()})
    with zipfile.ZipFile(dest, "w") as z:
        for name, b in sorted(entries.items()):
            info = zipfile.ZipInfo("nhu-quests/" + name, (2026, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, b)
    return dest

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--allocate", action="store_true"); a = ap.parse_args(argv)
    try:
        registry = read("id_registry.json"); built = build(registry=registry, allocate=a.allocate)
        if a.allocate: (ROOT / "quests/id_registry.json").write_text(dump(registry), encoding="utf-8")
        print(package(built=built), f"({len(built[0])} quest files)")
    except (Invalid, OSError, ValueError, KeyError) as e:
        print(f"INVALID: {e}", file=sys.stderr); return 2
    return 0

if __name__ == "__main__": sys.exit(main())
