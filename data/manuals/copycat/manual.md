<p align="center"><img src="web/assets/module_images/ssg_copycat.png" alt="SSG Copycat"></p>

# SSG Copycat — User Manual


Getting an AI image generator to keep the same person's face, outfit, or lighting from a reference picture usually means installing model-specific adapters, hunting down matching vision encoders, wiring fragile mask chains for multi-character shots, and rebuilding your workflow from scratch every time you switch from SDXL to a modern Flux or Qwen model.

**SSG Copycat** handles reference-guided generation automatically inside one tidy workstation *(Image-Only)*. Drop in up to seven reference images—one Global reference plus six regional character slots—and Copycat inspects your loaded model, picks the right reference engine automatically, crops portraits cleanly around faces, optionally strips distracting backgrounds onto neutral gray, and steps quietly out of the way on text-only models so your workflow never breaks when switching checkpoints.

---

## Everyday Controls on the Node Face

Copycat keeps its node face compact and visual so you can see every armed reference image and its live routing state at a glance:

* **`⚙ Advanced Settings`:** Opens the 2-tab Copycat Studio modal.
* **Live 4-Category Status Banner:** Displays your active routing mode and slot count right on the node face—`IP-ADAPTER ACTIVE`, `NATIVE EDIT REF ACTIVE`, `STYLE-REF EXPERIMENTAL`, or `AUTO-BYPASS (MODEL UNSUPPORTED)`—along with clear alerts if a required pack (`PACK MISSING`), weight file (`WEIGHTS MISSING`), or `VAE` link (`VAE MISSING`) is absent, or when Copycat is `BYPASSED`.
* **7-Tile Reference Thumbnail Grid (`G` + `1`–`6`):** A full-width top tile for **Slot `0` (`G` — Global)** above two rows of square tiles for **Slots `1`–`6`**. Armed slots glow cyan (Global) or emerald (Regional). When **`Mode A (Regional)`** is active, enabled regional tiles automatically display cyan **`LSA`–`LSF`** corner badges showing their direct link to **SSG Lip Service** Boxes `A`–`F`.
* **`master_strength`:** (`0.00`–`2.00`, default `1.00`.) Scales all active IP-Adapter slot weights together.
* **`execution_mode`:** Switches between **`Mode B (Turnaround)`** (default) and **`Mode A (Regional)`**.
* **Quick HUD Pills:** Toggle **`ACTIVE` / `BYPASS`**, flip between **`MODE B`** and **`MODE A`**, and cycle your **`A`–`E` User Save Banks** right from the SSG Smart HUD.

---

## Operating Modes: `Mode B (Turnaround)` vs. `Mode A (Regional)`

Copycat gives you two clear ways to combine your seven reference slots:

* **`Mode B (Turnaround)` *(Default)*:** Combines multiple reference pictures—such as front, side, and three-quarter turnaround views of the same character—into one cohesive identity across the whole frame. On Category 1 models, you can choose between **`Weighted Concatenation (High Accuracy)`** (default) and **`Normalized Average (VRAM Saver)`**.
* **`Mode A (Regional)`:** Isolates **Slots `1`–`6`** to individual characters on the canvas while reserving **Slot `0` (`Global`)** for the overall scene or background.
  * **Automatic Lip Service Box Sync (`LSA`–`LSF` ↔ `CC1`–`CC6`):** Whenever you check Slots `1`–`6` in **Mode A** on an SSG bus lane, Copycat links each slot directly to its matching **Lip Service** regional box (`1`→`A` through `6`→`F`), spawning any missing boxes on Lip Service's stage automatically. Copycat tiles show **`LSA`–`LSF`** while Lip Service boxes display matching **`CC1`–`CC6`** corner tags (and on Krea 2, Copycat's Studio cards also show **`BOX 1`–`BOX 6`** scope badges).
  * **Depth-Aware Full-Body Footprints:** Copycat derives smooth cosine-feathered full-body masks from each character's anchor and depth plane (`FG` / `MG` / `BG`), resolves foreground overlap, normalizes overlapping mask weights, and subtracts **only** active regional slots (`1`–`6`) from Slot `0` (`Global`) so unused boxes never punch empty holes in your global reference.

---

## 4-Category Automatic Model Routing

Copycat reads your active model family from the SSG bus (or inspects your wired `model` directly in standalone graphs) and routes references through the exact engine your architecture supports:

