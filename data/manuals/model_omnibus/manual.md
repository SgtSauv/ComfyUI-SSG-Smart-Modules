<p align="center"><img src="web/assets/module_images/ssg_model_omnibus.png" alt="SSG Model Omnibus"></p>

# SSG Model Omnibus — User Manual


**SSG Model Omnibus** is your single universal model loader. Instead of juggling separate nodes for checkpoints, diffusion models, `.gguf` quantized weights, text encoders (CLIPs), image/video VAEs, and Audio VAEs—or scrolling endless flat filename lists—you load everything inside one slim panel that automatically lights up only the slots your chosen model needs, shows matching recommendations, and remembers your preferred pairings. *(Video-Capable)*

---

## Everyday Controls & Node Face

* **6 Clickable Asset Slots:** `MODEL` (checkpoints, diffusion models, unet, `.gguf`), `CLIP 1`, `CLIP 2`, `CLIP 3`, `VAE`, and `AUDIO`. Only the slots required by the active model light up; unused slots dim automatically so you never double-load encoders or VAEs.
* **`A`–`E` User Save Banks:** Create **as many save profiles (`.json`) as you want** for Model Omnibus and load **up to 5 separate profiles at once** into the top-center **`A`–`E`** banks inside the DOM modal for instant hot-swapping (for example, Bank `A` SDXL, Bank `B` Flux, Bank `C` Wan 2.2). Cycle loaded banks from the HUD pill, or right-click a bank in the modal title bar to save/load `.json` profiles or empty the bank.

---

## Unified Split-Pane Tree Explorer & Compatibility Badges

Clicking any of the 6 slots opens the **Unified Split-Pane Tree Explorer**:
* **Collapsed-by-Default Folder Tree & Search:** Pick `[None / Clear Slot]` at the top and type to filter across folders.
* **Live Right-Hand Preview Pane:** Single-click any file to inspect its preview media, architecture family, variant, tags, and description *before* loading—plus technical details (dtype/quantization, file size, SHA256 hash, and Civitai link).
* **Quick Commit:** Double-click a file, click **`OK / Select`**, or press **`Enter`** to load it.
* **Compatibility & Variant Badges:**
  * **`MATCH`** and **`AUDIO VAE`** badges highlight compatible CLIPs, image/video VAEs, and audio VAEs for the selected model.
  * Warning badges flag files requiring special wrapper nodes or incompatible assets.
  * Borderless color-coded variant badges appear as single letters inside the tree (**`L`** Lightning, **`T`** Turbo, **`F`** Fast, **`D`** Distilled, **`B`** Base, **`R`** Raw) and expand to full words inside the preview pane and loaded-asset inspector tabs.

---

## Inside the Studio Modal (`⚙ Advanced Settings`)

* **Precision & Encoders Tab:**
  * **Model Weight Dtype:** `Default (Inferred from Model)`, `fp8_e4m3fn`, `fp8_e5m2`, `fp16`, or `bf16`.
  * **CLIP Type Override:** Leave on `AUTO` (recommended) or pick one of 25 architecture loaders for unusual merges.
  * **Text Encoder Device:** `Default (VRAM)` or `CPU (Offload / Low VRAM)` for heavy encoders like `T5-XXL`, `Mistral`, or `Gemma`.
  * **Safe Precision Handling:** Automatically forces FP32 on VAEs that artifact in FP16 (such as FLUX.2 and MOSS-Image VAEs).
* **Dedicated Loaded-Asset Inspector Tabs:** Every currently loaded `MODEL`, `CLIP 1–3`, `VAE`, and `AUDIO VAE` spawns its own inspector tab showing preview media, full-word variant pill, detected architecture specs, and full sidecar metadata with one-click **`📋 Copy JSON`**.
* **Architecture Matrix Tab:** Live reference synced directly from the built-in Model Matrix.
* **Smart First-Load Defaults & Guardrails:**
  * **Variant-Aware Sidecar Sampler Extraction:** When loading an unseen checkpoint, SSG Model Omnibus reads sibling Civitai metadata filtered specifically to that model's variant class (for example, keeping `Turbo`/`Lightning`/`Distilled` recommendations separate from `Base`/`Raw` sections) and seeds first-load steps, CFG, sampler, and scheduler without ever overwriting your own saved preferences.
  * **Strict Per-Family Sampling Guardrails:** Clamps steps and CFG safely to each architecture family's allowed range and rejects invalid sampler/scheduler names. On **`sdxl_lightning`** checkpoints, any unstable SDE sampler is routed automatically to **`euler` + `sgm_uniform` + `CFG 1.0`** to prevent Solo black screens.
  * **Partial Checkpoint Auto-Pairing:** Checkpoints missing embedded CLIP or VAE components (such as `_noCLIP` or PixArt checkpoints) automatically trigger external CLIP/VAE auto-pairing so they run cleanly right away.

