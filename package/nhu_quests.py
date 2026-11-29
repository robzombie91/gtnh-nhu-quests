#!/usr/bin/env python3
"""Add or remove the optional NH Utilities quests in a GT: New Horizons instance. Needs only Python 3.8+.

    python3 nhu_quests.py auto      add them if NH Utilities is in mods/, remove them if it is not
    python3 nhu_quests.py add       add or update (the mod must be present)
    python3 nhu_quests.py remove
    python3 nhu_quests.py status

Put this folder inside the instance's .minecraft, or pass --minecraft <path>. Close the game first (a
launcher's pre-launch command is fine), then run `/bq_admin default load` in each existing world.
Only files this script added are ever changed or removed.
"""
import argparse, hashlib, json, os, sys
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
RECORD = "config/betterquesting/addon-nhu-manifest.json"
MOD = "NHUtilities-*.jar"   # a mod disabled by the launcher (.jar.disabled) does not match

class Refused(Exception): pass

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_text(encoding="utf-8"))

def find_minecraft(given):
    candidates = [Path(given)] if given else [Path(p) for p in [os.environ.get("INST_MC_DIR")] if p] or [HERE, *HERE.parents]
    for c in candidates:
        if (c / "config/betterquesting/DefaultQuests/QuestSettings.json").is_file(): return c.resolve()
    raise Refused("no GT: New Horizons questbook found; put this folder inside .minecraft or use --minecraft")

def target(dq, rel):
    parts = PurePosixPath(rel).parts
    if len(parts) != 3 or parts[0] not in ("Quests", "QuestLines") or ".." in parts or not rel.endswith(".json"):
        raise Refused(f"unsafe path in manifest: {rel}")
    p = dq / rel
    if p.resolve().parent.parent.parent != dq.resolve(): raise Refused(f"path escapes the questbook: {rel}")
    return p

class Instance:
    def __init__(self, mc, package=HERE):
        self.mc, self.dq, self.package = mc, mc / "config/betterquesting/DefaultQuests", Path(package)
        self.record = mc / RECORD
        self.installed = load(self.record) if self.record.is_file() else None
        self.present = any((mc / "mods").glob(MOD))

    def state(self):
        if not self.installed: return {}
        out = {}
        for rel, h in self.installed["files"].items():
            p = target(self.dq, rel)
            out[rel] = "missing" if not p.exists() else "ok" if digest(p) == h else "modified"
        return out

    def plan(self):
        """Verify the whole package against this instance before anything is changed."""
        man = load(self.package / "manifest.json"); data = {}
        ours = set(self.installed["files"]) if self.installed else set()
        for rel, h in man["files"].items():
            dest = target(self.dq, rel); source = self.package / "DefaultQuests" / rel
            if not source.is_file() or digest(source) != h: raise Refused(f"package is incomplete or altered: {rel}")
            if dest.exists() and rel not in ours: raise Refused(f"a file with this name already exists: {rel}")
            if not dest.parent.is_dir(): raise Refused(f"this questbook lacks the chapter {dest.parent.name}")
            data[dest] = source.read_bytes()
        return man, data

    def remove(self):
        if not self.installed: return "nothing to remove"
        state = self.state()
        changed = [r for r, s in state.items() if s == "modified"]
        if changed: raise Refused(f"quest files were changed after they were added; nothing removed: {changed}")
        for rel, s in state.items():
            if s == "ok": target(self.dq, rel).unlink()
        self.record.unlink(); self.installed = None
        return "add-on quests removed"

    def add(self):
        if not self.present: raise Refused("NH Utilities is not in this instance's mods folder")
        man, data = self.plan()   # fails before the old copy is touched
        if self.installed == man and set(self.state().values()) == {"ok"}: return "add-on quests are up to date"
        updating = bool(self.installed)
        if updating: self.remove()
        self.record.write_text(json.dumps(man, indent=2, sort_keys=True) + "\n", encoding="utf-8")   # record first
        for dest, b in data.items(): dest.write_bytes(b)
        self.installed = man
        return "add-on quests updated" if updating else "add-on quests added"

    def auto(self):
        if self.present: return self.add()
        return "NH Utilities is absent: " + self.remove()

    def status(self):
        s = list(self.state().values())
        files = ", ".join(f"{s.count(k)} {k}" for k in sorted(set(s))) or "quests not added"
        return f"NH Utilities {'present' if self.present else 'absent'}; {files}"

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["auto", "add", "remove", "status"]); ap.add_argument("--minecraft")
    a = ap.parse_args(argv)
    try:
        instance = Instance(find_minecraft(a.minecraft))
        before = instance.installed
        message = getattr(instance, a.action)()
        print(message)
        if instance.installed != before: print("Now run /bq_admin default load in each existing world.")
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}", file=sys.stderr); return 2
    return 0

if __name__ == "__main__": sys.exit(main())