1. **Category 1 — UNet / Cross-Attention IP-Adapter (`IP-ADAPTER ACTIVE`):**
   * **Models:** `SD 1.5`, `SD 2.0/2.1`, `SDXL` (Base, Turbo, Lightning), `Pony V6`, `Illustrious` (Base, Fine-Tune, Pie), `Flux.1` (Dev, Schnell, Fast), `Chroma` (Base, Turbo), `Kolors`, and `AnimateDiff` (SD 1.5 / SDXL).
   * Loads matching CLIP-Vision and IP-Adapter weights (via `ComfyUI_IPAdapter_plus`) to patch cross-attention on `model` while passing `positive` through untouched.
   * **Subdirectory Fallback Scanning:** Checks standard `clip_vision` and `ipadapter` root paths first, then performs a case-insensitive recursive scan across nested subdirectories so weights organized into custom subfolders are still found automatically.
2. **Category 2 — Native Edit DiT (`NATIVE EDIT REF ACTIVE`):**
   * **Models:** `FLUX.1 Kontext Dev`, `FLUX.2` (`Klein 4B`, `Klein 9B`, `Dev`), `FLUX.3 Klein` (Base & Distilled), `Qwen-Image 2.1` (Base & Turbo), `Qwen-Image-Edit` (Base / 2509 / 2511), and `MOSS-Image` (Base & Turbo).
   * Encodes your reference pictures directly through your linked **`VAE`** into native reference latents attached to `positive`—requiring **zero** IP-Adapter or CLIP-Vision weights. Automatically applies timestep-zero multi-reference alignment on Qwen-Image-Edit and multi-slot reference runs.
3. **Category 3 — Experimental / Style-Ref DiT (`STYLE-REF EXPERIMENTAL`):**
   * **Models:** `Krea 2 (Raw & Turbo)`.
   * Encodes references through your linked **`VAE`** alongside Krea 2's vision-language encoder for best-effort lighting, color palette, and aesthetic style transfer rather than 1:1 facial cloning. In Mode A, Slots `1`–`6` still carry regional box metadata.
4. **Category 4 — Auto-Bypass (`AUTO-BYPASS (MODEL UNSUPPORTED)`):**
   * **Models:** Plain-text image DiTs (`Z-Image` Base/Turbo, `SD 3.5` Large/Turbo/Medium, `Sana`, `Lumina 2`, `PixArt`, `AuraFlow`, `HunyuanDiT`, `ERNIE-Image` Base/Turbo, `Anima` Base/Turbo, `Ideogram 4.0`, `NewBie-Image`) and non-AnimateDiff video DiTs.
   * Cleanly passes both `model` and `positive` through untouched so unsupported checkpoints never error or degrade.

---

## Inside the 2-Tab Studio (`⚙ Advanced Settings`)

### Tab 1 — `🎙 Master Studio Deck`
* **Dispatch & Attention Routing Policy:**
  * **Architecture Routing:** Leave on **`AUTO (Bus Lane / Model Wire Sniff)`** or select any image model family manually.
  * **Operating Mode & Mode B Fusion Strategy:** Switch between **`Mode B: Single Character Multi-Angle Fusion`** (default) and **`Mode A: Regional Multi-Character Isolation`**, and pick **`Weighted Concatenation (High Accuracy)`** or **`Normalized Average (VRAM Saver)`** for Category 1 Mode B runs (automatically locked on Categories 2 & 3 where native reference latents are unweighted).
* **7 Reference Slots (`Slot 0 (Global)` + `Slots 1`–`6`):**
  * **Upload, Deduplicate & Browse:** Drag and drop or click any slot to upload images (automatically SHA-256 deduplicated on disk so identical pictures never duplicate), or reuse staged files from the **`Asset`** dropdown. Click **`🔎`** to inspect any reference full-screen in a lightbox, **`×`** to clear a slot, or the header checkbox to enable/disable it.
  * **Target Mode (`Full Frame`, `Style`, `Face`):** Slot `0` defaults to `Full Frame`; Slots `1`–`6` default to `Face`.
  * **Optional Haar Face-Centered Square Crop (`Face` Slots):** Uses lightweight CPU Haar detection to crop a headroom-padded square (`2.2×` largest face, clamped to image bounds), falling back to an upper-center square crop if no face is found.
  * **`Full Frame` Aspect Handling:** Category 1 uses reflection-padded squaring; Categories 2 & 3 preserve aspect ratio snapped to `16px` multiples.
  * **Per-Slot `Isolate BG` Checkbox:** Strips busy backgrounds onto neutral `50%` gray using locally installed `rembg` or Mugshot's local BiRefNet ONNX helper. Performs **zero** automatic downloads and keeps the original image if no local remover is installed.
  * **Weight & Step Clamp (`0.00`–`1.00`):** Tune per-slot **`Weight`** (`0.00`–`2.00`, locked on Categories 2 & 3) and **`Clamp`** (`start_step` / `end_step`, default `0.00 / 0.75`). Step clamping applies directly to IP-Adapter steps on Category 1 and splits conditioning into native timestep intervals on Categories 2 & 3.
  * **Aligned `embeds_scaling` (`K+V` vs. `V only`):** On Category 1 models, both **Mode A** and **Mode B** apply **`K+V`** scaling to **`Face`** slots for crisp identity retention, while **`Style`** and **`Full Frame`** slots use **`V only`** scaling for clean style and composition guidance.

