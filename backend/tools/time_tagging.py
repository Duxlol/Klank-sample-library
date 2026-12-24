"""Temporary: pauses the worker many times on Windows and checks the database right after."""
import os, random, shutil, sqlite3, sys, time
from pathlib import Path

tree, exe = sys.argv[1], sys.argv[2]
sys.path.insert(0, tree)
if exe == "base":
    os.environ["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if "site-packages" in p)
import numpy as np, soundfile
from app.analysis.model_files import CLAP_FILES, download_model
from app.analysis.runner import AnalysisRunner, worker_command
from app.db.analysis import read_progress
from app.db.database import connect, migrate
from app.ingest.local_folder import run_import, start_import
w = Path("../pausing").resolve(); (w / "s").mkdir(parents=True)
download_model(w / "models", CLAP_FILES, lambda a, b: None)
rng = np.random.default_rng(0)
for i in range(4000):
    soundfile.write(w / f"s/{i}.wav", rng.normal(0, .1, 22050), 44100)
db = w / "library.db"
c = connect(db); migrate(c); run_import(c, start_import(c, w / "s"), lambda: False); c.close()
command = worker_command(db, w / "models")
if exe == "base": command[0] = sys._base_executable
print(command[0], flush=True)
r = AnalysisRunner(db, command)
random.seed(1); errors = 0; last = 0
for n in range(18):
    r.resume(); began = time.monotonic()
    while True:
        c = connect(db); now = read_progress(c).analyzed; c.close()
        if now > last or time.monotonic() - began > 60: break
        time.sleep(0.05)
    time.sleep(random.uniform(0, 3)); state = r.status
    r.pause(); t = time.perf_counter(); tries = []
    while True:
        try:
            c = connect(db); p = read_progress(c); break
        except sqlite3.OperationalError as e:
            tries.append(e.sqlite_errorname); time.sleep(0.02)
            if time.perf_counter() - t > 30: raise
    ok = c.execute("pragma integrity_check").fetchone()[0]; c.close()
    errors += bool(tries)
    print(n, state.state, p, ok, "errors:", len(tries), sorted(set(tries)), "for", round(time.perf_counter() - t, 3), "s", flush=True)
    assert ok == "ok" and p.analyzed >= last and p.failed == 0; last = p.analyzed
print("pauses with an error:", errors, "of 18")
