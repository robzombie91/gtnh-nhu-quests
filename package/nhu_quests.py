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

TMP = ".nhu-tmp"   # suffix of files staged next to their destination

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_text(encoding="utf-8"))
def staged(path): return path.with_name(path.name + TMP)

def write_file(path, b):
    """Write and flush to disk; a failure here leaves only a stray staged file."""
    with open(path, "wb") as f:
        f.write(b); f.flush(); os.fsync(f.fileno())

def write_atomic(path, b):
    write_file(staged(path), b); os.replace(staged(path), path)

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
    """Every route applies the same GT: New Horizons check, and a rejected target never falls back to another."""
    explicit = given or env.get("INST_MC_DIR")
    if explicit:
        if not is_gtnh(Path(explicit)): raise Refused(f"no GT: New Horizons questbook at {explicit}")
        return Path(explicit).resolve()
    for c in [here, *here.parents]:
        if is_questbook(c):
            if is_gtnh(c): return c.resolve()
            raise Refused(f"the questbook at {c} is not GT: New Horizons'; pass --minecraft <path>")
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

    # The record is either a finished manifest, or, while an update is being applied, a journal:
    #   {"pending": <new manifest>, "owned": {rel: [every hash this add-on may have left there]}}
    # A file whose hash is in its known set is ours (old or new copy); anything else is a genuine user edit.
    def known(self):
        out = {}
        for rel, h in ((self.installed or {}).get("files") or {}).items(): out.setdefault(rel, set()).add(h)
        for rel, hs in ((self.installed or {}).get("owned") or {}).items(): out.setdefault(rel, set()).update(hs)
        return out

    def state(self):
        out = {}
        for rel, hs in self.known().items():
            p = target(self.dq, rel)
            out[rel] = "missing" if not p.exists() else "ok" if digest(p) in hs else "modified"
        return out

    def save(self, record):
        write_atomic(self.record, (json.dumps(record, indent=2, sort_keys=True) + "\n").encode("utf-8"))
        self.installed = record

    def clear_staged(self):
        for rel in self.known(): staged(target(self.dq, rel)).unlink(missing_ok=True)

    def plan(self):
        """Verify the whole package against this instance before anything is changed."""
        man = load(self.package / "manifest.json"); data = {}
        ours = self.known()
        for rel, h in man["files"].items():
            dest = target(self.dq, rel); source = self.package / "DefaultQuests" / rel
            if not source.is_file() or digest(source) != h: raise Refused(f"package is incomplete or altered: {rel}")
            if dest.exists() and rel not in ours: raise Refused(f"a file with this name already exists: {rel}")
            if not dest.parent.is_dir(): raise Refused(f"this questbook lacks the chapter {dest.parent.name}")
            data[rel] = (dest, source.read_bytes())
        return man, data

    def refuse_edits(self, doing):
        changed = sorted(r for r, s in self.state().items() if s == "modified")
        if changed: raise Refused(f"quest files were changed after they were added; nothing {doing}: {changed}")

    def remove(self):
        if not self.installed: return "nothing to remove"
        self.refuse_edits("removed")
        for rel, s in self.state().items():
            if s == "ok": target(self.dq, rel).unlink()
        self.clear_staged(); self.record.unlink(); self.installed = None
        return "add-on quests removed"

    def add(self):
        if not self.present: raise Refused("NH Utilities is not in this instance's mods folder")
        man, data = self.plan()                       # nothing changed yet
        if self.installed == man and set(self.state().values()) == {"ok"}:
            return "add-on quests are up to date"
        self.refuse_edits("changed")                  # genuine edits are never overwritten
        updating = bool(self.installed)
        # 1. Stage every new file beside its destination. A failure here leaves the old copy untouched.
        try:
            for dest, b in data.values(): write_file(staged(dest), b)
        except BaseException:
            for dest, _ in data.values(): staged(dest).unlink(missing_ok=True)
            raise
        # 2. Journal: from here on, both the old and the new copies of each file are recognised as ours.
        owned = {rel: sorted(hs) for rel, hs in self.known().items()}
        for rel, h in man["files"].items(): owned[rel] = sorted(set(owned.get(rel, [])) | {h})
        self.save({"pending": man, "owned": owned})
        # 3. Apply: drop files the new version no longer has, then move each staged file into place atomically.
        for rel, s in self.state().items():
            if rel not in man["files"] and s == "ok": target(self.dq, rel).unlink()
        for dest, _ in data.values(): os.replace(staged(dest), dest)
        # 4. Commit the manifest last. A crash before this point is finished by simply running add/auto again.
        self.save(man)
        return "add-on quests updated" if updating else "add-on quests added"

    def auto(self):
        if self.present: return self.add()
        return "NH Utilities is absent: " + self.remove()

    def status(self):
        s = list(self.state().values())
        files = ", ".join(f"{s.count(k)} {k}" for k in sorted(set(s))) or "quests not added"
        if self.installed and "pending" in self.installed: files += "; an update was interrupted (run add or auto to finish it)"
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
