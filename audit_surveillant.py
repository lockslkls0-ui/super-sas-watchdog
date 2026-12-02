#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, glob, time, urllib.request, subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

t0 = time.time()
lignes = [f"=== 🔍 SURVEILLANT TURBO ({datetime.now().strftime('%H:%M:%S')}) ===\n"]

def run_ok(cmd, cwd=None, env=None, timeout=12):
    try:
        r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout + "\n" + r.stderr).strip()
        bad = (r.returncode != 0) or ("Traceback" in out) or ("SCRIPT ERROR" in out) or ("nan" in out.lower().split())
        return not bad, out
    except Exception as e:
        return False, str(e)

BIN = os.path.expanduser("~/.local/bin")
ok_mf = run_ok(["python3", "-m", "py_compile", f"{BIN}/maillon_fort.py"])[0]
ok_sas = run_ok(["python3", "-m", "py_compile", f"{BIN}/sas_ia.py"])[0]
lignes.append(f"🔗 MAILLON FORT : {'✅ OK' if ok_mf else '❌ ERR'} | 🛡️ SAS IA : {'✅ OK' if ok_sas else '❌ ERR'}")

lf = os.path.expanduser("~/labo_finance")
lignes.append("\n📊 [1/4] LABO FINANCE :")
if os.path.isdir(lf):
    env_g = os.environ.copy(); env_g["MPLBACKEND"] = "Agg"
    mods = [("modules/graphique_cours.py", ["TTE.PA"]), ("modules/prix_direct.py", ["TTE.PA"]), ("modules/portefeuille_fictif.py", []), ("modules/jeu_tycoon.py", ["etat"]), ("modules/simulateur_bot.py", ["TTE.PA"]), ("modules/alerte_seuil.py", ["TTE.PA"])]
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [(m, ex.submit(run_ok, ["python3", os.path.join(lf, m)] + a, lf, env_g)) for m, a in mods]
        for m, f in futs:
            ok, out = f.result()
            lignes.append(f"   {'✅' if ok else '❌'} {m:<28} -> {'OK (0 NaN)' if ok else out.splitlines()[-1][:60]}")

clp = os.path.expanduser("~/Caillou_Link_Pro")
if os.path.isdir(clp):
    gds = sorted(glob.glob(f"{clp}/**/*.gd", recursive=True))
    with ThreadPoolExecutor(max_workers=4) as ex:
        errs = [g for g, ok in zip(gds, ex.map(lambda x: run_ok(["godot3", "--no-window", "--path", clp, "--check-only", "--script", f"res://{os.path.relpath(x, clp)}"])[0], gds)) if not ok]
    lignes.append(f"\n📡 [2/4] CAILLOU-LINK-PRO : {'✅' if not errs else '❌'} {len(gds)-len(errs)}/{len(gds)} scripts GDScript OK")

gtk = os.path.expanduser("~/Caillou_Survival")
if os.path.isdir(gtk):
    gds = [g for g in sorted(glob.glob(f"{gtk}/**/*.gd", recursive=True)) if "backup_scripts" not in g and "triangulation" not in g]
    with ThreadPoolExecutor(max_workers=4) as ex:
        errs = [g for g, ok in zip(gds, ex.map(lambda x: run_ok(["godot3", "--no-window", "--path", gtk, "--check-only", "--script", f"res://{os.path.relpath(x, gtk)}"])[0], gds)) if not ok]
    lignes.append(f"🎮 [3/4] GTK-NC           : {'✅' if not errs else '❌'} {len(gds)-len(errs)}/{len(gds)} scripts actifs OK")

tif = os.path.expanduser("~/tiffany")
if os.path.isdir(tif):
    shs = [s for s in glob.glob(f"{tif}/**/*.sh", recursive=True) if "archives_chat" not in s]
    pys = [p for p in glob.glob(f"{tif}/**/*.py", recursive=True) if "archives_chat" not in p]
    sh_err = [s for s in shs if not run_ok(["bash", "-n", s])[0]]
    py_err = [p for p in pys if not run_ok(["python3", "-m", "py_compile", p])[0]]
    lignes.append(f"🧠 [4/4] TIFFANY AI-OS    : {'✅' if not (sh_err or py_err) else '❌'} {len(shs)-len(sh_err)}/{len(shs)} Bash | {len(pys)-len(py_err)}/{len(pys)} Python OK")

lignes.append(f"\n⚡ Scan complet exécuté en {time.time()-t0:.2f}s !")
open("/tmp/rapport_surveillant.txt", "w", encoding="utf-8").write("\n".join(lignes))
subprocess.run(["zenity", "--text-info", "--title=🔍 Surveillant Turbo", "--filename=/tmp/rapport_surveillant.txt", "--width=740", "--height=440"])
