#!/usr/bin/env python3
import os, shutil, subprocess
BIN = os.path.expanduser("~/.local/bin")
SURV, BAK = f"{BIN}/audit_surveillant.py", f"{BIN}/.backups_anneau/audit_surveillant.py"
ok = os.path.exists(SURV) and subprocess.run(["python3", "-m", "py_compile", SURV], capture_output=True).returncode == 0
if not ok and os.path.exists(BAK):
    shutil.copy2(BAK, SURV)
    print("🛡️ MAILLON FORT : Surveillant restauré !")
else:
    print("✅ MAILLON FORT -> SURVEILLANT : OK")
