NH Utilities quests for GT: New Horizons 2.9.2 (optional, unofficial)
Quests for the items added by the NH Utilities mod. The mod itself is not included.

WARNING: NH Utilities negates GT: New Horizons' gated progression altogether.
Do NOT ask the official GTNH developers for support with this mod or these quests.
Quest add-on bugs: https://github.com/robzombie91/gtnh-nhu-quests/issues
Mod bugs:          https://github.com/Keriils/NH-Utilities/issues

1. Unzip anywhere. The script finds your Prism Launcher GT: New Horizons instances and asks which to use.
   For the pre-launch command below, unzip into the instance's .minecraft (you get .minecraft/nhu-quests).
2. With the game closed:        python3 nhu-quests/nhu_quests.py auto
   Windows:                     py nhu-quests\nhu_quests.py auto
3. In each existing world:      /bq_admin default load

Run "auto" again after adding, removing or disabling NH Utilities. "remove" takes the quests out again.
Prism Launcher can do this before each launch (instance Settings > Custom commands > Pre-launch command):
    python3 "$INST_MC_DIR/nhu-quests/nhu_quests.py" auto
Needs Python 3.8 or newer. Back up your world before changing its questbook.
