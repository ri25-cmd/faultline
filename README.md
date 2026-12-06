# FAULTLINE 0.3 — Visual failure discovery & regression evidence

Track 2 / Visual Problem & Model Evaluation, Innodata AI Hackathon 2026. FAULTLINE generates controlled visual questions, calculates the reference answer independently, evaluates authorised multimodal models, and exports failures as reusable evaluation evidence. The test model is not the oracle.

## Run on Windows
Extract into a new folder. Stop the previous server with Ctrl+C. Open CMD in the new `faultline` directory (the folder containing `requirements.txt`). If your existing virtual environment is still active, you may reuse it:

```bat
python -m pip install -r requirements.txt
python -m faultline serve
```

Alternatively run `START_WINDOWS.bat` to create and use a dedicated virtual environment. Open http://127.0.0.1:8000 and hard-refresh with Ctrl+F5. The API credentials are inherited from the same CMD session. If a new session is used, configure them again. Keep the application bound to loopback; do not expose it publicly with private API credentials.

## Live models
Use the exact organiser-authorised provider/model/endpoint, or the model that already worked in your previous run. Keep the key private. Example for an authorised Gemini model:

```bat
set FAULTLINE_PROVIDER=gemini
set FAULTLINE_MODEL=YOUR_WORKING_MODEL_ID
set FAULTLINE_API_KEY=YOUR_PRIVATE_KEY
python -m faultline serve
```

Adapters support native Gemini generateContent, Anthropic Messages, and OpenAI-compatible Chat Completions. Use `FAULTLINE_API_URL` only if a custom full endpoint is required; clear it (`set FAULTLINE_API_URL=`) when returning to native APIs. Status `configured` means variables exist; only a successful trial proves access. API failures do not count as model errors. All actual responses persist in `evidence/live-history.jsonl` by default. Never expose API keys in source, screenshots, recordings or archives. Check quotas and event rules before making calls.

## Best demo path
1. Open seed 42, reachability, L2. Compare the original and counterfactual in Layout A. The original is unreachable and the modified graph has I → G → D. Reveal the oracle only after asking the judge to inspect the diagrams.
2. Run four image trials using your working model. Show actual outcomes; the exact model input toggle and PNG links reveal the unannotated images submitted to the API. Never claim that a failure is reproducible unless a repeated trial supports it.
3. Reveal the evidence. Select a failed variant, then run diagnostic baselines or bounded failure reduction if the budget permits.
4. Select Single-link resilience or Round-trip connectivity, L3, generate another challenge, and run four trials. These are different reasoning capabilities, not just cosmetic changes. If time permits, run a difficulty sweep (12 image calls at L2–L4). The history table and observed-performance chart use actual recorded responses only.
5. Export all evidence using the top-right button. The ZIP includes independently verified task PNGs, metadata, actual API responses and model summaries, and any recorded reduction traces. A new 60-task sample archive is included separately with no model responses.

## CLI and tests
```bat
python -m pytest -q
python -m faultline generate --seed 42 --count 15 --difficulty 3 --out generated.zip
python -m faultline evaluate --seed 42 --count 3 --difficulty 3 --probes image --out pilot.zip
python scripts/summarize_evidence.py pilot.zip
```
Use `scripts/run_evidence.py` for a pilot that saves its archive after every group. The number of API calls equals 4 × groups × probes; use a small pilot before a large run. Export the original app's evidence separately if you need to preserve previously recorded live trials. This upgrade cannot read your previous app's in-memory results automatically.

## Scientific methodology
Five genuinely different reasoning families: directed reachability, shortest directed path, count of reachable units, round-trip connectivity, and survival of every possible single-link removal. A group contains a base topology and one answer-changing link edit, each rendered in two answer-preserving layouts. Advanced families include nonuniform spatial layout changes at L2–L4. Two independent solvers must agree: graph traversal and Floyd–Warshall/transitive closure. Raster arrow recovery validates the expected edges using known geometric anchors, and a second solver verifies the recovered topology. This is a targeted renderer integrity check, not a general image parser or proof of human readability. Display overlays and witness paths are separate from neutral model-input PNGs. Each successful image call records the exact input PNG SHA-256 hash.

Image-only, structured-graph, and question-only probes are independent API requests. Differences between probes are diagnostic evidence, not a causal proof of internal model cognition. Pair accuracy requires both responses to be correct, not just that answers change or stay the same. Joint reliability requires all four matched answers to be correct. Repeated trials are included in per-image accuracy; matched-pair metrics use the last recorded response for each variant. A difficulty sweep is descriptive, not an estimated population threshold. Reduction uses bounded greedy edge deletion, verifies the original failure again, and rechecks a smaller candidate. It is not guaranteed globally minimal.

## Docker (not run in packaging environment)
```bat
docker build -t faultline:submission .
docker run --rm faultline:submission python -m pytest -q
docker run --rm -p 127.0.0.1:8000:8000 -e FAULTLINE_PROVIDER -e FAULTLINE_MODEL -e FAULTLINE_API_KEY faultline:submission
```
For a custom endpoint add `-e FAULTLINE_API_URL` only when required. Mount a writable volume for `/app/evidence` if retaining container records. Do not put secrets in the image.

## Limitations and compliance
This is a synthetic signal-network research prototype, not a real industrial P&ID or safety certification system. No claims of clinical, industrial or commercial deployment are made. The added families and UI were implemented in this package, but live API calls require user-provided credentials and the environment blocks browser navigation. Local Docker execution is unverified. The included sample data and test logs are real generation and validation outputs, not real model findings. Test doubles are confined to automated tests; none are included as research evidence. Complete a live run, export its archive, generate findings and record the walkthrough before submission. Confirm Track 2 in the portal and inspect its official template: the participant guide labels designated repositories and Harbor as Track 1 requirements, but the submission portal wording is ambiguous. This package does not clone a Track 1 starter repository.

Sources: Innodata AI Hackathon official page (https://hack2skill.com/event/innodata); participant technical guide supplied by organiser; Innodata's visual reasoning research (https://innodata.com/visual-reasoning-vlm-benchmark/). Implementation tools: Python, Pillow, requests, FastAPI, Uvicorn, pytest, httpx, HTML/CSS/JavaScript, and ChatGPT/Codex assistance. Declare any additional tools and actual model IDs used.
