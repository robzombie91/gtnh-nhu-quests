"""Interrupted updates (issue #1, part 1) and GT: New Horizons identity checks (issue #1, part 2)."""
import json, os, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "package"))
import build as B  # noqa: E402
import nhu_quests as N  # noqa: E402
from test_addon import fake_instance, tree  # noqa: E402

class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.mc, self.dq = fake_instance(tmp.name)
        zipfile.ZipFile(B.package(Path(tmp.name) / "p.zip")).extractall(self.mc)
        self.pkg = self.mc / "nhu-quests"; (self.mc / "mods/NHUtilities-1.7.0.jar").write_bytes(b"x")
        self.assertIn("added", self.inst().add())
        self.old = tree(self.dq)
        man = N.load(self.pkg / "manifest.json"); man["version"] = "9.9.9"     # forces an update
        (self.pkg / "manifest.json").write_text(json.dumps(man))

    def inst(self): return N.Instance(self.mc, package=self.pkg)

    def crash_on(self, n):
        """Patch os.replace so that call number n fails, as a power cut would; earlier calls really happen."""
        real, calls = os.replace, []
        def replace(src, dst):
            calls.append(dst)
            if len(calls) == n: raise OSError("power cut")
            real(src, dst)
        return mock.patch.object(N.os, "replace", side_effect=replace)
    def leftovers(self): return [p for p in self.dq.rglob("*" + N.TMP)]

    def test_failed_staging_write_leaves_old_copy_working(self):
        real = N.write_file
        def disk_full(path, b):
            real(path, b[:10]); raise OSError("No space left on device")
        with mock.patch.object(N, "write_file", side_effect=disk_full):
            with self.assertRaises(OSError): self.inst().add()
        self.assertEqual(tree(self.dq), self.old); self.assertEqual(self.leftovers(), [])
        self.assertEqual(set(self.inst().state().values()), {"ok"})
        self.assertIn("updated", self.inst().auto())

    def test_crash_while_applying_is_finished_on_retry(self):
        with self.crash_on(4):                                       # journal written, two files moved
            with self.assertRaises(OSError): self.inst().add()
        self.assertIn("interrupted", self.inst().status())
        self.assertEqual(set(self.inst().state().values()), {"ok"})   # old and new copies both recognised
        self.assertIn("updated", self.inst().auto())
        i = self.inst(); self.assertEqual(i.installed["version"], "9.9.9"); self.assertNotIn("pending", i.installed)
        self.assertEqual(self.leftovers(), []); self.assertIn("up to date", i.auto())

    def test_genuine_edit_still_protected_after_a_crash(self):
        with self.crash_on(2):
            with self.assertRaises(OSError): self.inst().add()
        edited = self.dq / next(iter(B.build()[0])); edited.write_text("my notes")
        with self.assertRaisesRegex(N.Refused, "nothing changed"): self.inst().add()
        with self.assertRaisesRegex(N.Refused, "nothing removed"): self.inst().remove()
        self.assertEqual(edited.read_text(), "my notes")

    def test_remove_after_a_crash_cleans_everything(self):
        with self.crash_on(2):
            with self.assertRaises(OSError): self.inst().add()
        self.assertIn("removed", self.inst().remove())
        self.assertFalse((self.mc / N.RECORD).exists()); self.assertEqual(self.leftovers(), [])
        self.assertFalse(any(name in str(p) for p in self.dq.rglob("*") for name in B.build()[0]))

class Identity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.base = Path(tmp.name)
        self.good = self.make("good", "GT-New-Horizons"); self.bad = self.make("bad", "{}")

    def make(self, name, settings):
        mc = self.base / name; dq = mc / "config/betterquesting/DefaultQuests"; dq.mkdir(parents=True)
        (dq / "QuestSettings.json").write_text(settings); (mc / "mods").mkdir(); return mc.resolve()

    def refused(self, *args, **kw):
        before = tree(self.bad)
        with self.assertRaisesRegex(N.Refused, "GT: New Horizons"): N.find_minecraft(*args, **kw)
        self.assertEqual(tree(self.bad), before)

    def test_explicit_path(self):
        self.refused(str(self.bad), env={"INST_MC_DIR": str(self.good)}, here=self.base, interactive=False)

    def test_launcher_variable_does_not_fall_back(self):
        self.refused(None, env={"INST_MC_DIR": str(self.bad)}, here=self.good / "nhu-quests", interactive=False)

    def test_parent_discovery(self):
        self.refused(None, env={}, here=self.bad / "nhu-quests", interactive=False)

    def test_valid_targets_still_accepted(self):
        self.assertEqual(N.find_minecraft(str(self.good), env={}, here=self.base), self.good)
        self.assertEqual(N.find_minecraft(None, env={"INST_MC_DIR": str(self.good)}, here=self.base), self.good)
        self.assertEqual(N.find_minecraft(None, env={}, here=self.good / "nhu-quests"), self.good)

if __name__ == "__main__": unittest.main()
