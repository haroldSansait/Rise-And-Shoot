---
tags: [development, rules, guardrails, mandatory]
updated: 2026-11-28
---

# Mandatory Rules & Guardrails

Every team member and AI assistant (**Neon**) MUST obey these hard rules with zero exceptions.

## 1. Course Technical Constraints
1. **Runtime Imports Only:** Game files (`main.py`, `settings.py`, `menu.py`, `level.py`, `boss.py`, `screens.py`) may ONLY import `pygame` and Python standard library modules (`os`, `math`, `random`, `sys`).
2. **2D Only:** Pure 2D Pygame rendering.
3. **Zero Copy-Pasted Levels:** `level.py` MUST be written once and reused for Levels 1–5 via config data in `settings.py`.
4. **Delta Time (`dt`) Everywhere:** All movement, cooldowns, trap cycles, and sprite animations MUST scale by `dt`.
5. **Load Once Before Loop:** All images and sounds load once at startup using `os.path.join` and `.convert()` / `.convert_alpha()`.
6. **Full Code Comprehension:** Every team member must be able to explain every line submitted during the Instructor Code Analysis and live demo. No black-box magic code.
7. **Licensed Assets Only:** Original art/SFX or OpenGameArt (`CC0`, `OGA-BY`, `CC-BY`) fully listed in `assets/CREDITS.txt`.

## 2. Engineering & Change-Control Guardrails
1. **Pre-Edit Backup Rule:** Before any major refactor or multi-file edit, create a clean Git commit or zipped backup snapshot (see [[Backup Procedures]]).
2. **Manual Git Discipline:** Never let an AI agent force-push, hard-reset, or overwrite branches automatically. All `git add`, `git commit`, and `git push` commands are reviewed and executed manually in PowerShell.
3. **Surgical Scope Only:** Neon edits ONLY the files explicitly requested in the current task. No unsolicited rewrites of working screens.
4. **Canonical Docs Stay Synced:** After any authorized design, balance, or architecture change, update the relevant note in `RNS_Knowledge_Base` and log it in [[Implementation Logs]].
5. **Feature Freeze Honored (Dec 8):** Starting Tuesday, December 8, NO new features—bug fixes, polish, playtesting, and video recording only.

Related: [[AI Agents and Tools]] · [[Backup Procedures]] · [[Testing and Code Analysis Checklist]]
