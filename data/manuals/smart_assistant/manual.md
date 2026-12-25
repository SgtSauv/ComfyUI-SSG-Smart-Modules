<p align="center"><img src="web/assets/module_images/ssg_smart_assistant.png" alt="SSG Smart Assistant"></p>

# SSG Smart Assistant


**SSG Smart Assistant** is the wireless AI co-pilot and quality-control supervisor built specifically for an SSG workflow. Type or speak to it in everyday English and it checks your renders as they run, catches glitches or overlapping characters early, spots misconfigured model or LoRA settings, builds prompts in the right style for your active model, and controls your SSG nodes without manual clicking.

Because it is designed around the SSG workflow, there is no standalone mode and no cables to connect. Toggle it on or off from the **`A`** button on the **SSG Smart HUD**—it stays completely idle when unused and works with either a local or remote Ollama server. That **`A`** button stays **dimmed and disabled** unless **Model Omnibus**, **LoRA Toolbox**, **Lip Service**, and **Hold My Beer** are all present and active on the lane. See the Master Manual (`data/manuals/manual.md`) for general SSG workflow basics.

---

## Node Face & Floating Live Chat Panel

The node face gives you compact, at-a-glance supervision controls:

- **Top Bar:**
  - **⚙ Advanced Settings:** Opens the full 3-tab modal (**Advanced Settings**, **Co-Pilot Chat**, **Log Viewer**).
  - **[👁] Eye Toggle Button:** Pops out or closes the floating **Live Chat DOM panel** so you can keep a movable chat window open right over the canvas while working. Its open/closed layout persists on the node.
  - **● ARMED / ⊘ BYPASS:** Master power toggle for active supervision.
- **Status Banner:** Live state readout (`ARMED`, `INSPECTING`, `WARN/BYPASS`, `ERROR`, `IDLE`) showing your active mode and stage depth.
- **2×2 Quick Control Grid:**
  - **Stage Depth:** Cycles `Pass 0 Only` → `Pass 0 + Detailer` → `Full Pipeline`.
  - **Prompt Enhance:** Cycles `Off` → `Audit & Fix` → `Enhance + Audit`. When **SSG Lip Service** has its procedural Generator armed, this automatically displays **`OFF (GEN ARMED)`** so your rolled prompts are protected while visual QC remains active.
  - **Strictness:** Cycles `Lenient` → `Balanced` → `Strict`.
  - **Max Retries:** `−` / `+` stepper setting the automatic Pass 0 self-healing retry budget.
- **Live Console Feed:** Auto-scrolling readout pinned along the bottom of the node showing audits, spatial pin adjustments, captured errors, and executed commands.

---

## Co-Pilot Chat, Voice & Optional Web Relay

Open **`💬 Co-Pilot Chat`** in the modal (or pop out the floating Live Chat panel via **`[👁]`**) to converse with your workflow and issue plain-English commands.

### Quick-Fill Chips
A row of one-click chips sits above the composer:
- **`Commands`** *(highlighted auto-run chip)*: Immediately runs `Show command list` to print available commands without making you click Send.
- **Fill-and-edit chips:** `Ref Sheet`, `Mugshot Edit`, `Lock Vault`, `A/B Lane Battle`, `Cast Setup`, `Draft Mode`, `Full Finish`, `Translate Prompt`, `Find LoRA`, `Design Mode`, `Run Mode`, and `Refresh Index`.

### Controls & Safety Features
- **Include Bus Context:** Attaches your live model, LoRA roster, and workflow settings to chat turns.
- **Clear Chat:** Clears the active chat history and stops any spoken playback.
- **Push-to-Talk Mic (🎙) & Send ▶:** Click the mic to speak a command, or type and press `Enter` to send.
- **🔊 Voice Reply (ON / OFF):** Works **out of the box** with **Browser Default** TTS/STT (zero external server required). Optionally switch to any **OpenAI-compatible TTS/STT server** by configuring **`voice_server_url`**, **`voice_api_key`**, and **`voice_name`** in **`⚙ Advanced Settings`**.
- **🎙 Open Mic (ON / OFF, Default OFF):** Leave **OFF** when using open speakers without echo cancellation so playback never triggers the mic (Push-to-Talk and typing remain fully active). Turn **ON** with a headset or echo cancellation for continuous listening and **barge-in**—speaking while the assistant talks immediately interrupts playback so you can reply naturally during multi-step confirmations.
- **Optional Browser Voice Relay (`/ssg/assistant/voice`):** An optional built-in ComfyUI web route you can open in any browser if your desktop lacks a microphone (no external companion app is required).
- **Undo Last Edit:** Say or type an undo command to roll back the last prompt, chip, or LoRA edit performed by the assistant.
- **Confirmation-Gated Fix-It Bundle:** When you report a problem (such as a washed-out or fried image), the assistant diagnoses your live settings against local metadata and Model Matrix rules, then presents a **`🔧 Confirm & Apply Fix-It Bundle`** button instead of silently overwriting your setup.
- **Casual Intent & Clarify-Before-Guess:** Understands everyday phrasing (for example, asking for a sharper face or moving a character to the left or right). When a target box or asset match is ambiguous, the assistant asks a quick clarifying question instead of guessing.


