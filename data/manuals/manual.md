# SSG Smart Modules — Master User Manual

Building a serious ComfyUI workflow usually turns your screen into a wall of overlapping boxes and criss-crossing cables. Just loading a checkpoint with its text encoders, stacking a few LoRAs, writing prompts, tuning a sampler, fixing faces, upscaling, and saving files can take thirty separate nodes—and switching to a different model family often means re-tuning half the graph by hand.

**SSG Smart Modules (Pack 2)** turns that tangle into a clean, modular studio. Each module groups everything that naturally belongs together into one slim, readable control panel on your canvas while pushing heavy sliders, visual stages, and file browsers into full-screen panels when you need them. Every module can drop solo into an ordinary ComfyUI graph—or link together over a 5-lane background bus so your model loader, LoRA rack, prompt studio, sampler, detailer, finisher, and output vault stay automatically in sync.

> **Required Companion Pack:** **SSG Smart Modules (Pack 2)** requires **ComfyUI-SSG-Smart-Suite (Pack 1)** installed and active. Pack 1 supplies the core routing backbone—**SSG Smart Socket**, **SSG Smart Router**, **SSG Smart Gate**, and the **SSG Smart HUD**.

> **Need Tailored Troubleshooting or Tuning Help?** **SSG Smart Assistant** *(recommended with an **8B–9B class local model** in Design Mode)* has direct access to an expanded offline troubleshooting & tuning library (`data/assistant_kb/`), every SSG manual, and live **Model Matrix** specs. Toggle it on from the **`A`** button on the **SSG Smart HUD** to ask module-specific questions and get tailored settings advice grounded in your active workflow.

### Optional Add-Ons & Extra Downloads

Pack 2 runs **100% native on ComfyUI** with **zero extra Python dependencies** (`requirements.txt` is intentionally empty—only **Pack 1** is required). The external servers and model files below are completely optional; skipping any of them simply leaves that individual feature inactive without breaking the rest of the pack:

* **SSG Smart Assistant (Optional Local or External Ollama Server):** Connect any local or reachable remote **Ollama** server (default `http://127.0.0.1:11434`) with your configured 4B Run Mode vision/chat model and an optional **8B–9B class model** for Design Mode. If you do not install or enable Ollama, Smart Assistant stays completely idle with zero overhead.
* **SSG Mugshot — Mask Studio (Optional Cutout & Segmentation Models):**
  * **BiRefNet** (`ComfyUI/models/birefnet/` or compatible ComfyUI cutout folders) — unlocks one-click subject/background removal.
  * **ATR** (garment/body-part parsing models in standard ComfyUI parsing/segmentation folders) — unlocks clothing and body-region mask parsing.
  * **SAM 3 / SAM 2.1** (`ComfyUI/models/sams/` or `ComfyUI/models/ultralytics/segm/`) — unlocks precision Point-Snap masking and higher-precision multi-character silhouettes in **Hold My Beer**.
