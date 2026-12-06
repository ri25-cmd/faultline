# Submission checklist — FAULTLINE v0.3

1. Confirm the portal accepts Track 2, and download/check the mandatory template. The guide assigns Harbor and starter repositories to Track 1; do not claim that this project satisfies Track 1.
2. Preserve any actual prior experiment exports. This build is based on the supplied source ZIP, not local Codex changes. Do not overwrite a newer local copy.
3. Stop old server, extract this ZIP, run the new app in the CMD session with your working API configuration. See README.md.
4. Run a real four-image group at seed 42; run another family if time allows. Export all evidence. The sample 60-task ZIP contains generation/validation only. Actual model evaluation is mandatory for Track 2.
5. Copy the exported live ZIP to the project `evidence` folder and run `python scripts/summarize_evidence.py evidence\faultline-live-evidence.zip` to create a findings report. If there is no actual failure, do not fabricate one. If there is only one observed failure, do not claim it is reproducible.
6. Run local tests and inspect UI. Dockerfile is provided but Docker execution was not verified during packaging. Record the walkthrough using DEMO_SCRIPT.md. Keep credentials private.
7. Submit the complete runnable source, sample task outputs, actual model evaluation archive, findings and validation evidence, technical report and video/link in the official template. Do not include .venv, keys, .env, caches or unneeded files. Submit before 11:59 PM IST, December 6, 2026, per the participant instructions.