---

## Run Mode vs. Design Mode & External Ollama Server Support

Inside **`⚙ Advanced Settings`**, point **`ollama_url`** to **any reachable Ollama server**—it does **not** have to run on the same machine as ComfyUI. Leave the default **`http://127.0.0.1:11434`** for a local install, or enter a LAN / remote Ollama server URL (for example, another GPU box on your network).

You can assign two independent model tags (**`ollama_model`** and **`design_model`**) for separate roles:

- **Run Mode (`ollama_model` — CPU / Zero VRAM):** Fast command router and prompt/vision supervisor that keeps GPU VRAM free for image generation. Uses your configured 4B Run Mode model with configurable CPU thread tuning (`physical`, `balanced`, `max`) and optional post-call RAM sweeps (`keep_alive: 0`).
- **Design Mode (`design_model` — VRAM):** Optional conversational co-pilot using any Ollama model tag you assign (recommended **8B–9B class**, such as `qwen3-vl:8b` or `qwen3.5:9b`) for deeper brainstorming, RAG lookups, and generation diagnosis while ComfyUI is idle.
- **Automatic Swap & Recovery:** When **Auto-Swap on Queue** is enabled, queueing a ComfyUI render automatically unloads every VRAM-resident Ollama model (`keep_alive: 0`) and drops back to Run Mode so ComfyUI gets 100% VRAM. Once the queue returns to idle—or recovers after a crash or boot—Smart Assistant cleanly restores Design Mode and warms the configured model back up.

### Token Limits & Chat Freedom
Smart Assistant enforces generous context (`num_ctx`) and output (`num_predict`) ceilings tailored to each execution tier so conversational replies and multi-character prompts finish cleanly without cutting off mid-thought or leaking raw thinking text:

- **Run Mode (Small Model · CPU / Zero VRAM):** `num_ctx = 4096`, `num_predict = 1024` for Co-Pilot chat (`num_predict = 512` for automated prompt enhancement and VLM audit helpers). Plenty of room for free-form multi-paragraph typing, quick Q&A, single/multi-character prompt drafts, and fast pipeline commands while ComfyUI is actively generating.
- **Design Mode (Large Model · GPU VRAM):** `num_ctx = 8192`, `num_predict = 2048` for Co-Pilot chat. Supports long back-and-forth brainstorming threads, multi-character regional staging plans, detailed Fix-It diagnosis reports, and rich prompt breakdowns with full bus/RAG context attached.

### 4-Bucket Automatic Model Routing (ComfyUI Busy vs. Idle Aware)
Before running a Co-Pilot turn, Smart Assistant checks **two gates** — whether a large Design model (`design_model`) is configured and opted in, and whether ComfyUI's queue is currently busy (`queue_running > 0` or `queue_pending > 0`) or VRAM is locked — then routes your request through a 4-bucket policy while strictly honoring the VRAM hard cutoff guard:

> **Important (Small-Model-Only vs. Dual-Model Opt-In):** Some Assistant functions (deep generation diagnosis, complex Fix-It Bundle synthesis, and architecture/manual deep-dives) are **unavailable when running a small model only**. To unlock full functionality, opt in to run **both** the small (`ollama_model`) and large (`design_model`) models as needed in **`⚙ Advanced Settings`**.

| Bucket | When Idle | When Busy / Small-Only | Examples |
| :--- | :--- | :--- | :--- |
| **Always Small** (`always_small`) | Runs immediately on small CPU model. | Runs immediately on small CPU model (no extra prompt). | UI toggles, Smart Vault lock/unlock, undo, clear, command list, quick status, basic presets. |
| **Always Large** (`always_large`) | Runs on large Design model (blocked if no `design_model` configured). | **Busy:** Tells you this needs the large model and asks you to wait until ComfyUI finishes.<br>**Small-only:** Blocked cleanly until a `design_model` is configured. | Deep generation diagnosis, complex Fix-It Bundle synthesis, RAG architecture/manual deep-dives. |
| **Prefer Large → Fallback Small** (`prefer_large_fallback_small`) | Routes automatically to large Design model. | **Busy (dual-model):** Asks you to confirm running on the small model now or waiting.<br>**Small-only:** Runs immediately on small model. | Creating/rewriting prompts, multi-character staging plans, dialect translation. |
| **Prefer Small → Upgrade Large** (`prefer_small_upgrade_large`) | Automatically upgrades to large Design model when configured. | Runs immediately on small model with no extra prompt. | Casual Q&A, quick LoRA/asset recommendations, short tweaks, Mugshot edit routing. |

