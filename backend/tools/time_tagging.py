"""Temporary: times the worker of two versions of the app on the same sounds."""
import sqlite3, sys, time, shutil, subprocess, os
from pathlib import Path

if sys.argv[1] == "run":
    tree, db, models = sys.argv[2:5]
    sys.path.insert(0, tree)
    from app.analysis.runner import AnalysisRunner, worker_command
    r = AnalysisRunner(Path(db), worker_command(Path(db), Path(models)))
    t = time.perf_counter(); r.sounds_added()
    if len(sys.argv) > 5:
        # Pause and go on, as the owner would.
        time.sleep(25); r.pause()
        c = sqlite3.connect(db); print("after pause:", c.execute("select status,count(*) from samples group by 1").fetchall(), flush=True); c.close()
        r.resume()
    while r.status.state == "running": time.sleep(0.1)
    print(r.status, "seconds", round(time.perf_counter() - t, 1), flush=True)
    sys.exit()
from app.analysis.model_files import CLAP_FILES, download_model
from app.db.database import connect, migrate
from app.ingest.local_folder import run_import, start_import
from tools.labeled_sounds import fetch_sounds, read_list
old = sys.argv[1]; new = str(Path.cwd()); w = Path("../timing").resolve(); w.mkdir()
download_model(w / "models", CLAP_FILES, lambda a, b: None)
fetch_sounds(read_list(), w / "sounds")
c = connect(w / "base.db"); migrate(c)
run_import(c, start_import(c, w / "sounds"), lambda: False)
print("sounds, average seconds:", c.execute("select count(*), avg(duration_ms)/1000 from samples").fetchone()[:], os.cpu_count(), flush=True)
c.execute("pragma wal_checkpoint(truncate)"); c.close()
def go(name, tree, *more):
    db = w / name / "library.db"; db.parent.mkdir(); shutil.copy(w / "base.db", db)
    print(name, flush=True)
    subprocess.run([sys.executable, __file__, "run", tree, str(db), str(w / "models"), *more], check=True)
    d = sqlite3.connect(db)
    return d.execute("select * from analysis order by sample_id").fetchall(), d.execute("select sample_id, vector from embeddings order by 1").fetchall(), d.execute("select status,count(*) from samples group by 1").fetchall()
shutil.copytree(old + "/app", w / "old/app")
a = go("old-run", str(w / "old")); b = go("new-run", new); a2 = go("old-again", str(w / "old")); p = go("new-paused", new, "pause")
import numpy as np
for name, x in (("old again", a2), ("new", b), ("new paused", p)):
    diff = [(i, j) for i, j in zip(a[0], x[0]) if any((abs(u - v) > 1e-3 if isinstance(u, float) and isinstance(v, float) else u != v) for u, v in zip(i, j))]
    vec = max(float(np.abs(np.frombuffer(i[1], "<f4") - np.frombuffer(j[1], "<f4")).max()) for i, j in zip(a[1], x[1]))
    print(name, x[2], "rows", len(a[0]), len(x[0]), "different rows:", len(diff), diff[:3], "largest vector difference", vec, flush=True)
