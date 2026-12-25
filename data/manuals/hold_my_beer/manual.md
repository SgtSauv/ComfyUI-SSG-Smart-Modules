<p align="center"><img src="web/assets/module_images/ssg_hold_my_beer.png" alt="SSG Hold My Beer"></p>

# SSG Hold My Beer — User Manual


Generating a polished image in ComfyUI normally takes a whole chain of separate boxes: an Empty Latent node for resolution, a KSampler for the base render, a second upscaler and sampler for Hi-Res polish, FlowMatch or guidance patchers for modern DiT models, an Inpaint setup when editing an existing image, a Tiled VAE Decoder so big renders don't crash your GPU, and a complicated masking tangle if you want two Character LoRAs in the same shot without their faces blending together.

**SSG Hold My Beer** brings all of that under one roof as your self-tuning image engine *(Image-Only)*. It detects your loaded checkpoint, applies calibrated Steps, CFG, Sampler, Scheduler, and FlowMatch defaults from the Central Model Matrix, and remembers your personal tweaks per checkpoint. It also handles Text-to-Image, Img2Img, masked Inpainting, and Hi-Res polishing—and automatically runs Multi-Pass Silhouette isolation whenever multiple Character LoRAs are staged. You focus on the picture; Hold My Beer handles the math and VRAM housekeeping.

---

## Everyday Controls & the 3 Latent Modes

Right on the node face, Hold My Beer gives you a clean 3-button mode bar, a live resolution/source card, and your essential sampling dials:

### The 3 Latent Modes
* **`AUTO` (Emerald):** Hands-free resolution sizing. Hold My Beer picks native resolution buckets matched to your active model—and automatically adapts to whatever aspect ratio **SSG Lip Service** broadcasts on the same lane, computing area-preserving, 64px-aligned dimensions so every checkpoint renders inside its sweet spot.
* **`MANUAL` (Cyan):** Direct pixel control. Type any exact **`width × height`** (`64`–`8192` in `8px` steps) straight into the node face when you want a custom canvas size.
* **`INGEST` (Ice Blue):** Samples an incoming image latent directly for **Img2Img** or **Inpainting**. Switching to `INGEST` automatically signals **SSG Mugshot** on the same lane to encode your input image, displays live **`SOURCE`** and **`MASK`** status right on the card, and automatically switches `denoise` between unmasked Img2Img strength and masked Inpainting strength whenever a mask is detected.

### Core Sampler Dials, Status Banner & Quick HUD Pills
* **Direct Dials:** `hires_scale` (`OFF`, `1.5x`, `2.0x`), `batch_size`, `seed` (+ `control_after_generate`; seed widgets collapse automatically when `seed_in` is wired), `steps`, `cfg`, `sampler_name`, `scheduler`, and `denoise`.
* **Native `"SSG Ideogram 4.6"` Scheduler:** Registered automatically at Pack 2 startup so **`SSG Ideogram 4.6`** appears directly in the `scheduler` dropdown (can be bypassed per workflow from Tab 1 — `Overview & VAE`).
* **Live Engine Status Banner:** A compact readout on the node face shows your active sampling engine (`FAST PASS`, `NATIVE HOOKS`, `DIT REGIONAL`, or `MULTI-PASS SILHOUETTE`), Seam Polish status (`SEAM: 0.22` or `SEAM: OFF`), and VAE mode (`TILED VAE` or `STD VAE`).
* **Quick HUD Pills:** Switch **`AUTO` / `MANUAL` / `INGEST`** and toggle Hi-Res **`OFF` / `1.5x` / `2.0x`** directly from the SSG Smart HUD without opening the modal.

---

## Global vs. Regional Sampling Profiles

Hold My Beer separates solo/global tuning from multi-character regional tuning automatically so dialing in a crowded scene never alters your everyday single-subject recipes:

