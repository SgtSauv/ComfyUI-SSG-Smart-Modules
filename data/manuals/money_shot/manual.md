<p align="center"><img src="web/assets/module_images/ssg_money_shot.png" alt="SSG Money Shot"></p>

# SSG Money Shot — User Manual


ComfyUI's stock Save Image node dumps every experiment into one giant output folder with generic names, forces you to swap nodes when you only want a quick preview without filling your hard drive, and leaves you digging through raw JSON blobs later when you want to remember what actually made a great render work.

**SSG Money Shot** is your output vault for both still images and video frame batches *(Video-Capable)*. It previews your latest render right on the node face, sorts files automatically into dynamic folders by model or date, and exports in `PNG`, `JPEG`, or `WEBP` (including lossless WebP). It also offers one-click workflow metadata scrubbing, a gentle completion chime, and a human-readable **`.txt` Sidecar Report** saved right beside every image.

---

## Everyday Controls on the Node Face & Title Bar

SSG Money Shot keeps its node face sleek so your latest render takes center stage while quick controls stay one click away:

* **Live Preview Canvas:** Displays the latest saved or previewed image directly on the node face.
* **Quick HUD Pills:** Right from the SSG Smart HUD—without opening the modal—click **`SAVE` / `PREV`** to toggle between writing to disk and temporary preview-only mode, or click **`PNG` / `JPEG` / `WEBP`** to cycle your export format on the fly.
* **Studio Title Bar Controls (`⚙ Advanced Settings`):**
  * **Bus Lane & Model Badges:** Shows the active lane (`B1`–`B5` or `B0`) and active checkpoint family.
  * **Last Render Telemetry (`⏱ LAST: X.Xs` & `AT: HH:MM:SS`):** Tracks how long your last run took and the exact clock time it finished.
  * **`💾 SAVE TO DISK` / `👁 PREVIEW ONLY`:** Instant switch between archiving to your ComfyUI output folder and writing to temporary preview storage only (skipping disk saves and sidecar writes).
  * **`↺ RESET`:** Restores factory routing and export defaults (`SSG_%model%_%date:yyyyMMdd%`, `PNG`, empty subfolder, metadata embedded, chime on, sidecar and cleanup toggles off).

---

## Inside the 2-Tab Studio (`⚙ Advanced Settings`)

Double-click any slider readout inside the Studio to type an exact number directly.

### Tab 1 — `📁 Destination & Routing`
* **`📂 Open Output Folder`:** Opens your active destination folder directly in your computer's file explorer (creating it automatically if it does not exist yet).
* **Output Subfolder & Quick-Select Chips:** Type any relative folder path—or click a quick-select chip (`renders`, `upscales`, `portraits`, `landscapes`, `batch`, `test`) to jump straight to a clean folder.
* **Nested Subfolder Prefix Routing:** Nested folder paths work seamlessly inside **both** the **Output Subfolder** field and the **Filename Prefix** field (for example, `renders/%model%/%date:yyyy-MM%` in Subfolder or `portraits/closeups_%counter%` in Filename Prefix). SSG Money Shot merges both paths safely, ignores stray traversal segments, and creates any missing nested folders automatically before writing your image and `.txt` sidecar.
* **Filename Prefix & Dynamic Token Injector:** Click into either the **Output Subfolder** or **Filename Prefix** text box (the active target highlights in cyan), then click any token chip to insert it with smart `/` or `_` spacing:
  * **`%model%`** (Active Model Name)
  * **`%counter%`** (Zero-padded sequence counter, e.g. `00001`; also supports custom padding like `%counter:3%`)
  * **`%date:yyyy-MM-dd%`** (ISO Date)
  * **`%date:yyyyMMdd%`** (Compact Date)
  * **`%date:yyyyMMdd_HHmmss%`** (Full Timestamp)
  * **`%date:yyyy-MM%`** (Year-Month)
  * **`%date:dd%`** (Day)
  * **`%date:HHmmss%`** (Time)

### Tab 2 — `⚙ Format & Advanced`
* **Format & Export Parameters:**
  * **`PNG`:** Lossless archival output with adjustable **Compression (`0`–`9`, default `4`)**.
  * **`WEBP`:** Compact web-friendly output with **`Quality` (`10`–`100`, default `90`)** or a one-click **`Lossless`** toggle (which locks quality at `100` automatically).
  * **`JPEG`:** Lightweight sharing output with **`Quality` (`10`–`100`, default `90`)**.
