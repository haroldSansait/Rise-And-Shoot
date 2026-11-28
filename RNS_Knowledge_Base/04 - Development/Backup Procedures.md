---
tags: [development, backups, git, safety]
updated: 2026-11-28
---

# Backup Procedures

## 1. Pre-Edit Git Checkpoint (Windows PowerShell)
Run before any major feature sprint or Neon multi-file edit:
```powershell
git status
git add .
git commit -m "checkpoint: <working feature description>"
```

## 2. Local ZIP Snapshot (Before Risky Refactors)
Keep dated milestone zips outside the active folder (e.g., `../backups/rise_and_shoot_YYYY-MM-DD_HHMM.zip`):
```powershell
Compress-Archive -Path .ise_and_shoot\* -DestinationPath ..ackupsise_and_shoot_$(Get-Date -Format 'yyyy-MM-dd_HHmm').zip
```

## 3. Clean-Copy Submission Verification (Mandatory Before Dec 13)
Directly from Slide 18 of the course timeline:
1. Build final `rise_and_shoot.zip` containing all `.py` files, `assets/` (with `CREDITS.txt`), and `README.md` (exclude `__pycache__/`, `.git/`, `.venv/`, and temporary previews).
2. Copy `rise_and_shoot.zip` to a completely fresh folder (e.g., `C:\Temp\CleanTest\`).
3. Unzip it and run `python main.py`.
4. Confirm **zero missing file errors**, every sprite/sound loads, locks work, Levels 1–5 play cleanly, Boss fight reaches Victory, and Quit exits cleanly.

Related: [[Mandatory Rules]] · [[Project Timeline and Milestones]] · [[Testing and Code Analysis Checklist]]
