#!/usr/bin/env python3
import os, sys, re, shutil, tempfile, subprocess
from datetime import datetime

PROJETS = {
    "tiffany": ("~/tiffany", "audit_total_ultime.py"),
    "Caillou_Link_Pro": ("~/Caillou_Link_Pro", "audit_mega_caillou_link.py"),
    "Caillou_Survival": ("~/Caillou_Survival", "super_audit_absolu_jeu.py"),
    "labo_finance": ("~/labo_finance", "super_audit_finance.py"),
    "local_bin": ("~/.local/bin", None),
}

LOG_DIR = os.path.expanduser("~/Bureau/Plans_Action_4_Projets/logs_sas")
if not os.path.isdir(os.path.dirname(LOG_DIR)):
    LOG_DIR = os.path.expanduser("~/Desktop/Plans_Action_4_Projets/logs_sas")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "dernier_rapport_sas.txt")

r_in = subprocess.run(
    ["zenity", "--text-info", "--editable", "--title=🛡️ Sas de Validation IA (v4 Multi-Cibles)",
     "--text=Colle ici la commande de l'IA puis clique sur Valider :", "--width=740", "--height=440"],
    capture_output=True, text=True
)
import shutil as _sh
_mf, _mfb = os.path.expanduser("~/.local/bin/maillon_fort.py"), os.path.expanduser("~/.local/bin/.backups_anneau/maillon_fort.py")
if not os.path.exists(_mf) or subprocess.run(["python3", "-m", "py_compile", _mf], capture_output=True).returncode != 0:
    if os.path.exists(_mfb): _sh.copy2(_mfb, _mf)
subprocess.run(["python3", _mf], stdout=subprocess.DEVNULL)
if r_in.returncode != 0 or not r_in.stdout.strip():
    sys.exit(0)

cmd_brut = r_in.stdout
erreurs, alertes = [], []

for tag in re.findall(r"<<\s*['\"]?([A-Za-z0-9_]+)['\"]?", cmd_brut):
    if len(re.findall(rf"^\s*{tag}\s*$", cmd_brut, re.M)) < 1:
        erreurs.append(f"TRONCATURE : Balise '{tag}' non fermée !")

for url in re.findall(r"https?://[^\s'\"\)]+", cmd_brut):
    if url.rstrip("/") in ("https://github.com", "https://yahoo.com", "https://ipinfo.io"):
        erreurs.append(f"LIEN COUPÉ : URL incomplète -> {url}")

cmd_corr = cmd_brut.replace("/home/user/", "$HOME/").replace("/media/user", "/media/$USER")
if cmd_corr != cmd_brut:
    alertes.append("AUTO-FIX : Chemins '/home/user' convertis en '$HOME'.")

open("/tmp/sas_check.sh", "w").write(cmd_corr)
r_sh = subprocess.run(["bash", "-n", "/tmp/sas_check.sh"], capture_output=True, text=True)
if r_sh.returncode != 0:
    erreurs.append(f"SYNTAXE BASH : {r_sh.stderr.strip()}")

# Détection MULTI-PROJETS + outils globaux (~/.local/bin)
cibles = []
for nom, (rel, aud) in PROJETS.items():
    exp = os.path.expanduser(rel)
    if nom.lower() in cmd_corr.lower() or os.path.basename(exp).lower() in cmd_corr.lower() or rel in cmd_corr:
        if os.path.isdir(exp):
            cibles.append((nom, exp, aud))