* **Completion Audio Chime:** Toggle **`🔔 Chime: ON`** / **`🔕 Mute: OFF`** and dial **`Volume` (`0%`–`100%`, default `50%`)**. Turning the chime on plays a quick preview tone so you can hear your level right away.
* **Workflow Metadata Embedding & Privacy Scrubbing:**
  * **`Embed Metadata: YES`:** Embeds clean ComfyUI workflow JSON into PNG text chunks or WebP/JPEG EXIF while trimming bulky cached preview/sidecar blobs and inactive bank slots so files stay lean.
  * **`Sanitize: SCRUBBED`:** Writes zero prompt or workflow data so shared images stay private.
* **Telemetry Report Sidecar:** Toggle **`📄 Sidecar .txt: ON`** / **`OFF`** to write a matching `.txt` recipe report beside every saved image.
* **Optional Post-Save Memory Cleanup Checkboxes (Both Default `OFF`):**
  * **`RAM Clean (gc.collect after save)`:** Triggers Python garbage collection immediately after saving.
  * **`VRAM Clean (unload models & empty cache after save)`:** Unloads resident models and clears GPU cache right after saving.
  * *Practical Note:* Leaving both unchecked is recommended for normal daily runs—ComfyUI and SSG already manage memory smoothly on their own, and keeping models warm in VRAM makes back-to-back renders much faster. These two toggles are available whenever you are troubleshooting, benchmarking, or working on tight hardware where you want a clean slate after every save.

---

## Headline Feature: The `.txt` Sidecar Report

Flip **`📄 Sidecar .txt: ON`** and SSG Money Shot saves a formatted, plain-English `.txt` report right next to every saved image (matching its exact filename). Even in a standalone graph, SSG Money Shot inspects upstream loaders, samplers, and prompt nodes to record your core recipe.

**When running inside an SSG pipeline, the `.txt` sidecar report delivers a full, coherent, complete breakdown of everything that happened during that generation**—combining live backend bus telemetry with live execution graph inspection so nothing is stale or missing:

* **Run & Model Summary:** Saved filename, timestamp, stage duration, active model name, detected architecture family, and exact output resolution (`W x H`).
* **Exact Solver & Guidance Breakdown:** Seed, Steps, CFG Scale, Sampler, Scheduler, Base Denoise, Two-Pass Hi-Res scale, plus active DiT and booster settings whenever engaged—**FlowMatch Shift**, **Embedded Guidance**, **PAG Scale**, and **NAG Guidance** (Scale, Alpha, and Tau).
* **Accurate Auto-Zeroed Negative Conditioning Labels:** When a single-conditioning checkpoint auto-zeroes negative conditioning, SSG Money Shot identifies the exact architecture family and logs **`Negative Conditioning: Auto-Zeroed (Single-Cond Distilled UNet)`** for single-conditioning distilled UNets versus **`Negative Conditioning: Auto-Zeroed (Single-Cond DiT)`** for single-conditioning DiTs.
* **Prompts, Dialect & Regional Stage:** Conditioning dialect, active rolled Theme Card (or Manual Mode), full Global Positive and Negative prompts, plus every **Regional Conditioning Zone** with box index, color, normalized coordinates, and compiled character prompt.
* **Complete 3-Tier LoRA Inventory:** Lists every active LoRA grouped cleanly as **`[Global]`**, **`[Region #]`**, and **`[Detailer]`**, complete with applied weight and primary `[Anchor]` trigger.
* **Reference & ControlNet Passes:**
  * **SSG Copycat:** Routing group and mode, execution mode (`Mode A` / `Mode B`), active bank, master strength, and every active slot's filename, target mode, weight, and step range.
  * **SSG Puppeteer:** Mode (Standalone or Bus Lane), architecture, master strength, composited pose box count, and per-slot ControlNet type, model, source, strength, and step range.
* **Multi-Pass Silhouette, Detailer & Finishing Reports:**
  * **SSG Hold My Beer (Multi-Pass Silhouette):** Active segmentation model and mode, mask dilation/feather geometry, isolated character pass count and denoise, and Seam Polish status.
  * **SSG Catfishin' (Full 7-Pass Breakdown):**
    * Primary **`Face`** pass: detector, traversal order, guide size, crop factor, dilation, feather, solver, Symbiosis macro, and face positive/negative prompts.
    * Remaining 6 passes (**`Eyes`**, **`Hands`**, **`Feet`**, **`Hair & Head`**, **`Clothing`**, and **`Anatomy`**): individual status readouts including executed patch counts, detectors, denoise, crop factor, and feather.
  * **SSG Spit Shine:** Active preset chip, finishing stage, super-resolution scale and upscaler model, 3D `.cube` LUT and intensity, emulsion grain, and optical bloom/halation.
