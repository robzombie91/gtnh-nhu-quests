#!/usr/bin/env python3
"""Add or remove the optional NH Utilities quests in a GT: New Horizons instance. Needs only Python 3.8+.

    python3 nhu_quests.py auto      add them if NH Utilities is in mods/, remove them if it is not
    python3 nhu_quests.py add       add or update (the mod must be present)
    python3 nhu_quests.py remove
    python3 nhu_quests.py status
    python3 nhu_quests.py list      show the GT: New Horizons instances Prism Launcher knows about

Which instance: --minecraft <path>, else Prism's pre-launch variable, else the instance this folder sits in,
else you are asked to pick one of Prism's instances. Close the game first (a launcher's pre-launch command
is fine), then run `/bq_admin default load` in each existing world.
Only files this script added are ever changed or removed.
"""
import argparse, hashlib, json, os, sys
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
RECORD = "config/betterquesting/addon-nhu-manifest.json"
MOD = "NHUtilities-*.jar"   # a mod disabled by the launcher (.jar.disabled) does not match

WARNING = ("WARNING: NH Utilities negates GT: New Horizons' gated progression altogether.\n"
           "Do NOT ask the official GTNH developers for support with this mod or these quests.")

class Refused(Exception): pass

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_text(encoding="utf-8"))

def is_questbook(mc): return (mc / "config/betterquesting/DefaultQuests/QuestSettings.json").is_file()

def is_gtnh(mc):
    try: return "GT-New-Horizons" in (mc / "config/betterquesting/DefaultQuests/QuestSettings.json").read_text(encoding="utf-8")
    except (OSError, UnicodeError): return False

def setting(path, key):
    """One `key=value` line from a Prism .cfg file, or None."""
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith(key + "="): return line[len(key) + 1:].strip().strip('"')
    except OSError: pass
    return None

def prism_roots(env=os.environ, home=None):
    home = Path(home or Path.home())
    roots = [Path(env.get("XDG_DATA_HOME") or home / ".local/share") / "PrismLauncher",
             home / ".var/app/org.prismlauncher.PrismLauncher/data/PrismLauncher",   # Flatpak
             home / "Library/Application Support/PrismLauncher"]                      # macOS
    if env.get("APPDATA"): roots.append(Path(env["APPDATA"]) / "PrismLauncher")       # Windows
    return roots

def prism_instances(roots=None):
    """[(instance name, .minecraft path, mod present)] for GT: New Horizons instances. Read only."""
    found = {}
    for root in roots or prism_roots():
        configured = setting(root / "prismlauncher.cfg", "InstanceDir") or "instances"
        folder = Path(configured) if Path(configured).is_absolute() else root / configured
        if not folder.is_dir(): continue
        for inst in sorted(folder.iterdir()):
            for sub in (".minecraft", "minecraft"):
                mc = inst / sub
                if is_gtnh(mc):
                    found[mc.resolve()] = (setting(inst / "instance.cfg", "name") or inst.name, mc.resolve(),
                                           any((mc / "mods").glob(MOD)))
                    break
    return sorted(found.values(), key=lambda f: f[0].lower())

def describe(instances):
    return "\n".join(f"  {n}. {name}  [NH Utilities {'on' if mod else 'not installed or off'}]\n     {mc}"
                     for n, (name, mc, mod) in enumerate(instances, 1))

def choose(instances, interactive, ask=input):
    """Never guess: a person picks, even when there is only one candidate."""
    if not instances: raise Refused("no GT: New Horizons instance found in Prism Launcher; use --minecraft <path>")
    if not interactive: raise Refused("cannot ask which instance to use; pass --minecraft <path>. Found:\n" + describe(instances))
    print("GT: New Horizons instances:\n" + describe(instances))
    answer = ask(f"Which one? [1-{len(instances)}, Enter to cancel] ").strip()
    if not (answer.isdigit() and 1 <= int(answer) <= len(instances)): raise Refused("cancelled; nothing changed")
    return instances[int(answer) - 1][1]

def find_minecraft(given, env=os.environ, here=HERE, interactive=None):
    explicit = given or env.get("INST_MC_DIR")
    for c in [Path(explicit)] if explicit else [here, *here.parents]:
        if is_questbook(c): return c.resolve()
    if explicit: raise Refused(f"no GT: New Horizons questbook at {explicit}")
    return choose(prism_instances(), sys.stdin.isatty() if interactive is None else interactive)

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
    ap.add_argument("action", choices=["auto", "add", "remove", "status", "list"]); ap.add_argument("--minecraft")
    a = ap.parse_args(argv)
    try:
        if a.action == "list":
            print(describe(prism_instances()) or "no GT: New Horizons instance found"); return 0
        instance = Instance(find_minecraft(a.minecraft))
        before = instance.installed
        message = getattr(instance, a.action)()
        print(message)
        if instance.present: print(WARNING)
        if instance.installed != before: print("Now run /bq_admin default load in each existing world.")
    except (Refused, OSError, ValueError, KeyError, EOFError, KeyboardInterrupt) as e:
        print(f"REFUSED: {e}", file=sys.stderr); return 2
    return 0

if __name__ == "__main__": sys.exit(main())
