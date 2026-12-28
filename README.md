# SSG Smart Modules V4.1.4 for ComfyUI

[![GitHub](https://img.shields.io/badge/GitHub-Repository-181717?logo=github)](https://github.com/SgtSauv/ComfyUI-SSG-Smart-Modules)
[![Civitai](https://img.shields.io/badge/Civitai-Model_Page-0080FF?logo=civitai)](https://civitai.com/models/3093652/comfyui-ssg-smart-modules)
[![Civitai Red](https://img.shields.io/badge/Civitai_Red-Model_Page-E53935?logo=civitai)](https://civitai.red/models/3093652/comfyui-ssg-smart-modules)
[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Donate-orange?style=flat-square&logo=buy-me-a-coffee)](https://www.buymeacoffee.com/sgtsauv)

**SSG Smart Modules** is a modular control-panel pack for ComfyUI that turns sprawling node graphs into clean, compact workspaces. Every pipeline module keeps its controls separate from the wires, puts everyday toggles on a slim node face, opens deeper tools inside full-screen panels, and lets modules share model and prompt knowledge automatically over five isolated lanes.

> **Required Dependency:** Install **ComfyUI-SSG-Smart-Suite (Pack 1)** (`SgtSauv/ComfyUI-SSG-Smart-Suite`) alongside this pack. Pack 1 provides the **SSG Smart Socket**, **SSG Smart Router**, and **SSG Smart HUD**.

---

> **A Note from SgtSauv**
>
> This pack started with the exact same goal as **SSG Smart Suite**: getting rid of the wires.
>
> I hit a wall of friction with how ComfyUI workflows are normally put together. Watching people share massive, all-in-one graphs, I couldn't understand why you had to fight through a wall of spaghetti and scroll for miles just to tweak a single setting, or drop five separate nodes just to load one model with its CLIPs, VAE, and Audio VAE. And with Nodes 2.0 breaking older folder-tree add-ons, hunting through 7,000+ models in flat directories was a nightmare.
>
> My goal is purpose-built modules that group what actually belongs together, keeping node faces slim with just the quick controls you need, pushing heavy-duty dials into clean DOM modals, condensing wiring onto Smart Sockets, and putting quick-access controls right in the **SSG Smart HUD**. I wanted my canvas to look like the picture in my head: a fine-tuned machine, not a pile of spaghetti and Legos.
>
> Along the way, **BeMyHero**'s random prompt generator on Civitai sparked a simple question: *why can't the generator roll everything for you?* That idea sits right at the heart of this pack, built 100% native for ComfyUI (Nodes 2.0 ready while keeping Classic compatibility) so things stay fast, intuitive, and genuinely fun to use.

> **Help Shape the Next Few Weeks**
>
> V4.0 is a ground-up rethink of how ComfyUI workflows come together—built to run as a complete daily-driver suite, with a lot of ideas you won't find in a typical custom node pack. I'll be actively refining and tightening edge cases across the ecosystem over the next few weeks as more real-world rigs and workflows hit it.
>
> Whether you're running the wireless multi-pass engines and built-in regional stage, pushing tools like **Puppeteer**, **Choreographer**, and **Copycat**, pairing **Smart Assistant** with Ollama, or controlling runs from the **Mobile Companion** (`/ssg/mobile`), feedback and bug reports on **Civitai** or **GitHub** go a long way in keeping everything sharp.

---

## News

* **ComfyUI Registry & Manager Status:** We are currently working through an issue getting the pack unflagged and accessible through the ComfyUI Registry and ComfyUI Manager, and are actively working to get it resolved.
* **Theme Deck & Generator Overhaul:** We are doing a complete overhaul of the generator's theme decks and how the generator processes random rolls—moving to a much cleaner, more capable system.
* **Puppeteer & Copycat Fine-Tuning:** Both the **Puppeteer** and **Copycat** nodes are actively being fine-tuned.
* **Upcoming Puppeteer Pose Packs:** Separate downloadable pose packs for **Puppeteer** are planned as soon as time allows.

---

## What's New in V4.1.4

* **Self-Contained Cleanup:** Removed legacy external integration hooks and environment-variable overrides so the pack stays strictly standalone.
* **Cleaner Local Logging:** Standardized internal logging to ComfyUI's `user/ssg_suite/logs` directory.
* **Mobile & Assistant Polish:** Streamlined mobile queue endpoints and Smart Assistant unload handling for standalone setups.
* **Docs & Layout Cleanup:** Reorganized release notes into a single brief summary up top with full changelogs moved to **Version History** at the bottom.

---

## Core Ideas at a Glance

* **Clean Canvas Wiring:** Standard pipeline modules pair with an **SSG Smart Socket** (`target_socket`) that grows the exact pins each module needs—keeping your workflow tidy whether you drop one module into a standard ComfyUI graph or build an entire SSG pipeline.
* **5-Lane Bus (`B1`–`B5` & `B0` Parked):** Run multiple independent pipelines in one graph without settings colliding.
* **A–E User Save Banks:** For modules with savable settings, create **as many save profiles (JSONs) as you want** per module and load **up to 5 separate profiles at once** into the top-center **`A`–`E`** user save banks inside the DOM modal for instant hot-swapping.
* **Standalone-Only & SSG-Only Wireless Tools:** **Model Audition** and **LoRA Audition** run completely standalone with zero sockets required; **Smart Assistant** runs wirelessly inside SSG workflows from the **`A`** button on the **SSG Smart HUD**.
* **Mobile Ready:** Open **`/ssg/mobile`** on your phone (with ComfyUI listening remotely) to control a full 7-step image pipeline, queue batches, browse renders with `.txt` recipe reports, and read documentation via **`/ssg/docs`**.

---

## Module Lineup

[![SSG Smart Modules Full Pipeline Overview](web/assets/module_images/readme_hero_1s.png)](web/assets/module_images/readme_hero_1.png)

### Core Pipeline Modules (Smart Socket; Standalone or Bus)
* **SSG Model Omnibus** — Universal 6-slot loader (`MODEL`, `CLIP 1–3`, `VAE`, `AUDIO`) with Split-Pane Tree Explorer, variant badges, sidecar seeding, guardrails, and pairing memory. *(Video-Ready)*
* **SSG Lip Service** — Prompt desk, 6-box regional stage, Build-a-Bae Lab, randomized generator, floating **Live Prompt Compile** panel, token meters, and live LoRA trigger mirroring. *(Image-Only)*
* **SSG LoRA Toolbox** — 3-tier LoRA stacker (`Global`, `Regional`, `Detailer`) with 3-tier picker, node-face `(i)` Quick-HUD, drag-and-drop transfers, trigger mirroring, and LTX multi-track sliders. *(Video-Ready)*
* **SSG Mugshot** — Image/folder-batch loader with Mask Studio (brush/eraser, BiRefNet, ATR + SAM 3 / SAM 2.1, Point-Snap) and tiled VAE latent packing. *(Video-Ready)*
* **SSG Copycat** — 4-category multi-reference deck (`Global` + `Regional 1–6`) with Mode B turnaround default and Mode A regional sync badges. *(Image-Only)*
* **SSG Puppeteer** — Multi-slot ControlNet stacker and 6-box pose-blocking canvas with Union top-pinning, pose library, and Lip Service box mirroring. *(Image-Only)*
* **SSG Choreographer** — Standalone-first video ControlNet preprocessor, smart scene/motion chunker (`4n+1`/`8n+1`), VRAM meter, synced WAV slicing, and permanent disk cache. *(Video-First)*
* **SSG Hold My Beer** — All-in-one image sampler & VAE decoder with Matrix defaults, FlowMatch/PAG/NAG controls, Multi-Pass Silhouette inpainting, Hi-Res pass, and VRAM cleanup. *(Image-Only)*
* **SSG Catfishin'** — 7-pass automatic YOLO detailer (`Face` + `Eyes`, `Hands`, `Feet`, `Hair & Head`, `Clothing`, `Anatomy`) with Beauty Salon deck and anime/realism auto-sniffers. *(Video-Ready)*
* **SSG Spit Shine** — Tiled upscaler (`OFF`/`2K`/`4K`/`8K`), darkroom color grader, 20 Quick Chips, `.cube` LUTs, halation, grain, letterbox, and live wipe preview. *(Video-Ready)*
* **SSG Money Shot** — Image/video saver & preview vault with nested tokens, metadata scrubbing, optional post-save RAM/VRAM cleanup toggles, and `.txt` sidecar reports. *(Video-Ready)*

[![SSG Smart Modules Companion & Standalone Modules](web/assets/module_images/readme_hero_2s.png)](web/assets/module_images/readme_hero_2.png)

### Wireless Decks & Companion Tools
* **SSG Model Audition** *(Standalone-Only)* — Side-by-side checkpoint bake-off and safe `_Quarantine/` culling deck (`Lane 98`).
* **SSG LoRA Audition** *(Standalone-Only)* — Duplicate Character LoRA cluster tester against a single reference checkpoint with safe `_Quarantine/` sweeps (`Lane 97`).
* **SSG Smart Assistant** *(SSG-Only)* — Wireless CPU-only Ollama supervisor with 3-stage QC, Co-Pilot floating Live Chat panel, voice support, and Date/Hour Markdown logs.
* **SSG Build-a-Bae (DNA Lab)** — Parametric character designer built into **Lip Service** compiling clean positive-only descriptions across 4 dialects.
* **SSG Mobile Companion (`/ssg/mobile`)** — Touch-friendly 7-tab phone web app with read-only desktop bank loading, isolated `Lane 98` execution, and integrated **`? Docs`** viewer.

---

## Model Matrix, Pairings & Memory Persistence

* **Model Matrix (Single Source of Truth):** A central **Model Matrix** compiled across all supported model families keeps every module aligned on architecture defaults tuned for accuracy—covering dialects, resolutions, conditioning modes, sampler recipes, and ControlNet/LoRA compatibility.
* **Global vs. Regional Profiles:** Non-distilled DiT families include separate **Regional Profiles** alongside global baselines; **Hold My Beer** auto-detects regional canvases and remembers global vs. regional defaults separately (`sampler_memory` vs. `regional_sampler_memory` in `model_pairings.json`), and **Model Omnibus** shows both side-by-side.
* **Native Scheduler Registration:** Pack 2 automatically registers the native **`"SSG Ideogram 4.6"`** scheduler at startup so it appears directly in scheduler dropdowns.
* **Civitai Fine-Tune Safeguard:** Individual fine-tunes can occasionally go beyond base family defaults. Built-in safeguards actively sniff out creator-defined settings from Civitai for fine-tunes as a backup check without overwriting your manually tuned settings.
* **Persistent Settings & File Locations:** Modules remember your last known good settings across sessions:
  * **`user/ssg_suite/telemetry/model_pairings.json`** — Per-checkpoint pairings and remembered selections.
  * **`user/ssg_suite/telemetry/module_defaults.json`** — Global and per-family module defaults.
* **What Persists vs. What Stays Per-Workflow:** Stable model and architecture pairings persist across new workflows, while high-variable per-shot settings (such as **Puppeteer**'s strength, end-step, and per-slot curves) stay inside the workflow JSON only and reset to safe defaults on new workflows.

---

## Documentation & Wiring Reference

For full explanations of **Smart Sockets**, **`SSG_BUS_SCHEMA`**, the **5-Lane Bus**, **ComfyUI Settings (`Settings → SSG Suite`)**, persistent storage under `ComfyUI/user/ssg_suite/`, and **Saved Overrides / Complete Reset**, open **`data/manuals/manual.md`** (or tap **`?`** in the **SSG Smart HUD** / **`/ssg/docs`** on mobile). Individual module manuals live under `data/manuals/<module>/manual.md`.

---

## Installation

Place both repositories inside your `ComfyUI/custom_nodes/` folder and restart ComfyUI:

1. `SgtSauv/ComfyUI-SSG-Smart-Suite` (Required prerequisite — Pack 1)
2. `SgtSauv/ComfyUI-SSG-Smart-Modules` (Pack 2)

Zero extra Python packages required (`requirements.txt` is intentionally empty).

### Optional Add-Ons & Extra Downloads

Pack 2 runs **100% native on ComfyUI** with zero extra Python requirements—only **Pack 1 (`ComfyUI-SSG-Smart-Suite`)** is required. Every extra download below is strictly optional; skipping any of them simply leaves that specific feature inactive without breaking the rest of the pack:

* **SSG Smart Assistant** — Local or external **Ollama** server + an **8B–9B class model** (stays completely idle if unused).
* **SSG Mugshot (Mask Studio)** — Optional cutout/segmentation models (**BiRefNet**, **ATR**, **SAM 3 / SAM 2.1**).
* **SSG Puppeteer / Choreographer** — Optional **ControlNet** checkpoints (Union or discrete **DWPose** / **Depth** / **Canny** / **LineArt**).
* **SSG Catfishin' & Spit Shine** — Optional **YOLO** detector models (Face/Eyes/Hands/etc.), **upscaler** models, and **`.cube` LUTs**.

---

**License:** MIT License  
Designed and engineered by **SgtSauv**.

---

## Version History

### v4.1.4
* Removed legacy external notification and lockfile hooks so all background modules remain strictly self-contained within ComfyUI.
* Removed external log directory environment-variable routing in `__init__.py` in favor of ComfyUI's standard `user/ssg_suite/logs` path.
* Simplified mobile route handlers and UI state by removing unused external VRAM-lock endpoints, checks, and status banners.
* Streamlined Smart Assistant's queue-swap unloading to rely purely on its built-in local Ollama/VRAM management (preserving the 95% local VRAM cutoff).
* Updated documentation and manuals to reflect standalone-only behavior.

### v4.1.3
**v4.1.3** adds the `3:2 (Classic Horizontal)` aspect ratio card and applies `policy-v0.10` security and Registry compliance hardening across backend routes and downloaders:

* **`3:2 (Classic Horizontal)` Aspect Ratio Card:** Added `aspect_3_2` to `data/decks/deck_global_canvas.json`, synced with the **Lip Service** node-face `FRAMING_OPTIONS` dropdown (`web/js/engines/ssg_lip_service_helpers.js`), `FALLBACK_FRAMING_CARDS` (`modules/lip_service_engines/theme_roller.py`), and `_SELECTOR_SYNONYM_RULES["framing_ratios"]` (`modules/assistant_engines/prompt_compiler_engine.py`).
* **Masked Voice API Key (`modules/smart_assistant.py`, `web/js/engines/ssg_smart_assistant_modal.js`):** Omitted plaintext `voice_api_key` from `get_state_payload()` HTTP and WebSocket state responses (exposing `voice_api_key_set: bool` instead), preserved saved keys when blank or masked values are submitted, and updated the settings modal input placeholder accordingly.
* **Origin-Checked Voice Bearer Attachment & SSRF Guard (`modules/assistant_engines/http_routes.py`, `modules/assistant_engines/ollama_client.py`):** Added `http`/`https` validation and cloud metadata / link-local blocking (while continuing to allow `127.0.0.1`, `localhost`, private LAN, and Tailscale ranges) across Ollama and Voice endpoints, and restricted stored `voice_api_key` attachment to requests whose origin (`scheme`, `hostname`, `port`) matches the saved `voice_server_url`.
* **Civitai Download Hardening (`data/core/ssg_civitai_sidecar.py`, `modules/lora_toolbox.py`):** Validated preview downloads against `https://` `civitai.com` / `civitai.red` domains (and subdomains), stripped `Authorization` headers on cross-origin redirects via a shared opener, and consolidated `civitai_api_key` lookup behind `get_civitai_api_key()`.
* **Model & Detector Download Allowlists (`modules/mug_shot.py`, `modules/catfishin_engines/detectors.py`, `modules/choreographer_engines/detectors.py`):** Enforced an initial `https://huggingface.co/` / `https://github.com/` URL prefix check right before issuing `_stream_download_file` requests (leaving server CDN redirects unaffected).

### v4.1.2
**v4.1.2** is a Registry & policy cleanup release removing hardcoded local paths, subprocess/shell fallbacks, and inline handlers:

* **Registry Metadata (`pyproject.toml`):** Bumped version to `4.1.2` and removed duplicate lowercase `[tool.comfy]` keys (`publisher_id`, `display_name`), keeping canonical `PublisherId` and `DisplayName`.
* **Dynamic LoRA Manager Examples Lookup (`data/core/ssg_civitai_sidecar.py`):** Removed hardcoded drive-letter example-folder fallbacks in favor of dynamic discovery from LoRA Manager's configured `example_images_path` / settings files plus an optional `SSG_LM_EXAMPLES_DIR` environment variable override.
* **No Subprocess VRAM Fallback (`modules/assistant_engines/assistant_helpers.py`, `modules/choreographer.py`):** Removed the external GPU CLI subprocess fallback in favor of `torch.cuda.mem_get_info()` only, removed unused `subprocess` imports, and added explicit `realpath` + `commonpath` validation before `shutil.rmtree` in assistant log cleanup.
* **Local Path Cleanup (`__init__.py`):** Removed personal hardcoded Windows drive paths in favor of standard ComfyUI `user/ssg_suite/` paths.
* **Frontend Hygiene (`data/web_apps/mobile/surgical_sweep_ui.js`, `web/js/ssg_mug_shot.js`):** Replaced the inline error handler attribute on mobile Surgical Sweep thumbnails with a delegated capture-phase `error` listener, and replaced the Mugshot `pip install` command snippet with plain-English installation guidance.

### v4.1.1
**v4.1.1** is a targeted frontend security hardening release eliminating unescaped dynamic HTML interpolation and inline event handlers across 11 UI modules:

* **LoRA Inspector (`ssg_lora_inspector.js`):** Escaped external Civitai/sidecar metadata fields (`base_model`, `primary_anchor`, `civitai_version_id`, `civitai_id`, `hash`, `seed`, folder/file names, and LoRA stems) with a full 5-character `escapeHtml()` helper and rendered prompt/negative metadata via `document.createTextNode()`.
* **Lip Service Studio (`ssg_lip_service_studio.js`):** Rendered positive, negative, and regional prompt previews with `document.createTextNode()` and escaped DNA character actor names.
* **Copycat, Catfishin' Studio & Hold My Beer (`ssg_copycat.js`, `ssg_catfishin_studio.js`, `ssg_hold_my_beer_modal.js`):** Replaced raw `<img>` string interpolation with DOM `createElement("img")`, escaped image URLs and model option values/badges, and built fallback `<option>` elements safely via the DOM API.
* **LoRA Audition, Smart Assistant, Tree Explorer & Token Telemetry (`ssg_lora_audition.js`, `ssg_smart_assistant.js`, `ssg_smart_assistant_modal.js`, `ssg_tree_explorer.js`, `ssg_token_telemetry_engine.js`):** Replaced dynamic `innerHTML` sinks with `createElement` + `textContent` / `createTextNode` for cluster headers, card subtitles, error messages, terminal log entries, modal titles, and tooltip labels.
* **Surgical Sweep Modal (`ssg_surgical_sweep_modal.js`):** Removed the inline `onerror` attribute on sidecar thumbnails and attached a JS `addEventListener("error", ...)` handler instead.

### v4.1.0
**v4.1.0** introduces calibrated wide-shot face detailing, UNet/SDXL regional character LoRA weight capping with per-hash overrides, and tightened path-containment security across module routes:

* **Model Matrix `face_denoise_wide` & `default_negative` Hygiene:**
  * Added calibrated `face_denoise_wide` auto-step-up for wide and 3+ cast shots in **Catfishin'** and **Money Shot** sidecars (respecting manual locks).
  * Added dialect-calibrated `default_negative` baseline strings for `DUAL`-conditioning **Lip Service** prompts (`SINGLE`/DiT models stay empty).
* **DiT Head+Hair Refiner & Tighter Face/Eye Detection:**
  * Wired `resolve_effective_face_denoise()` into the **DiT Head+Hair Refiner** so multi-cast DiT renders apply `face_denoise_wide` properly.
  * Raised `locate_face_bboxes()` default confidence to `0.45` (with aspect-ratio filtering) and tightened eye/other detailer confidence to `0.40` / `0.38`.
* **UNet/SDXL Regional Character LoRA Weight Cap & Per-Hash Overrides:**
  * Added automatic multi-cast regional character LoRA tier caps (`1 -> untouched / 0.90`, `2 -> 0.85`, `3 -> 0.75`, `4+ -> 0.65`) scoped strictly to UNet/SDXL families (DiT, Flux, Krea, Moss, SD3/3.5, Lumina, AuraFlow, Qwen, Chroma, and Z-Image remain uncapped).
  * Added SHA-256 per-hash override persistence (`lora_weight_overrides.json`), API endpoints, dismissible **LoRA Toolbox** notice banner, `CAP` header pill, interactive stacking feedback, and one-click `Reset to Auto`.
* **Security & Registry Policy Cleanup:**
  * Removed OS folder-launch routes and buttons from **Money Shot**.
  * Jailed all previously un-jailed read/write paths (`handle_load_stack`, `handle_load_dna_char`, `handle_delete_dna_char`, **Choreographer** cache/source preview routes, **Copycat** reference filenames, and **Puppeteer** staging routes) with strict `realpath` + `commonpath` containment and traversal rejection.
  * **Puppeteer** staging folders can no longer be placed outside ComfyUI: staging is now permanently jailed to `ComfyUI/user/ssg_suite/staging/` (auto-created with `{SFW,NSFW}/{dwpose,canny,lineart,depth}/` and `README_STAGING.txt`), and any previously created external staging folders are no longer accessible.
  * **Choreographer** cleanup: removed the legacy arbitrary-path `Active Path / Clip` input (videos now load strictly via the ComfyUI `input/` drag-and-drop/dropdown or the jailed cached clip library, with a read-only active cached clip badge), and stopped storing/returning original `source_path` disk paths in clip metadata or preview route lookups.

### v4.0.5
**v4.0.5** is a targeted hotfix for documentation rendering:

* **Document Viewer header images:** Fixed module header images not rendering at the top of manuals in the Document Viewer.

### v4.0.4
**v4.0.4** is a targeted hotfix aligning mobile sampling defaults with the core pack:

* **SSG Mobile HMB parity:** Aligned SSG Mobile's Hold My Beer hires scaling and regional blending defaults with the core pack.

### v4.0.3
**v4.0.3** is a minor maintenance update keeping the ecosystem aligned across desktop and mobile:

* **SSG Mobile parity:** Brought SSG Mobile in line with the current pack features.
* **UI polish:** Included a couple of minor UI fixes.

### v4.0.2
**v4.0.2** is a targeted hotfix tightening LoRA tag hygiene, RGBA image handling for YOLO fallbacks, and `dit_head_refiner` face mask guards:

* **LoRA anchor & tag hygiene:** Filtered generic body parts, clothing, place, and nationality tags from auto-picked anchors; stripped destructive/leaking backdrop and missing-head phrases; cleaned CJK/version-noise filename fallbacks (`modules/lora_toolbox.py`, `modules/model_audition_engines/lora_parser.py`). *(Left explicit/weird filename triggers untouched in `lora_parser.py`.)*
* **RGBA → YOLO 3-channel guard:** Added `_ensure_3ch_image()` to normalize 4-channel RGBA frames/tensors to contiguous 3-channel RGB before YOLO fallback inference (`modules/hmb_engines/segmentation.py`).
* **Bucket 4 `dit_head_refiner` mask guard:** Preserved YOLO face confidence scores, sliced 4-channel inputs to 3ch, and added confidence (`0.35`, `0.45` without LoRAs), aspect-ratio, finite-value, and mask area guards before inpainting head regions (`data/core/ssg_dit_head_refiner.py`).

### v4.0.1
**v4.0.1** is a targeted hotfix resolving a global CUDA `bfloat16` autocast leak triggered when SAM3 initializes in multi-cast V8 workflows:

* **Issue found:** `comfyui-rmbg`'s `Sam3TrackerPredictor.__init__` entered a global `torch.autocast("cuda", dtype=torch.bfloat16)` context without ever exiting it. Once any multi-cast V8 job initialized SAM3, `torch.is_autocast_enabled("cuda")` stayed stuck `True` (`bfloat16`) for the rest of the ComfyUI session—causing subsequent `ideogram_4.6_dev_INT8` (and other precision-sensitive) renders to break into shattered static due to `bfloat16` losing precision on large positional indices.
* **Fix applied:** Wrapped `build_sam3_image_model(...)` inside `_init_sam3_predictor()` in `modules/mug_shot.py` to save the prior CUDA autocast enabled state/dtype, exit and clear any leaked `bf16_context` on `model.tracker` or `model.inst_interactive_predictor.model` in a `finally` block, and restore the prior autocast state/dtype (even if init raises). Keeps `comfyui-rmbg` untouched and verified clean via live smoke test (`qwen_image_2.1` 4c V8 + SAM3 load followed immediately by solo `ideogram_4.6_dev_INT8` job 77).