* **Smart Assistant Audit Summary:** Whenever **SSG Smart Assistant** is active and sidecar reports are enabled, SSG Money Shot automatically appends its concise **`SSG Smart Assistant Audit Summary`** (up to the last 20 summary lines) at the bottom of the report.

---

## Standalone Mode vs. Full SSG Workflow

### Standalone (Anywhere in ComfyUI)
SSG Money Shot works as a complete, drop-in output vault at the end of any standard ComfyUI image or video workflow. Pair it with an **SSG Smart Socket** (see `data/manuals/manual.md` for Smart Socket setup and bus lane basics):
* **Socket Inputs:** `image` (standard 4D still image batch or 5D video frame batch).
* **Socket Outputs:** `image` (clean passthrough of your original tensor), `filename` (saved filename string).
* Even completely standalone, you get live node-face preview, `SAVE` / `PREV` mode switching, nested subfolder and filename-prefix routing, dynamic date/model/counter tokens, `PNG` / `JPEG` / `WEBP` export, lean metadata embedding or complete privacy scrubbing, completion audio chime, optional post-save RAM/VRAM cleanup checkboxes, and `.txt` sidecar reports (automatically reading upstream checkpoint loaders, LoRA loaders, samplers, and prompt nodes from your ComfyUI graph).

### In an SSG Workflow
* **With SSG Model Omnibus:** Pulls the exact loaded checkpoint name and architecture family for `%model%` folder/file tokens and sidecar report headers.
* **With Lip Service & Hold My Beer:** Captures dialect, rolled theme card, Global and Regional prompts, solver and Hi-Res settings, FlowMatch/Embedded Guidance/PAG/NAG telemetry, Multi-Pass Silhouette passes, and accurate single-conditioning auto-zeroed negative labels (`Single-Cond Distilled UNet` vs. `Single-Cond DiT`).
* **With SSG LoRA Toolbox, Copycat & Puppeteer:** Records all `[Global]`, `[Region #]`, and `[Detailer]` LoRAs with weights and anchors, Copycat slot and routing details, and Puppeteer ControlNet/pose summaries.
* **With Catfishin':** Logs the full 7-pass detailer breakdown.
* **With Spit Shine:** Logs active finishing preset, scale, LUT, grain, and halation settings.
* **With Smart Assistant:** Appends the audit summary whenever enabled.

---

## Resetting
* Click **`↺ RESET`** in the Studio title bar to restore SSG Money Shot's routing, format, audio, metadata, sidecar, and cleanup controls to factory defaults without changing your active bus lane.

---

## Technical Reference

* **Output Locations:**
  * Disk Save Mode (`SAVE`): `ComfyUI/output/<subfolder>/<prefix_subdirs>/`
  * Preview-Only Mode (`PREV`): ComfyUI temporary directory (no permanent files or `.txt` sidecars written)
* **Relative API Routes:** `/ssg/open_output_folder` (opens the active target folder in the OS file explorer).
* **Key Limits & Defaults:**
  * Default Filename Prefix: `SSG_%model%_%date:yyyyMMdd%` (empty subfolder by default; auto-appends `_00001` sequence counter when `%counter%` is omitted).
  * Default Export Format: `PNG` (`Compression` `0`–`9`, default `4`); `WEBP` & `JPEG` `Quality` `10`–`100` (default `90`), with optional `Lossless` mode for `WEBP`.
  * Audio Chime: Default `ON` at `50%` volume (`0%`–`100%`, `5%` step).
  * Metadata & Sidecar Defaults: `Embed Metadata` defaults `ON` (automatically stripping cached preview/sidecar blobs and inactive bank slots from embedded JSON); `Sidecar .txt` defaults `OFF`.
  * Post-Save Memory Cleanup Defaults: `RAM Clean` defaults `OFF`; `VRAM Clean` defaults `OFF`.
  * Smart Assistant Sidecar Window: Appends up to the last `20` summary lines under `SSG Smart Assistant Audit Summary:` when sidecar reports and Smart Assistant are both active.
  * Batch & Video Support: Accepts both 4D still batches and 5D video frame batches, writing each frame cleanly while passing the original tensor through unmodified.

---

<p align="center"><span style="color:#DC2626">▓▒^ ▒^g ^▓d ▓u^▓o^ ▒a▓ ^e▒^!</span></p>