bilan_audit_sb = ""
if not erreurs and cibles:
    sb = tempfile.mkdtemp(prefix="sas_sb_")
    cmd_sb = cmd_corr
    mapping = []
    for nom, c_dir, aud in cibles:
        bname = os.path.basename(c_dir)
        sb_p = os.path.join(sb, bname)
        shutil.copytree(c_dir, sb_p, ignore=shutil.ignore_patterns(".git", "*.bin", "*.mesh", "__pycache__"))
        cmd_sb = cmd_sb.replace(c_dir, sb_p).replace(f"$HOME/{bname}", sb_p).replace(f"~/{bname}", sb_p)
        if bname == "bin":
            cmd_sb = cmd_sb.replace("$HOME/.local/bin", sb_p).replace("~/.local/bin", sb_p)
        mapping.append((nom, c_dir, sb_p, aud))

    r_run = subprocess.run(["bash", "-c", cmd_sb], capture_output=True, text=True)
    if r_run.returncode != 0:
        erreurs.append(f"ÉCHEC TEST À BLANC : {r_run.stderr.strip()[:220]}")

    for nom, c_dir, sb_p, aud in mapping:
        for rd, _, files in os.walk(sb_p):
            for fn in files:
                fp_n = os.path.join(rd, fn)
                fp_o = os.path.join(c_dir, os.path.relpath(fp_n, sb_p))
                if os.path.getsize(fp_n) == 0 and not fn.endswith((".log", ".txt", ".flag")):
                    erreurs.append(f"[{nom}] FICHIER VIDÉ (0 octet) : {fn}")
                elif os.path.exists(fp_o) and fn.endswith((".py", ".sh", ".gd")):
                    lo = len(open(fp_o, errors="ignore").readlines())
                    ln = len(open(fp_n, errors="ignore").readlines())
                    if lo > 20 and ln < lo * 0.75:
                        erreurs.append(f"[{nom}] AMPUTATION sur {fn} : {lo} -> {ln} lignes !")
        if not erreurs and aud and os.path.exists(os.path.join(sb_p, aud)):
            aud_path = os.path.join(sb_p, aud)
            bname = os.path.basename(c_dir)
            aud_txt = open(aud_path, errors="ignore").read().replace(f"~/{bname}", sb_p).replace(c_dir, sb_p)
            open(aud_path, "w").write(aud_txt)
            r_aud = subprocess.run(["python3", aud_path], cwd=sb_p, capture_output=True, text=True, timeout=45)
            out_clean = re.sub(r"\x1b\[[0-9;]*m", "", r_aud.stdout + "\n" + r_aud.stderr)
            lignes_err = [l.strip() for l in out_clean.splitlines() if any(k in l for k in ["✘ [", "[ROUGE]", "[FAIL]", "[❌", "SCRIPT ERROR", "Traceback"])]
            if r_aud.returncode != 0 or lignes_err:
                erreurs.append(f"[{nom}] ÉCHEC AUDIT :\n" + "\n".join(lignes_err[:5]))
            else:
                bilan_lines = [l.strip() for l in out_clean.splitlines() if "BILAN" in l or "VERT" in l]
                bilan_audit_sb += f"\n📊 [{nom}] " + (bilan_lines[-1] if bilan_lines else "100 % VERT")

    shutil.rmtree(sb, ignore_errors=True)

if erreurs:
    msg = "❌ EXÉCUTION BLOQUÉE PAR LE SAS v4 :\n\n• " + "\n• ".join(erreurs)
    open(LOG_FILE, "w", encoding="utf-8").write(msg)
    subprocess.run(["zenity", "--error", "--title=🛑 Sas IA v4 — Erreur Détectée", "--text=" + msg, "--width=560"])
    sys.exit(1)

noms_c = ", ".join(n for n, _, _ in cibles) or "Système général"
ok_msg = f"✅ 100 % VALIDÉ EN BAC À SABLE (/tmp) !\nCibles : {noms_c}{bilan_audit_sb}\n\nExécuter maintenant sur ton vrai dossier ?"
if subprocess.run(["zenity", "--question", "--title=🛡️ Sas IA v4 — Prêt à Exécuter", "--text=" + ok_msg, "--width=540"]).returncode == 0:
    rapport = [f"=== RAPPORT EXÉCUTION SAS IA v4 ({datetime.now().strftime('%d/%m/%Y %H:%M:%S')}) ===", f"Cibles : {noms_c}", ""]
    for nom, c_dir, aud in cibles:
        if os.path.isdir(os.path.join(c_dir, ".git")):
            subprocess.run(["git", "-C", c_dir, "add", "-A"], stderr=subprocess.DEVNULL)
            subprocess.run(["git", "-C", c_dir, "commit", "-m", "Snapshot avant SAS IA v4"], stderr=subprocess.DEVNULL)
            rapport.append(f"📸 [{nom}] Snapshot Git effectué.")
    r_real = subprocess.run(["bash", "-c", cmd_corr], capture_output=True, text=True)
    rapport.append(f"\n--- SORTIE EXÉCUTION (Code={r_real.returncode}) ---")
    rapport.append((r_real.stdout + "\n" + r_real.stderr).strip())
    for nom, c_dir, aud in cibles:
        if aud and os.path.exists(os.path.join(c_dir, aud)):
            r_aud_real = subprocess.run(["python3", aud], cwd=c_dir, capture_output=True, text=True, timeout=45)
            clean_real = re.sub(r"\x1b\[[0-9;]*m", "", r_aud_real.stdout + "\n" + r_aud_real.stderr)
            rapport.append(f"\n--- BILAN AUDIT RÉEL [{nom}] ---")
            rapport.append(clean_real.strip())
    full_txt = "\n".join(rapport)
    open(LOG_FILE, "w", encoding="utf-8").write(full_txt)
    subprocess.run(["zenity", "--text-info", "--title=📋 Journal Réel d'Exécution (Copiable)", "--filename=" + LOG_FILE, "--width=780", "--height=500"])