### Tab 2 — `🔎 Diagnostics & Setup`
* **Category 1 Models:** Displays live **`FOUND` / `MISSING`** hardware scanner checks for both **CLIP-Vision** and **IP-Adapter** weights (including subdirectory fallback discovery), along with setup instructions and direct repository links for `ComfyUI_IPAdapter_plus` and matching weights.
* **Categories 2, 3 & 4:** Hides irrelevant CLIP-Vision and IP-Adapter missing-file alerts and displays a single calm **`N/A`** row confirming the architecture is operating as designed—plus a live **`VAE Reference Encoder Link`** status row (`CONNECTED (READY)` vs. `NOT LINKED`) on Categories 2 & 3.
* **4-Category Routing Guide:** Built-in quick reference right inside the tab summarizing all four routing categories.

---

## Standalone Mode vs. Full SSG Workflow

### Standalone (Anywhere in ComfyUI)
Pair Copycat with an **SSG Smart Socket** inside any standard ComfyUI still-image graph (see `data/manuals/manual.md` for Smart Socket setup and bus lane basics).
* **Socket Inputs:** `model` *(optional; inspected automatically in standalone graphs to pick the right routing category)*, `positive` *(optional; receives native reference latents on Categories 2 & 3)*, `vae` *(optional; required for Categories 2 & 3 native reference encoding)*.
* **Socket Outputs:** `model`, `positive`.
* **Mode A (Regional) Lockout & Backend Fallback:** Outside an SSG workflow with an active **Lip Service** node on the same lane, **Mode A (Regional)** is **locked out / unavailable** — only **Mode B (Turnaround)** is accessible. On the backend, if Mode A ever executes without Lip Service regional masks, it automatically falls back to **Mode B** instead of applying unmasked references across the entire canvas.
* Even standalone, you get automatic 4-category routing, subdirectory weight fallback scanning, Haar face-centered square cropping, per-slot `Isolate BG`, `K+V` vs. `V only` scaling, lightbox inspection, SHA-256 upload deduplication, Mode B turnaround fusion, and **`A`–`E` user save banks** (up to 5 hot-swappable `.json` profiles loaded at once from unlimited saved profiles).

### In an SSG Workflow
* **With SSG Model Omnibus:** Switching checkpoints or `A`–`E` banks automatically refreshes Copycat's routing category, status banner, locked DiT controls, and Diagnostics tab.
* **With Lip Service:** In **Mode A (Regional)**, active Slots `1`–`6` (`LSA`–`LSF`) sync automatically with Lip Service regional boxes `A`–`F` (`CC1`–`CC6`), masking each slot to its full-body depth footprint while subtracting only active regional boxes from Slot `0` (`Global`).
* **With SSG Money Shot & Smart Assistant:** Reports routing category, execution mode, active bank, master strength, resolved weights, and per-slot settings (including `isolate_bg` and step windows) straight into SSG Money Shot `.txt` sidecar reports, and receives 6-angle turnaround sets from Smart Assistant's **`Ref Sheet`** macro.

---

## Workflow Notes & Tips for First-Time Users

> **Ask SSG Smart Assistant for Deeper Help:** Want tailored guidance on `Mode A` vs. `Mode B`, `Slot 0` vs. `Slots 1–6` Haar face cropping, `Isolate BG`, or 4-category model routing? **SSG Smart Assistant** *(recommended with an **8B–9B class local model**)* can search the expanded troubleshooting library (`data/assistant_kb/`), all SSG manuals, and live **Model Matrix** specs right alongside your active workflow.

* **What to expect from reference slots:**
  * **Slot `0` (`Global`)** defaults to **`Full Frame`**—use it for the overall look, lighting, outfit, or scene reference across the whole image.
  * **Slots `1`–`6`** default to **`Face`** and automatically apply a headroom-padded Haar square crop so the model locks onto facial identity instead of wasted background space.
  * Turn on **`Isolate BG`** on a slot whenever a busy bedroom or cluttered photo background starts leaking into your generated scene.
  * On **Category 2** native edit models (Flux Kontext / Flux.2 / Qwen-Image-Edit), make sure **`vae`** is linked—no IP-Adapter or CLIP-Vision downloads are needed. On **Category 3 (`Krea 2`)**, expect style, palette, and lighting guidance rather than an exact face clone. On **Category 4**, Copycat steps aside silently (`AUTO-BYPASS`) so your workflow still runs cleanly.