### Push to Lip Service Safety
The **`⚡ Push to Lip Service`** action button only appears on assistant replies that actually include a structured prompt proposal (`positive`, `negative`, or `regional` payload). Plain conversational replies, status notices, deferred messages, and error responses never display the button and can never dump raw chat text into **SSG Lip Service**.

Other settings cards in **`⚙ Advanced Settings`** let you:
- Toggle **Secondary VLM Verification**, **Chest Pin Auto-Adjust**, **Z-Depth Plane Auto-Swap**, **Catfishin' Auto-Routing**, and **Physics / Ground-Clipping Sanity Checks**.
- Configure **Voice Provider** (`Browser Default` or `Custom OpenAI-Compatible TTS/STT`), **`voice_server_url`**, **`voice_api_key`**, **`voice_name`**, and **Voice Auto-Reply**, plus test connectivity.
- View status and trigger a refresh on the **Local Asset Index**.

---

## Built-In Smart Engines & Tools

### Reference Sheets (Custom 1–6 Angles + Optional Copycat Test)
* **Angles & Output:** Ask for a full 6-angle turnaround or any custom 1–6 angle subset by count or name (`front`, `3/4`, `side profile`, `rear`, `waist-up happy`, `close-up stern`). Prompts pull from preset dialect buckets (`danbooru_tags`, `sdxl_prose`, `dit_prose`, or `dual_clip`) and save to `ComfyUI/output/ref_sheets/<SafeName>_<MMDD>/`.
* **Optional Auto-Copycat Test:** When **Auto-Copycat** is active and required weights are present, finished angles load into Copycat automatically and Smart Assistant offers a follow-up prompt to run a Copycat test render.

### Mugshot Edit Routing
Plain-English edit requests route directly into **SSG Mugshot**:
- **Pose Match → Puppeteer** (extracts pose, bypasses Copycat).
- **Subject / Directional Removal** (segments the target person/side, locks Smart Vault, prepares background-fill inpaint).
- **Combined Multi-Step Edits** (chains subject extraction, outfit swap, and/or background swap in ordered steps).
- **Single-Region Inpaint** (background-only or outfit-only).
- **Default Face-Lock → Copycat** (preserves facial identity, bypasses Puppeteer).

### Generator & Smart Asset Loading
Ask to load checkpoints, grab character LoRAs into Global or Regional stacks (with automatic non-overlapping regional boxes), pick themes by name or vibe, set SFW/NSFW rating, choose a base medium, or run a random batch. Smart Assistant fills in missing generator choices while keeping sampler, CFG, lens, and Model Matrix controls untouched.

### Dialect-Aware Prompt Compiler
Converts prompts into your active model family's dialect, routes camera/medium/framing/lens phrases straight into **Lip Service** Global Canvas selector chips, deduplicates active LoRA triggers and chip-emitted tags so phrases never repeat, and respects **Hard Generator Protection** when the Generator is armed.

### Local Asset Index, RAG Lookups & Diagnosis
- **SQLite Metadata Asset Index:** Incrementally indexes checkpoints, LoRAs, diffusion models, and embeddings by reading only `.safetensors` JSON headers and paired sidecars (zero tensor weight loading).
- **Assistant Knowledge Library (`data/assistant_kb/` + `lookup_ssg_help`):** An offline, mtime-cached library of concise troubleshooting and tuning cards covering the core Pack 2 modules (with automatic heading-chunked fallback across `data/manuals/**/*.md`). Ask how a control works, why a problem happens, or what settings to try—best paired with an **8B–9B class local model** in Design Mode—and Smart Assistant calls `lookup_ssg_help` alongside live Model Matrix specs before replying.
- **On-Demand RAG Lookups:** Queries exact Model Matrix guardrails, live loaded rig state, SSG node documentation, and `lookup_ssg_help` knowledge cards on demand before answering.
- **Local + Civitai Diagnosis:** Checks active settings, triggers, weights, and family compatibility against local sidecars, headers, and optional Civitai API lookup when diagnosing poor outputs.

### Log Viewer
The **`📜 Log Viewer`** tab browses permanent hierarchical Date / Hour Markdown logs covering staged audits, self-healing retries, global execution errors, and executed commands, with single-log deletion and clear-all controls.

---

## Technical Reference