* **SSG Puppeteer & Choreographer (Optional ControlNet Checkpoints):** Place **Union** or discrete **DWPose / Depth / Canny / LineArt** ControlNet checkpoints inside `ComfyUI/models/controlnet/` (Puppeteer also provides one-click downloads for recommended checkpoints matching your active model family). Skipping these simply leaves ControlNet layers inactive until you add one.
* **SSG Catfishin' & Spit Shine (Optional Detectors, Upscalers & LUTs):**
  * **YOLO Detector Models** (`ComfyUI/models/ultralytics/segm/` for `-seg` polygon detectors, and `ComfyUI/models/ultralytics/bbox/` for bounding-box detectors) — unlocks automatic Face, Eyes, Hands, Feet, Hair, Clothing, and Anatomy detailing (Catfishin' includes a one-click downloader for recommended winners).
  * **Upscaler Models** (`ComfyUI/models/upscale_models/`) — unlocks tiled super-resolution (`2K`/`4K`/`8K`) in **Spit Shine**.
  * **3D Color LUTs (`.cube`)** (`ComfyUI/models/luts/` or your configured LUT folder) — unlocks cinematic color-grade LUT presets in **Spit Shine**.

---

## 1. How Smart Modules & Smart Sockets Work

This manual is the single home for how SSG modules connect into ComfyUI graphs, so individual module guides can stay focused on creative features.

* **Smart Modules (Free-Floating Control Panels):** Standard pipeline modules sit anywhere on your canvas with **zero physical input or output wires** of their own. Put them in a neat control row at the top of your screen or tuck them beside the work they control.
* **Smart Sockets (The Wiring Point):** Drop an **SSG Smart Socket** (from Pack 1) wherever data actually flows in your graph—or even inside a subgraph. Pick that socket in a module's **`target_socket`** dropdown and the socket automatically grows the exact input and output pins that module needs.
* **Standalone or Connected:** Pair any single module with a Smart Socket inside a normal ComfyUI workflow (right alongside stock `CheckpointLoaderSimple`, `CLIP Text Encode`, `KSampler`, or `Save Image` nodes), or connect multiple SSG modules together so they coordinate automatically.
* **Optional Pins for Standalone Sniffing:** Several modules (such as **Lip Service**, **Copycat**, and **Puppeteer**) expose an optional `model` pin on their paired Smart Socket. Inside a full SSG pipeline, they read your active checkpoint from the bus automatically; in a standalone ComfyUI graph, wiring your upstream `MODEL` into that optional pin gives them the same automatic architecture and dialect awareness.
* **Wireless Modules (Zero Sockets Required):**
  * **Standalone-Only Floating Decks:** **SSG Model Audition** and **SSG LoRA Audition** run self-contained batch workflows with zero Smart Sockets and zero bus wiring.
  * **SSG-Only Wireless Supervisor:** **SSG Smart Assistant** needs no Smart Socket, toggles on or off from the **`A`** button on the **SSG Smart HUD**, and supervises SSG pipelines quietly from the side.

---

## 2. The 5-Lane Bus Network (`B1`–`B5` & `B0` Parked)

When multiple SSG modules run in the same workflow, they share live context behind the scenes over the **5-Lane Bus Network** (managed from the **SSG Smart HUD** or each modal's title bar):

* **Active Lanes (`B1`–`B5`):** Think of five separate radio channels. Every module whose socket is tuned to **`B1`** shares real-time information with every other module on **`B1`**. Load or switch a checkpoint in **SSG Model Omnibus**, and downstream modules update together:
  * **SSG LoRA Toolbox** re-sorts compatible LoRAs.
  * **Lip Service** switches prompt dialect and grid snapping.
  * **Hold My Beer** loads calibrated sampler settings or your saved per-checkpoint memory.
  * **Catfishin'** picks matching detailers.
  * **SSG Money Shot** reflects the active model in `%model%` filename tokens and sidecar report headers.
  * Want two completely independent pipelines in the same workflow (for example, an image pipeline on **`B1`** and a video pipeline on **`B2`**, or an A/B model comparison)? Put each pipeline on its own lane so their signals never cross.
* **Parked (`B0`):** Takes a socket completely off the air so it neither broadcasts to nor listens from any active bus lane—handy for keeping a spare module parked on the canvas without disturbing your live pipeline.

---

## 3. A–E User Save Banks

Modules that have savable settings include **`A`–`E` user save banks** located **top-center inside the module's DOM modal**:
* Create **as many save profiles (`.json`) as you want** per module.
* Load **up to 5 separate profiles at once** into slots **`A`–`E`** for instant hot-swapping inside a single node without touching your bus lane.

---

## 4. Studio Panels, Floating Windows, Smart HUD & Pack 2 Settings

* **`⚙ Advanced Settings` (Full-Screen Studio Modals):** Each pipeline module keeps daily controls on its compact node face and opens deeper sliders, folder trees, mask painters, and preview galleries inside a clean full-screen overlay.
* **Floating Windows (`[👁]` Eye Toggle):** Modules that benefit from constant visibility—such as **Lip Service's Live Prompt Compile** view and **Smart Assistant's Live Chat**—include a **`[👁]`** button beside **`⚙ Advanced Settings`** that pops out a movable, resizable floating window over your canvas.
* **SSG Smart HUD Controls:** The floating HUD lists active SSG modules, shows quick mode badges (`NORM`/`GEN`, `AUTO`/`MANUAL`/`INGEST`, `SAVE`/`PREV`, `A`–`E`), switches bus lanes, and houses the **`D`-toggle 4×3 Node Dispensary**.
* **Module Border Health Colors:** Borders communicate status at a glance: **Clean/Normal** (paired and ready), **Yellow** (waiting for `target_socket` or lock), **Orange** (target missing, needs refresh, or bus conflict), and **Red** (missing file or dependency).

### Pack 2 Settings in ComfyUI (`Settings → SSG Suite`)
Inside ComfyUI's Settings menu under **`SSG Suite`**, **Pack 2 (`ComfyUI-SSG-Smart-Modules`)** contributes one dedicated setting *(while HUD visibility and shortcut key settings belong to **Pack 1 — ComfyUI-SSG-Smart-Suite**)*:

* **`Use SSG Tree Explorer for Standard Model & LoRA Dropdowns`** *(Category: `SSG Suite → Tree Explorer`, default `OFF`)*:
  * **What it does:** Turns on Pack 2's **Unified Split-Pane Folder-Tree Picker** for **standard (non-SSG) ComfyUI nodes** across both **Classic LiteGraph** and **Nodes 2.0** interfaces.
  * **Which dropdowns it enhances:** Automatically detects stock file-selector combo widgets for **Checkpoints**, **Diffusion Models / UNets / GGUFs**, **LoRAs**, **CLIP / Text Encoders**, **VAEs**, **ControlNets**, and **Upscale Models** (any combo populated with `.safetensors`, `.ckpt`, `.pt`, `.pth`, `.gguf`, `.bin`, or `.sft` files).
  * **How it works:** Clicking an eligible dropdown opens a searchable split-pane explorer with collapsed subfolders, live search, and a right-hand preview pane showing media, family/variant badges, and sidecar metadata *before* you load a file. Single-click to preview, then double-click, press **`Enter`**, or click **`OK / Select`** to commit the choice.

---

## 5. Pack 2 Module Lineup

Every module has its own dedicated manual inside **`?` Hub Document Viewer** (or `data/manuals/<module>/manual.md`) for deep feature walkthroughs. Here is how the Pack 2 lineup fits together:

### Full-Featured Standalone Modules (Great Solo with a Smart Socket, Smarter on the Bus)
* **SSG Model Omnibus:** Universal 6-slot model loader (`MODEL`, `CLIP 1–3`, `VAE`, `AUDIO VAE`) with split-pane folder-tree browsing, binary header sniffing, family/variant badges, Civitai sidecar support, automatic pairing memory, and 5 **`A`–`E`** banks. *(Video-Ready)*
* **SSG LoRA Toolbox:** 3-tier LoRA workstation (`Global`, `Regional`, `Detailer`) with 3-tier compatibility folder tree, `.safetensors` header reading, Civitai-first metadata, safely clamped creator weights, node-face `(i)` Quick-HUD, drag-and-drop moves/clones across stacks and nodes, non-destructive regional mute stashing, LTX-Video 6-track sliders, and live bi-directional trigger syncing with Lip Service. *(Video-Ready)*
* **SSG Mugshot:** Single-image and folder-batch loader with an interactive Mask Studio (brush/eraser, cutout tools, garment parsing, point-snap), aspect crop/pad controls, and tiled VAE latent + mask packing. *(Video-Ready)*
* **SSG Copycat:** Multi-reference identity and style deck with 7 slots (`Global` + `1–6`), automatic architecture routing (IP-Adapter, Native Edit DiT, Style-Ref DiT, or Auto-Bypass), Mode B turnaround and Mode A regional sync, face-centered cropping, and **`A`–`E`** banks. *(Image-Only)*
* **SSG Puppeteer:** Multi-slot ControlNet stacker and 6-box pose-blocking stage with front-to-back depth compositing, built-in pose library plus image pose extraction, Lip Service stage mirroring, and **`A`–`E`** banks. *(Image-Only)*
* **SSG Choreographer:** Standalone-first video ControlNet preprocessor with FPS resampling, smart scene/motion chunking, live VRAM chunk meter, aspect-preserving rescaling, synced WAV audio slicing, permanent disk cache, and clip preview player. *(Video-First)*
* **SSG Catfishin':** Automatic 7-pass detailer (`Face` + `Eyes`, `Hands`, `Feet`, `Hair & Head`, `Clothing`, `Anatomy`) with direct node-face switches, Anime/Realism auto-sniffers, Beauty Salon deck, Detailer LoRA ingestion, and per-checkpoint tuning memory. *(Video-Ready)*
* **SSG Spit Shine:** Tiled super-resolution upscaler (`OFF`/`2K`/`4K`/`8K`) and darkroom finishing lab with LAB Color Anchor, 20 Quick Chips, `.cube` 3D LUTs, halation, film grain, letterboxing, live A/B wipe preview, and **`A`–`E`** banks. *(Video-Ready)*
* **SSG Money Shot:** Full-featured image and video frame-batch output vault with live preview, nested folder and filename-prefix tokens, `PNG`/`JPEG`/`WEBP` export, metadata scrubbing, completion chime, optional post-save RAM/VRAM cleanup checkboxes, and comprehensive `.txt` sidecar reports. *(Video-Ready)*

### Tightly Paired Workflow Duo (`AUTO` Synergy)
Both modules are deeply capable on their own inside any standard ComfyUI graph, and become a self-coordinating creative engine when paired on the same bus lane with **Hold My Beer** set to **`AUTO`**:
* **SSG Lip Service** *(with built-in **Build-a-Bae Lab**)*: Point-and-click prompting studio with clickable chip decks, a 6-box regional composition stage, parametric **Build-a-Bae** character designer, cohesive **Procedural Generator**, floating **Live Prompt Compile** window, architecture-aware token meters, and **`A`–`E`** banks. *(Image-Only)*
* **SSG Hold My Beer:** All-in-one self-tuning image sampler and Tiled VAE decoder with Central Model Matrix defaults, per-checkpoint sampler memory, `AUTO` / `MANUAL` / `INGEST` latent modes, Hi-Res refiner, FlowMatch Shift, Embedded Guidance, PAG/NAG boosters, and automatic multi-pass character silhouette isolation. *(Image-Only)*
* **What Unlocks Together on `AUTO`:** Picking or rolling any framing preset in Lip Service automatically computes native, 64px-aligned pixel dimensions in Hold My Beer; regional boxes and chest pins drive isolated multi-pass Character LoRA silhouettes; toggling **`NAG`** on a single-conditioning DiT in Hold My Beer automatically reveals Lip Service's negative prompt box; and switching checkpoints keeps dialects, grids, and sampler recipes locked in step.

### Standalone-Only Wireless Floating Decks (Zero Sockets Required)
* **SSG Model Audition:** Self-contained checkpoint bake-off and culling deck running on its own isolated execution lane (`Lane 98`) with VRAM/RAM purges between models, folder-tree pickers, SFW/NSFW presets, a 5-seed bank, and sidecar-aware `_Quarantine/` sweeps.
* **SSG LoRA Audition:** Twin wireless deck (`Lane 97`) that automatically clusters overlapping Character LoRAs by model family, tests them against a single reference checkpoint, and cleanly quarantines weak files alongside their companion sidecars and previews.

### SSG-Only Wireless Companion (Zero Sockets Required)
* **SSG Smart Assistant:** Toggled from the **`A`** button on the **SSG Smart HUD** (completely idle when unmounted). Connects to a local or external Ollama server for 3-stage pipeline supervision (`Pass 0`, `Pre-Catfishin'`, `Pre-Spit Shine`), Hard Generator Protection, Two-Way Co-Pilot chat with a floating Live Chat window, optional Browser Default or OpenAI-compatible voice, and dated Markdown session logs.

### Web Companion Apps
* **SSG Mobile Companion (`/ssg/mobile`):** Touch-friendly 7-tab phone web app served directly from ComfyUI with read-only desktop bank loading, isolated **Lane `98`** execution, batch queueing (`1`–`20`), Gallery with `.txt` sidecar report viewer, and integrated **`? Docs`**.
* **SSG Desktop Studio (`/ssg/studio`):** Browser companion deck for desktop control.
* **Shared Documentation Hub (`/ssg/docs`):** Browse all SSG manuals and inspect or reset saved Model Matrix overrides.

---

## 6. Model Matrix, Pairings & Memory Persistence

### Model Matrix (Single Source of Truth)
Behind the scenes, every module reads from the **Central Model Matrix**—the single source of truth compiled across all supported model families. Instead of making each node guess independently, the matrix provides calibrated defaults tuned for accuracy across architectures (prompt dialect, resolution buckets, sampler/scheduler recipes, conditioning rules, ControlNet compatibility, and LoRA handling).

Pack 2 also registers the native **`"SSG Ideogram 4.6"`** scheduler automatically at startup so it appears directly in scheduler dropdowns without external dependencies or naming collisions.

### Global vs. Regional Profiles & Saved Defaults
The Model Matrix and Pack 2 telemetry store global and regional sampling settings in separate slots so multi-character tuning never interferes with solo renders:
* **Global runs:** Use the family's baseline defaults and save overrides to `sampler_memory` (`model_pairings.json`) / `global` (`module_defaults.json`).
* **Regional runs (active multi-character regional canvas):** Overlay the family's `regional_overrides` and save overrides separately to `regional_sampler_memory` (`model_pairings.json`) / `regional` (`module_defaults.json`), so tuning a regional run never overwrites global defaults and vice versa.

### Civitai Fine-Tune Safeguard
Base architecture defaults cover most checkpoints, but individual fine-tunes can occasionally go beyond what a standard family expects (for example, a distilled, turbo, or custom-trained merge). Built-in safeguards actively sniff out creator-defined settings from Civitai metadata/sidecars for fine-tunes as a backup check, keeping those checkpoints tuned safely without overriding values you have manually locked in.

### Persistent Settings & File Locations
Modules automatically remember your last known good settings across sessions so you don't have to re-configure every new graph from scratch:
* **`ComfyUI/user/ssg_suite/telemetry/model_pairings.json`** — Per-checkpoint pairings and remembered selections (such as last used CLIP/VAE pairings, tuned sampler memory, and per-model ControlNet checkpoint pairings).
* **`ComfyUI/user/ssg_suite/telemetry/module_defaults.json`** — Global and per-family module defaults (such as default Mask Studio parameters, detector weights, finishing defaults, and per-family ControlNet fallbacks).

### What Persists vs. What Stays Per-Workflow
* **Persists across new workflows:** Stable model and architecture pairings (checkpoint-to-CLIP/VAE pairings, per-family ControlNet checkpoint choices, baseline detector/finishing defaults, and learned per-checkpoint sampler baselines).
* **Stays inside the workflow JSON only:** High-variable, per-shot creative controls (such as **Puppeteer**'s strength, end-step, and per-slot curves, active stage boxes, and shot-specific overrides). Starting a new workflow resets those shot controls back to safe defaults so yesterday's extreme tweak never surprises today's render.

### Resetting Matrix Overrides (`↺ MATRIX` & `MASTER RESET`)
When you want to return from customized pairings or tuning memory back to clean Central Model Matrix defaults, Pack 2 supports both a targeted per-module reset and a suite-wide reset:

* **Per-Module `↺ MATRIX` Header Button:** Every supported module modal displays a bold red **`↺ MATRIX`** button in the top-left header bar, separate from the standard **`↺ RESET`** button on the right side. Clicking **`↺ MATRIX`** opens an in-modal confirmation dialog before taking action and clears that module's saved per-checkpoint pairings or telemetry overrides back to its Model Matrix baseline—without touching other modules' saved settings.
* **Suite-Wide `MASTER RESET` (`Ctrl + Alt + Shift`):** Hold **`Ctrl + Alt + Shift`** while the **SSG Smart HUD** is open to turn **`PURGE`** into a pulsing red **`MASTER RESET`** button. After confirmation, it:
  * Clears both `model_pairings.json` and `module_defaults.json` and reloads the Central Model Matrix.
  * Runs each module's silent factory reset and matrix reset, and clears bypasses.
  * Re-points `LoadImage` and `SSGMugshot` nodes back to `SSG_example.png`.
  * Refreshes the canvas in place without spawning new tabs or deleting nodes from your graph.

---

## 7. Technical Reference — `SSG_BUS_SCHEMA`, Storage & Safeguards

### `SSG_BUS_SCHEMA` Contract & Wiring Safeguards
* **Schema Declaration:** Each Smart Socket-backed module declares its pin contract via `SSG_BUS_SCHEMA` (`module_id`, `display_name`, `category`, `is_bus_transceiver`, `inputs`, `outputs`).
* **Zero Physical Module Pins:** Pipeline modules expose zero physical graph pins on their own face—every pin defined in `SSG_BUS_SCHEMA` materializes dynamically on the paired **SSG Smart Socket** (`target_socket`).
* **Optional Socket Pins (`optional: True`):** Pins marked optional (such as `model` on **Lip Service**, **Copycat**, and **Puppeteer**, or `negative` / `vae` / `seed_in` on **Hold My Beer**) do not require a wire to run, while unlocking extra standalone sniffing or passthrough features when wired.
* **`SSGSmartGate` Scalar Loop Rule:** Never wire an external `INT` or `FLOAT` scalar from outside a bypassed `SSGSmartGate` loop directly into a node inside that loop—ComfyUI evaluates that branch even when bypassed. Always route loop scalars through the Gate's `TX`/`RX` tracks.

### Pack 2 Settings & Storage (`ComfyUI/user/ssg_suite/`)
* **Pack 2 ComfyUI Setting Key:** `SSGSuite.GlobalTreeExplorer` (boolean, default `false`, located under `Settings → SSG Suite → Tree Explorer`).
* **Saved `A`–`E` Banks:** `ComfyUI/user/ssg_suite/stacks/<module>/` (`models`, `lora`, `lip_service`, `copycat`, `puppeteer`, `catfishin`, `spit_shine`).
* **Learned Pairings & Tuning Memory:** `ComfyUI/user/ssg_suite/telemetry/model_pairings.json` and `ComfyUI/user/ssg_suite/telemetry/module_defaults.json`. Wipe safely via **`?` Hub → Saved Overrides → Complete Reset**, per-module **`↺ MATRIX`**, or **`Ctrl + Alt + Shift` → `MASTER RESET`** without touching banks, DNA characters, poses, or caches.
* **Assistant & Creative Libraries:**
  * `ComfyUI/user/ssg_suite/telemetry/assistant_config.json` & `telemetry/assistant_logs/YYYY-MM-DD/HH/` — **Smart Assistant** settings and logs.
  * `ComfyUI/user/ssg_suite/dna_chars/` — **Build-a-Bae** saved character `.json` files.
  * `ComfyUI/user/ssg_suite/poses/` — **Puppeteer** imported/converted pose files.
  * `ComfyUI/user/ssg_suite/staging/` — **Puppeteer** permanent pose staging folder (`{SFW,NSFW}/{dwpose,canny,lineart,depth}/` + `README_STAGING.txt`).
  * `ComfyUI/user/ssg_suite/puppeteer_thumbs/` — **Puppeteer** cached pose thumbnail PNGs.
  * `ComfyUI/user/ssg_suite/choreographer_cache/` — **Choreographer** permanent clip and WAV cache.
  * `ComfyUI/user/ssg_suite/example/example.png` — Optional custom calibration image for **Spit Shine** wipe preview (see `example/instructions.txt`).
  * `ComfyUI/input/ssg_suite/copycat/raw/` — Deduplicated reference images staged for **Copycat**.

### Companion Relative Routes
* `/ssg/mobile` — Mobile Companion web app (isolated **Lane `98`**, outputs to `ComfyUI/output/mobile/<YYYY-MM-DD>/`)
* `/ssg/studio` — Desktop Studio Control Deck
* `/ssg/docs` & `/ssg/docs/data` — Shared Documentation & Saved Overrides Viewer
* `/ssg/assistant/voice` — Hands-free mobile Push-to-Talk relay for **Smart Assistant**
* `/ssg/matrix` & `/ssg/modules` — Central Model Matrix and module schema endpoints

---

<p align="center"><span style="color:#DC2626">T#¤ #¤█ ¤█# B#¤█o¤ w¤█ h█#¤!</span></p>