* **Simple starting recipe:**
  1. Leave **`execution_mode`** on **`Mode B (Turnaround)`** and **`Architecture Routing`** on **`AUTO`**.
  2. Drop **one clear, well-lit reference image** into **Slot `0` (`Global`)** (make sure its checkbox is enabled).
  3. Keep **`master_strength`** at **`1.00`** (or nudge down to **`0.70`–`0.85`** if the pose or framing feels too stiffly copied) and leave **`start_step` / `end_step`** at **`0.00 / 0.75`**.
  4. Generate one baseline image first before adding extra angles or tuning individual slot weights.
* **How `Mode A` vs. `Mode B` behaves in practice:**
  * Use **`Mode B (Turnaround)`** when every photo is the **same character** (for example, front, side, and 3/4 views). Start with **`Weighted Concatenation`** for the strongest likeness; switch to **`Normalized Average`** on Category 1 models if you want lighter VRAM use.
  * Use **`Mode A (Regional)`** when you want **different people** placed in separate areas of the same shot. Arm **Slots `1`–`6`** so Copycat auto-links them to **Lip Service** Boxes **`A`–`F`** (`LSA`–`LSF` ↔ `CC1`–`CC6`), and reserve **Slot `0` (`Global`)** for shared mood, color palette, or background.
* **Compare safely with `A`–`E` banks:** Save a clean baseline in Bank `A`, then test tweaks (like `Isolate BG`, `end_step`, or Mode A vs. Mode B) in Banks `B`–`E`.
* **Status-banner troubleshooting:** If the live banner turns amber or red, open **`⚙ Advanced Settings` → Tab 2 (`Diagnostics & Setup`)** to see the exact missing pack, weight file, or `VAE` link.

---

## Resetting
* Click **`↺ RESET`** in the Studio title bar to clear all slots and settings in the active bank back to defaults without deleting staged reference images or your other banks.
* To inspect or wipe saved Model Matrix overrides across SSG globally, open **`?` Hub Document Viewer → Saved Overrides → Complete Reset**.

---

## Technical Reference

* **Storage Paths:**
  * Staged Reference Images (SHA-256 deduplicated): `ComfyUI/input/ssg_suite/copycat/raw/`
  * Reference Crops Directory: `ComfyUI/input/ssg_suite/copycat/crops/`
  * Saved `A`–`E` Stack Banks: `ComfyUI/user/ssg_suite/stacks/copycat/`
  * Category 1 Weight Folders (root + nested subdirectory fallback): `ComfyUI/models/clip_vision/` and `ComfyUI/models/ipadapter/`
* **Relative API Routes:** `/ssg/copycat/scan_assets`, `/ssg/copycat/browse_assets`, `/ssg/copycat/upload_reference` (mirrored under `/api/ssg/copycat/...`).
* **Key Limits & Defaults:**
  * Default Execution Mode: `Mode B (Turnaround)`; Mode B Fusion Strategy default: `Weighted Concatenation` (`Normalized Average` optional on Category 1).
  * Strength & Step Defaults: `master_strength` `0.00`–`2.00` (default `1.00`, step `0.05`); per-slot `weight` `0.00`–`2.00` (default `1.00`, locked on Categories 2 & 3); `start_step` / `end_step` default `0.00` / `0.75` (`0.00`–`1.00`, step `0.05`).
  * Slot Defaults: `7` slots (`Slot 0 (Global)` enabled by default as `Full Frame`; `Slots 1`–`6` default to `Face`, disabled until armed; `Isolate BG` defaults `OFF`).
  * **Haar Face Crop Rule:** CPU frontal-face square crop uses `2.2×` largest detected face side with headroom offset and upper-center fallback.
  * **Category 1 Scaling:** Applies `K+V` scaling for `Face` slots and `V only` for `Style` / `Full Frame` slots in both Mode A and Mode B.
  * **Categories 2 & 3 Alignment:** Snaps native reference frames to `16px` multiples and applies timestep-zero multi-reference alignment on Qwen-Image-Edit and multi-slot edit runs.
  * `Isolate BG` Behavior: Composites onto neutral `50%` gray using locally installed `rembg` or Mugshot's local BiRefNet ONNX backend—zero automatic downloads, clean fallback to the original image if unavailable.

---

<p align="center"><span style="color:#DC2626">&█e █▓& R&█ &█t&█▓ █▓s ▓&r▓!</span></p>