* **Automatic Canvas Detection:** When a multi-character regional canvas is active on the lane, Hold My Beer automatically switches to its **Regional Profile** (overlaying the active model family's `regional_overrides` when available). On solo/global runs, it uses the family's standard global baseline.
* **Separate Remembered Settings:** Overrides are stored independently across both telemetry files:
  * **`model_pairings.json`** — `sampler_memory` stores per-checkpoint **global** settings, while `regional_sampler_memory` stores per-checkpoint **regional** settings (including `regional_denoise`).
  * **`module_defaults.json`** — Stores **`global`** and **`regional`** blocks separately so default values for each canvas mode stay isolated.
* **Isolated Editing & Resetting:** Editing or resetting settings in one profile does not silently clobber the other.

---

## Inside the 4-Tab Studio (`⚙ Advanced Settings`)

Every numeric slider readout inside the Studio is clickable—click or double-click any number to type an exact value directly.

### Tab 1 — `📊 Overview & VAE`
* **Signal Flow & Active Architecture Baseline:** Displays a live topology diagram (`MODEL → LATENT → SOLVER → OUTPUT`) alongside the **Active Architecture Model Matrix Baseline** table for your loaded checkpoint (family key, baseline sampler/scheduler, recommended step and CFG windows, unmasked vs. masked denoise targets, and architecture guidance notes).
* **Tiled VAE Decoding (`TILED VAE`):** Enabled by default (`512px` tile dimension, adjustable `256`–`2048px` in `64px` steps). When a VAE is connected to your paired Smart Socket, Hold My Beer decodes the final image directly in safe memory-friendly tiles—preventing GPU out-of-memory crashes on large or Hi-Res renders.
* **Per-Checkpoint Sampler Memory:** Whenever you tune Steps, CFG, Sampler, Scheduler, Hi-Res, Rescale CFG, FlowMatch Shift, Embedded Guidance, PAG, or NAG for a specific checkpoint, Hold My Beer remembers those choices automatically—so switching between models in **SSG Model Omnibus** restores each model's favorite recipe.
* **`↺ MATRIX` Reset:** Click the header **`↺ MATRIX`** button at any time to clear saved memory for the active checkpoint and return to clean Model Matrix baselines.

### Tab 2 — `📖 Multi-Pass Silhouette & Models`
Configures the multi-character silhouette engine and saves your preferred detector and seam settings as persistent defaults for fresh workflows:
* **`Regional Routing Engine`:** **`AUTO`** *(Matrix Default—chooses native hooks/single-pass regional or Multi-Pass Silhouette per architecture)*, **`FORCE_V8`** *(full multi-pass silhouette/footprint character isolation)*, or **`FAST_SINGLE`** *(keeps sampling in one fast pass)*.
* **`Masking Engine`:** **`AUTO`** (anatomical person silhouette detection with smooth fallback) vs. **`BOX ONLY`** (classic feathered rectangular zones).
* **Segmentation Model Selector:** Lists all installed YOLO/SAM segmentation checkpoints discovered in your ComfyUI model folders.
* **Silhouette & Blending Sliders:** **`Silhouette Dilation`** (`0`–`32`, default `10`), **`Silhouette Feather`** (`0`–`32`, default `8`), **`Regional Character Denoise`** (`0.40`–`1.00`, default `0.85`), and **`Enable Seam Polish Pass` + `Seam Polish Denoise`** (`0.05`–`0.40`, default `0.22`).
* **Persistent Module Defaults:** Changes to your detector model, masking engine, seam toggle, and seam denoise save automatically into your user defaults and carry into fresh workflows. Click **`↺ Clear Saved Defaults`** to wipe them back to stock.

### Tab 3 — `⚙ Refiner, CFG & Flow`
* **Two-Pass Latent Hi-Res Fix Refiner:** Choose **`OFF`** (1.0x native), **`1.5x`**, or **`2.0x`** bicubic latent interpolation, then dial **`Second Pass Refiner Denoise`** (`0.05`–`1.00`, default `0.35`) and **`Second Pass Refiner Steps`** (`0` = automatic step ratio, or `1`–`50` explicit steps). Native high-resolution DiT checkpoints automatically keep Hi-Res **`OFF`** so they stay sharp without redundant double-sampling.
* **Rescale CFG (UNet Contrast Protection):** (`0.00`–`1.00`; checkbox preserves slider value when off.) Tames burned contrast at high CFG (`8+`) on SD 1.5, SDXL, Illustrious, and Pony. Locks automatically on DiT models.
* **Dynamic Thresholding (UNet Contrast Protection):** (`Mimic Scale Target` default `7.0`, `Threshold Percentile` default `0.995`.) Clamps extreme latent spikes on classic UNets and locks automatically on DiT models.
* **FlowMatch Shift (DiT / Flow Tuning):** (`0.00`–`12.00`; checkbox preserves slider value when off.) Automatically seeded from the Model Matrix for FlowMatch/DiT checkpoints and locked out on standard UNets.
* **Embedded / Flux Guidance (DiT / Flow Tuning):** (`0.00`–`10.00`; checkbox preserves slider value when off.) Tunes embedded guidance strength on supported DiT checkpoints.

### Tab 4 — `🚀 Guidance Boosters`
* **`PAG` (Perturbed-Attention Guidance):** Toggle on and adjust **`PAG Scale`** (`0.00`–`10.00`, `2.0`–`3.0` sweet spot) to sharpen anatomy, structural coherence, and prompt adherence on SDXL, Flux, and DiTs with zero extra checkpoints. Leave off (`0.00`) for zero overhead.
* **`NAG` (Normalized Attention Guidance):**
  * Toggle on and tune **`NAG Scale`** (`1.0`–`15.0`, default `5.0`), **`NAG Alpha`** (`0.05`–`1.00`, default `0.25`), and **`NAG Tau`** (`1.0`–`5.0`, default `2.5`).
  * Distilled `CFG=1.0` DiT checkpoints (such as Z-Image Turbo, Flux Schnell, Krea 2 Turbo, and FLUX.2 Klein) normally ignore negative prompts—enabling **`NAG`** unlocks true negative prompt steering and automatically reveals **Lip Service's** negative prompt box on the same lane.

---

## How Hold My Beer & Lip Service Work Together on `AUTO`

When **SSG Hold My Beer** is set to **`AUTO`** on the same bus lane as **SSG Lip Service**, the two modules coordinate automatically so you never have to manually calculate resolutions, sync negative prompt boxes, or hand-draw regional masks:

1. **Effortless Resolution & Aspect Sizing:** Whenever you click a framing preset in Lip Service—or let Lip Service's Generator roll a random aspect ratio—Hold My Beer receives that aspect intent instantly and builds an area-preserving, 64px-aligned canvas sized specifically to your loaded checkpoint's native pixel budget.
2. **Stage Layout to Silhouette Isolation:** Lip Service transmits every active regional box, its chest-pin `(x, y)` anchor, depth plane (`FG` / `MG` / `BG`), character prompt, and any `2D / Anime Slot` style lock straight to Hold My Beer. When regional Character LoRAs are active, Hold My Beer uses those chest pins to lock onto the right person in Pass 0 and sculpt each character cleanly in depth order.
3. **Automatic Negative Prompt Unlock (`NAG`):** Single-conditioning DiT models hide Lip Service's negative prompt box by default. Flip **`NAG`** on in Hold My Beer's Guidance Boosters tab and Lip Service immediately opens its negative prompt field on that lane so your negative tags flow straight into normalized negative guidance.
4. **In-Step Model Switching:** Switching checkpoints or banks in **SSG Model Omnibus** coordinates both modules together—Hold My Beer loads your saved per-checkpoint sampler memory (or clean Model Matrix baselines) and sets FlowMatch/Hi-Res eligibility, while Lip Service refreshes prompt dialect, Auto Quality eligibility, and latent-grid snapping.

---

## Multi-Pass Engines & Built-In Safety Guardrails

Placing two or more Character LoRAs into one standard pass usually causes face bleed and outfit mashups—and classic rectangular regional boxes often leave harsh square seams across the background. Hold My Beer solves this automatically with two architecture-aware multi-pass engines and built-in runtime safeguards:

### How the Multi-Pass Silhouette Pipeline Works
1. **Pass 0 — Full-Canvas Blueprint:** Hold My Beer first renders the full scene cleanly with your global environment, lighting, and overall character poses so everyone shares the exact same light and perspective.
2. **3-Tier Silhouette Extraction:** Next, Hold My Beer inspects Pass 0 and matches real anatomical person silhouettes to Lip Service's `(x, y)` chest pins using a three-tier detector hierarchy:
   * **Tier 1 (Highest Precision — Optional):** **SAM 3** (ideal for closely overlapping or embracing poses).
   * **Tier 2 (Lightweight — Optional):** **SAM 2 / 2.1** (fast point-prompted separation for lower-VRAM GPUs).
   * **Tier 3 (Zero-Setup Default):** **YOLOv11x-seg** (or any installed `yolov8*-seg` checkpoint).
   * **Automatic Mask Refinement & Safety:**
     * Clamps dilation automatically when characters overlap tightly (and stays ultra-tight on `2D / Anime` slots).
     * Trims excess sky above the head crown and subtracts foreground (`FG`) cores from midground/background (`MG`/`BG`) masks so rear characters never bleed onto people in front.
     * Falls back gracefully to a smooth **Soft Radial Fallback** if silhouettes merge or a low, kneeling, or reclining pose doesn't match an upright Pass 0 outline.
3. **Isolated Character Passes — Hybrid Bulldog vs. Multi-Pass Silhouette:**
   * **Hybrid Bulldog Engine (4D UNet Checkpoints — SDXL, Pony, Illustrious, SD 1.5):** Crops cleanly around each character with neighbor-aware padding, runs a high-detail isolated pass with only that character's LoRA loaded, and stitches the result back into the canvas with smooth outer-perimeter cosine feathering.
   * **Multi-Pass Silhouette Engine (DiT & 5D Latent Models):** Runs full-frame, RoPE-safe masked passes so modern transformer positional encoding and 5D latents stay geometrically intact without crop distortion.
4. **Seam Polish Pass (`0.22` Default):** Finally, Hold My Beer runs a light whole-canvas pass using the pristine base checkpoint so lighting, skin texture, grain, and silhouette borders fuse invisibly into one finished frame.

### Built-In Safety Guardrails
* **Per-Stage VRAM Cleanup:** Between passes, Hold My Beer automatically releases temporary patched models, clears cached segmenters when needed, and flushes GPU cache so multi-character and Hi-Res renders avoid memory buildup.
* **Runtime `sdxl_lightning` Solo Guardrail:** On `sdxl_lightning` checkpoints (when `NAG` is off), pairing an SDE sampler with `CFG > 1.0` can produce Solo black screens. Hold My Beer catches this automatically at runtime, routing any SDE sampler to **`euler` + `sgm_uniform`** and clamping **`CFG` to `1.0`** so every Solo render comes out clean.
* **Smart Assistant Pass 0 Supervision:** Whenever **SSG Smart Assistant** is mounted and armed, Hold My Beer invokes a lightweight Pass 0 prompt-audit check before sampling—adding zero overhead when Smart Assistant is disarmed or unmounted.

---

## Standalone Mode vs. Full SSG Workflow

### Standalone (Anywhere in ComfyUI)
Pair Hold My Beer with an **SSG Smart Socket** inside any standard image graph (see `data/manuals/manual.md` for Smart Socket setup and bus lane basics).
* **Socket Inputs:** `model`, `positive`, `negative` *(optional; auto-zeroed when unwired on single-conditioning models)*, `clip` *(optional; used for regional Multi-Pass Silhouette character passes)*, `latent_image` *(optional; used in `INGEST` mode)*, `vae` *(optional; decodes directly with Tiled VAE when wired)*, `seed_in` *(optional; collapses seed widgets when wired)*.
* **Socket Outputs:** `IMAGE`, `LATENT`.
* Even standalone, Hold My Beer applies Model Matrix defaults, saves per-checkpoint sampler memory, runs Hi-Res, FlowMatch Shift, Embedded Guidance, PAG/NAG, Tiled VAE, and enforces the `sdxl_lightning` Solo guardrail.

### In an SSG Workflow
* **With SSG Model Omnibus:** Switching checkpoints or `A`–`E` banks instantly loads your saved per-checkpoint sampler memory or clean Model Matrix baselines.
* **With Lip Service & SSG LoRA Toolbox:** Syncs `AUTO` aspect sizing, unlocks Lip Service's negative prompt box whenever `NAG` is active on DiTs, and isolates Regional Character LoRAs inside their matching silhouettes.
* **With Mugshot:** `INGEST` mode arms Mugshot's VAE encoder and switches seamlessly between unmasked Img2Img and masked Inpainting denoise.
* **With Smart Assistant:** Runs Stage 1 Pass 0 supervision whenever Smart Assistant is armed.
* **With SSG Money Shot:** Broadcasts solver, guidance, FlowMatch, Hi-Res, and Multi-Pass Silhouette telemetry straight into SSG Money Shot `.txt` sidecar reports.

---

## Resetting
* Click **`↺ RESET`** in the Studio title bar to reset modal dials back to neutral defaults without erasing your saved per-checkpoint memory.
* Click the standardized header **`↺ MATRIX`** button to clear saved per-checkpoint sampler memory for the active checkpoint and restore clean Model Matrix defaults.
* To inspect or wipe saved overrides across SSG globally, open **`?` Hub Document Viewer → Saved Overrides → Complete Reset**.

---

## Technical Reference

* **Storage Paths:**
  * Per-Checkpoint Sampler Memory: `ComfyUI/user/ssg_suite/telemetry/model_pairings.json`
  * Persistent Module Defaults (Multi-Pass Silhouette detector, masking mode, seam blend): `ComfyUI/user/ssg_suite/telemetry/module_defaults.json`
  * Segmentation Checkpoints (optional SAM 3 / SAM 2.1 or custom YOLO-seg): `ComfyUI/models/ultralytics/segm/` or `ComfyUI/models/sams/`
* **Relative API Routes:** `/ssg/hmb/sampler_memory/load`, `/ssg/hmb/sampler_memory/save`, `/ssg/hmb/sampler_memory/reset`, `/ssg/telemetry/module_defaults`, `/ssg/telemetry/module_defaults/save`, `/ssg/models/yolo_seg`, `/ssg/models/seg_tier`.
* **Key Limits & Defaults:**
  * Manual Dimensions: `64`–`8192px` (`8px` step); `AUTO` snaps area-preserving dimensions to `64px` multiples.
  * Hi-Res Refiner: `OFF` / `1.5x` / `2.0x`; denoise `0.05`–`1.00` (default `0.35`); steps `0` (`Auto Ratio`)–`50`. Automatically held `OFF` on native high-resolution DiTs.
  * Architecture & Boosters: Rescale CFG `0.00`–`1.00`; Dynamic Thresholding Mimic Scale default `7.0` / Percentile `0.995`; FlowMatch Shift `0.00`–`12.00`; Embedded Guidance `0.00`–`10.00`; PAG Scale `0.00`–`10.00`; NAG Scale `1.0`–`15.0` (default `5.0`), Alpha `0.05`–`1.00` (default `0.25`), Tau `1.0`–`5.0` (default `2.5`).
  * Multi-Pass Silhouette Masking: Dilation `0`–`32` (default `10`), Feather `0`–`32` (default `8`), Regional Denoise `0.40`–`1.00` (default `0.85`), Seam Polish Denoise `0.05`–`0.40` (default `0.22`).
  * Tiled VAE: Default `ON` at `512px` (`256`–`2048px`).
  * `sdxl_lightning` Solo Guardrail: When `NAG` is off on `sdxl_lightning`, SDE samplers override to `euler` + `sgm_uniform` and `CFG > 1.0` clamps to `1.0`.

---

<p align="center"><span style="color:#DC2626">T#¤ #¤█ ¤█# B#¤█o¤ w¤█ h█#¤!</span></p>
