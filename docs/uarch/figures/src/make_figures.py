"""Regenerate every figure of the ChiselAIA uArch specification (run each figure script in turn)."""
import os, runpy, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SCRIPTS = ["ch04.py", "ch05.py", "ch06.py", "ch07.py", "ch08.py", "ch09.py", "ch10.py", "ch11.py", "ch12.py", "ch13.py"]          # figure scripts, in order, e.g. "ch04.py"; waves.py last
for s in SCRIPTS + ["waves.py"]:
    print("running", s)
    runpy.run_path(os.path.join(HERE, s), run_name="__main__")