---

## Standalone Mode vs. SSG Workflow

### Standalone (Anywhere in ComfyUI)
Pair SSG Model Omnibus with a Smart Socket in any standard image or video workflow (see the **Master Manual** for socket setup and pin concepts).
* **Inputs:** None.
* **Outputs:** `model`, `clip`, `vae`, `audio_vae`.
* Gives you the 6-slot Unified Split-Pane Tree Explorer, 3-tier architecture detection, automatic pairing memory, partial checkpoint auto-pairing, variant-aware sidecar seeding, safe sampling guardrails, inspector tabs, and **`A`–`E` user save banks**.

### In an SSG Workflow
* **With SSG LoRA Toolbox:** Filters the LoRA tree to matching families and toggles LTX-Video's 6-track sliders automatically.
* **With Lip Service & Build-a-Bae:** Updates Single vs. Dual conditioning, prompt dialect, weighting rules, latent-grid snapping, and DNA compilation on every model or bank switch.
* **With Copycat & Puppeteer:** Switches Copycat across its 4 routing categories and pins matching ControlNet-Union files to the top in Puppeteer.
* **With Hold My Beer & Catfishin':** Broadcasts resolution buckets, steps, CFG, sampler, scheduler, FlowMatch shift, and detailer baselines automatically.
* **With Choreographer, Spit Shine, Smart Assistant & SSG Money Shot:** Shares FPS/grid rules, architecture badges, accurate model-family sniffing, and exact `%model%` names for filenames and `.txt` sidecar reports.

---

## Pairing Memory & Resetting
* Choosing your preferred CLIPs, VAE, or Audio VAE for a model automatically saves that personal pairing so it restores every time you reload that model.
* Click **`↺ RESET`** in the modal title bar to clear the active bank on the node.
* To inspect or wipe saved overrides across SSG back to factory Model Matrix defaults, open **`?` Hub Document Viewer → Saved Overrides → Complete Reset**.

---

## Technical Reference

* **3-Tier Architecture Detection Priority:**
  1. `.safetensors` binary JSON header (tensor keys, shapes, and embedded metadata) with same-graph sub-variant refinement.
  2. Sibling `.metadata.json` / `.civitai.info` sidecar metadata (LoRA-Manager-first).
  3. Unified filename / folder-path fallback (then explicit hint or `sdxl_base`).
* **VAE Header Inspection:** Caches `.safetensors` VAE header scans (channel counts, Qwen-Image 2.1 64-ch separation, and verified VAEs placed inside `text_encoders`/`clip`).
* **Variant-Aware Sampler Seeding:** Classifies each model's variant (such as Base, Raw, Turbo, Lightning, Fast, or Distilled), filters creator metadata to matching sections, and seeds first-load steps, CFG, sampler, and scheduler only when no personal override is already saved.
* **Sampling Guardrails:** Clamps steps and CFG per architecture family; on **`sdxl_lightning`** checkpoints, unstable SDE samplers fall back automatically to **`euler`** + **`sgm_uniform`** with **`CFG 1.0`**.
* **Partial Checkpoint Auto-Pairing:** Monolithic/partial checkpoint loading detects missing embedded text encoder or VAE components and automatically pairs external CLIP(s) and/or VAE.
* **Storage Paths:** Banks: `ComfyUI/user/ssg_suite/stacks/models/`; Pairing & sampler memory: `ComfyUI/user/ssg_suite/telemetry/model_pairings.json`.
* **Relative API Routes:** `/ssg/omnibus/memory/save`, `/ssg/omnibus/memory/get`, `/ssg/omnibus/memory/load`, `/ssg/omnibus/matrix/all`, `/ssg/omnibus/model_compatibility`, `/ssg/omnibus/asset_metadata`, `/ssg/omnibus/preview` (mirrored under `/api/ssg/omnibus/...`).

---

<p align="center"><span style="color:#DC2626">░h▒ B▒░ ▒░= ░u▒░=n =a░ ▒e=▒!</span></p>