- **Core Files:** `modules/smart_assistant.py`, `modules/assistant_asset_index.py`, `modules/assistant_design_tools.py`, `web/js/ssg_smart_assistant.js` (node class: `SSGSmartAssistant`).
- **Command Engine Package (`modules/assistant_engines/`):**
  - `ref_sheet_engine.py` — 1–6 angle reference sheet planner, `data/presets/ref_sheet_angles.json` loader (4 dialects: `danbooru_tags`, `sdxl_prose`, `dit_prose`, `dual_clip`), Copycat readiness check & auto-load.
  - `mugshot_engine.py` — Pose match, subject removal, combined multi-step edit, single-region inpaint, and face-lock routing.
  - `generator_engine.py` — Smart model/LoRA search & loading, minimal Generator controls, theme vibe matching, and regional cast box builder.
  - `prompt_compiler_engine.py` — Standalone selector-first, dialect-aware prompt compiler with trigger/chip deduplication and two-way UI sync actions.
  - `model_router.py` — ComfyUI-queue-aware 4-bucket small vs. large model routing helper (`always_small`, `always_large`, `prefer_large_fallback_small`, `prefer_small_upgrade_large`).
  - `kb_lookup.py` — Offline mtime-cached `lookup_ssg_help` reader over `data/assistant_kb/*.json` with heading-chunked fallback search across `data/manuals/**/*.md`.
- **Persistent Files & Folders:**
  - Assistant Knowledge Library: `data/assistant_kb/*.json`
  - Config: `ComfyUI/user/ssg_suite/telemetry/assistant_config.json`
  - Asset Index DB: `ComfyUI/user/ssg_suite/telemetry/assistant_asset_index.sqlite`
  - Run Logs: `ComfyUI/user/ssg_suite/telemetry/assistant_logs/YYYY-MM-DD/HH/<timestamp>_run.md`
  - Reference Sheets Output: `ComfyUI/output/ref_sheets/<SafeName>_<MMDD>/`
  - Reference Sheet Presets: `data/presets/ref_sheet_angles.json`
- **Staged Supervision Hooks:**
  - **Pass 0 (`inspect_pass0`):** Prompt audit/enhance (clamped under Hard Generator Protection), YOLO cast count check, regional chest pin & Z-depth self-healing within `max_retries`, and optional VLM physics/sanity gate.
  - **Pre-Catfishin' (`inspect_pre_catfishin`):** Stage 2 anatomy gate (or combined deferred check on clean Pass 0 rolls) with Face/Hands/Feet detailer pass auto-routing.
  - **Pre-Spit Shine (`inspect_pre_spit_shine`):** Stage 3 final QC before high-resolution tiled upscaling.
  - **SSG Money Shot Sidecar Summary (`get_assistant_sidecar_summary`):** Returns concise per-lane audit lines for optional inclusion in SSG Money Shot sidecar reports.
- **Relative HTTP Routes:**
  - State & Control: `GET /ssg/assistant/state`, `POST /ssg/assistant/state`, `POST /ssg/assistant/mode`, `POST /ssg/assistant/idle`, `POST /ssg/assistant/undo`, `POST /ssg/assistant/snapshot/restore`
  - Chat, Commands & Prompting: `POST /ssg/assistant/chat`, `POST /ssg/assistant/command`, `POST /ssg/assistant/command_ack`, `POST /ssg/assistant/audit_prompt`, `POST /ssg/assistant/compile_prompt`, `POST /ssg/assistant/translate_prompt`
  - Ollama & Tools: `GET /ssg/assistant/ollama/models`, `POST /ssg/assistant/ollama/ping`, `POST /ssg/assistant/pull_model`, `GET /ssg/assistant/tools`, `POST /ssg/assistant/tool`, `GET|POST /ssg/assistant/diagnose`
  - Chips & Asset Index: `GET /ssg/assistant/chips/lip_service`, `GET /ssg/assistant/chips/catfishin`, `GET /ssg/assistant/index/status`, `POST /ssg/assistant/index/refresh`, `GET|POST /ssg/assistant/index/search`
  - Ref Sheets & Copycat: `GET /ssg/assistant/ref_sheets`, `POST /ssg/assistant/ref_sheets/load_copycat`, `POST /ssg/assistant/ref_sheets/copycat_test_pending`
  - Errors & Logs: `POST /ssg/assistant/report_error`, `GET /ssg/assistant/logs`, `GET /ssg/assistant/logs/read`, `POST /ssg/assistant/logs/clear`
  - Voice & Mobile Relay: `GET /ssg/assistant/voice`, `POST /ssg/assistant/tts`, `POST /ssg/assistant/stt`, `POST /ssg/assistant/voice/ping`

---

<p align="center"><span style="color:#DC2626">?░% ░i? %e░ ?░%t░% ░%s %?░e!</span></p>
