import copy, shutil, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build as B  # noqa: E402

FILES, MANIFEST = B.build()
def tree(root): return {str(f.relative_to(root)): f.read_bytes() for f in Path(root).rglob("*") if f.is_file()}

def fake_instance(root):
    """Only what the script looks for: the questbook's chapter folders and a mods folder."""
    mc = Path(root) / "mc"; dq = mc / "config/betterquesting/DefaultQuests"
    for d in {str(Path(p).parent) for p in FILES}: (dq / d).mkdir(parents=True, exist_ok=True)
    (dq / "QuestSettings.json").write_text('{"packName": "GT-New-Horizons"}'); (mc / "mods").mkdir()
    (dq / next(iter(FILES))).with_name("Official.json").write_text("official")
    return mc, dq

class Build(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(len(FILES), 28)
        self.assertTrue(all(b'"rewards:9": {}' in b for p, b in FILES.items() if p.startswith("Quests/")))

    def test_deterministic_package(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(B.package(Path(t) / "a.zip").read_bytes(), B.package(Path(t) / "b.zip").read_bytes())

    def test_rules(self):
        def bad(mutate, text):
            d = copy.deepcopy(B.read("addon.json")); mutate({q["slug"]: q for q in d["quests"]})
            with self.assertRaisesRegex(B.Invalid, text): B.build(d)
        bad(lambda q: q["nhu-vial"]["task"]["items"][0].__setitem__(0, "NHUtilities:Nothing"), "unregistered")
        bad(lambda q: q["nhu-ebf"]["task"]["items"][0].__setitem__(1, 25099), "unverified metadata")
        bad(lambda q: q["nhu-rings"].update(chapter="Nowhere"), "unknown chapter")
        bad(lambda q: q["nhu-rings"].update(slug="nhu-new"), "no registered id")

    def test_progression_and_support_warning_is_everywhere(self):
        first = next(q for q in B.read("addon.json")["quests"] if q["slug"] == "nhu-before")
        texts = [" ".join(first["desc"]), (ROOT / "README.md").read_text(), (ROOT / "package/README.txt").read_text(),
                 (ROOT / "package/nhu_quests.py").read_text()]
        for text in texts:
            self.assertIn("gated progression altogether", text)
            self.assertRegex(text, r"(?i)do(\*\*)? ?not ask the official GTNH")

    def test_text_does_not_give_recipes_away(self):
        for q in B.read("addon.json")["quests"]:
            self.assertNotRegex(" ".join(q["desc"]).lower(), r"craft it from|four iron ingots|three gold")

class Script(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.mc, self.dq = fake_instance(self.tmp.name)
        zipfile.ZipFile(B.package(Path(self.tmp.name) / "p.zip")).extractall(self.mc)
        self.clean = tree(self.mc); self.jar = self.mc / "mods/NHUtilities-1.7.0.jar"

    def run_script(self, *args):
        p = subprocess.run([sys.executable, "-I", str(self.mc / "nhu-quests/nhu_quests.py"), *args],
                           capture_output=True, text=True, cwd=self.tmp.name, env={})
        return p.returncode, p.stdout + p.stderr

    def test_follows_the_mod_and_restores_exactly(self):
        self.assertEqual(self.run_script("add")[0], 2); self.assertEqual(tree(self.mc), self.clean)
        self.jar.write_bytes(b"x")
        self.assertIn("added", self.run_script("auto")[1]); self.assertIn("up to date", self.run_script("auto")[1])
        self.jar.rename(self.jar.with_name(self.jar.name + ".disabled"))
        self.assertIn("removed", self.run_script("auto")[1])
        self.jar.with_name(self.jar.name + ".disabled").unlink()
        self.assertEqual(tree(self.mc), self.clean)

    def test_never_removes_edited_or_overwrites_existing_files(self):
        self.jar.write_bytes(b"x"); first = self.dq / next(iter(FILES))
        first.write_text("someone else's"); code, text = self.run_script("add")
        self.assertEqual(code, 2); self.assertIn("already exists", text); self.assertEqual(first.read_text(), "someone else's")
        first.unlink(); self.run_script("add"); first.write_text("edited")
        code, text = self.run_script("remove"); self.assertEqual(code, 2); self.assertIn("nothing removed", text)

    def test_missing_chapter_refused(self):
        self.jar.write_bytes(b"x"); shutil.rmtree((self.dq / next(iter(FILES))).parent)
        self.assertIn("lacks the chapter", self.run_script("add")[1])

sys.path.insert(0, str(ROOT / "package"))
import nhu_quests as N  # noqa: E402

class Detection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.home = Path(tmp.name)
        self.root = self.home / ".local/share/PrismLauncher"; self.elsewhere = self.home / "downloads"; self.elsewhere.mkdir()

    def make(self, folder, sub=".minecraft", pack="GT-New-Horizons", jar=None, name=None, base=None):
        inst = (base or self.root / "instances") / folder
        dq = inst / sub / "config/betterquesting/DefaultQuests"; dq.mkdir(parents=True); (inst / sub / "mods").mkdir()
        (dq / "QuestSettings.json").write_text(pack)
        if name: (inst / "instance.cfg").write_text(f"[General]\nname={name}\n")
        if jar: (inst / sub / "mods" / jar).write_text("x")
        return (inst / sub).resolve()

    def found(self): return N.prism_instances(N.prism_roots(env={}, home=self.home))

    def test_lists_only_gtnh_instances_with_mod_state(self):
        on = self.make("a", jar="NHUtilities-1.7.0.jar", name="Main")
        off = self.make("b", sub="minecraft", jar="NHUtilities-1.7.0.jar.disabled")
        self.make("other", pack="Some Other Pack")
        self.assertEqual(self.found(), [("b", off, False), ("Main", on, True)])

    def test_custom_instance_folder(self):
        base = self.home / "games"; mc = self.make("x", base=base)
        self.root.mkdir(parents=True); (self.root / "prismlauncher.cfg").write_text(f"[General]\nInstanceDir={base}\n")
        self.assertEqual([f[1] for f in self.found()], [mc])

    def test_windows_location(self):
        roots = N.prism_roots(env={"APPDATA": str(self.home / "AppData")}, home=self.home)
        self.assertIn(self.home / "AppData/PrismLauncher", roots)

    def test_never_guesses(self):
        mc = self.make("a"); listed = self.found()
        with self.assertRaisesRegex(N.Refused, "--minecraft"): N.choose(listed, interactive=False)
        for answer in ("", "0", "2", "y"):
            with self.assertRaisesRegex(N.Refused, "cancelled"): N.choose(listed, True, ask=lambda _: answer)
        self.assertEqual(N.choose(listed, True, ask=lambda _: "1"), mc)
        with self.assertRaisesRegex(N.Refused, "no GT"): N.choose([], True)

    def test_explicit_choice_wins_and_a_wrong_one_is_refused(self):
        a, b = self.make("a"), self.make("b")
        self.assertEqual(N.find_minecraft(str(a), env={"INST_MC_DIR": str(b)}, here=self.elsewhere), a)
        self.assertEqual(N.find_minecraft(None, env={"INST_MC_DIR": str(b)}, here=self.elsewhere), b)
        self.assertEqual(N.find_minecraft(None, env={}, here=a / "nhu-quests"), a)
        with self.assertRaisesRegex(N.Refused, "no GT"): N.find_minecraft(str(self.elsewhere), env={}, here=a)

    def test_non_interactive_run_outside_an_instance_changes_nothing(self):
        mc = self.make("a", jar="NHUtilities-1.7.0.jar"); before = tree(mc)
        zipfile.ZipFile(B.package(self.home / "p.zip")).extractall(self.elsewhere)
        p = subprocess.run([sys.executable, "-I", str(self.elsewhere / "nhu-quests/nhu_quests.py"), "auto"],
                           capture_output=True, text=True, env={"HOME": str(self.home)}, stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 2); self.assertIn("--minecraft", p.stderr); self.assertEqual(tree(mc), before)

if __name__ == "__main__": unittest.main()
