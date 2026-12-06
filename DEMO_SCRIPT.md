# FAULTLINE — Two-minute video

Record your actual app, not a mockup. Before recording, use a real authorised model, preserve results and hide credentials. Set browser zoom to 90–100% (Ctrl+0 resets), not the tiny page zoom used in the previous screenshot. Open the two-diagram comparison. You can record an actual live trial in advance if latency is too high; explicitly call it a recorded real experiment.

**0:00–0:15 — Problem**
"A visual AI model may read a diagram confidently while missing the one connection that changes its meaning. FAULTLINE is a visual task factory that turns such mistakes into reproducible evaluation evidence."

**0:15–0:40 — Live generation and verification**
Show seed 42, reachability, level 2. Click Generate challenge. Show both original and counterfactual, hide answers, ask whether I can reach D. Reveal oracle and highlight the reversed connection. "Two independent graph algorithms and a raster arrow check establish the answers without an LLM."

**0:40–1:00 — Actual evaluation**
Run four image trials or show the previously recorded actual four results for this seed. Point to model response vs oracle. If the model returns YES to both original and modified graphs, explain the actual incorrect original result. If it does not, show the results honestly. Four images are one experimental group, not a general model ranking.

**1:00–1:25 — More than one task**
Generate Single-link resilience or Round-trip connectivity at level 3. Show the changed link and critical-link/return-path evidence. Explain why the task tests a different reasoning capability. Show diagnostic probes or a recorded reduction if actually available; do not claim reproduction without the trace. Use the history and actual observed performance chart if you have results across levels.

**1:25–1:50 — Reproducibility**
Toggle Exact model input to show that highlights are not sent to the model. Export all evidence. Show the archive's tasks.jsonl, results.jsonl, report.json, and reductions.json when present. The separate sample dataset contains 60 generated and validated tasks across five families; it does not contain live model findings.

**1:50–2:00 — Impact**
"FAULTLINE is built for AI evaluation engineers: generate the test, prove the answer, record the failure, and reuse the evidence when models change. Our current research domain is synthetic directed signal networks."
