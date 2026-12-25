<p align="center"><img src="web/assets/module_images/ssg_model_audition.png" alt="SSG Model Audition"></p>

# SSG Model Audition


**SSG Model Audition** is a side-by-side image model tester and cleanup studio. Pick the image models you want to compare, choose a test scene and visual style, click run, and it generates matching sample pictures from every model in one batch. When you finish reviewing the results, you can check off any models you do not want to keep and move them—along with all of their companion preview and info files—into a safe `_Quarantine` folder in one click, without permanently deleting anything.

It is a completely self-contained tool: drop it on the canvas, use its buttons, and open its full-screen comparison grid whenever you are ready. For general ComfyUI and pack-wide basics, see the Master Manual (`data/manuals/manual.md`).

> **Recommended Test Base:** When comparing checkpoints, run a strong, familiar **character LoRA with good tags — especially physical tags** — as your base. This makes it much easier to judge likeness, anatomy, and prompt adherence across models. **Single-trigger character LoRAs are not the best choice** for auditioning.

---

## Node Face Controls

The node face gives you every quick control in 7 compact rows:

1. **Status Banner (Top Row):** A full-width readout showing how many models are currently selected, how many styles are enabled, and the total number of renders queued (or how many models are available when none are picked yet). It is purely informational.
2. **Rating & Preset Row:**
   - **SFW / NSFW Toggle:** Switches between safe-for-work and adult test scenes.
   - **Preset Dropdown:** Offers 3 curated test scenes per rating mode:
     - *SFW:* `Cyberpunk Rain Street`, `Sunlit Alpine Meadow`, `Royal Stone Courtyard`
     - *NSFW:* `Open-Air Hot Spring`, `Solo Explicit Anatomy`, `Neon Cyberpunk Boudoir`
3. **Character LoRA Picker (`LoRA`):** A full-width button that opens a folder tree to pick an optional Character LoRA (or leave it on `None`). There is no strength box on the node face—recommended strength and matching SFW/NSFW trigger words are read automatically from the LoRA's sidecar info.
   - **Automatic Family Filtering:** Picking a Character LoRA automatically narrows the model list inside the full-screen modal to checkpoints compatible with that LoRA's model family. Setting it back to `None` shows all installed model families again.
4. **Medium Checkboxes:** Inline checkboxes to pick any combination of visual styles to test every model against: **`Raw`** (`None (Raw)`), **`Photo`** (`Photorealism`), **`3D CGI`**, and **`Anime`**.
5. **Seed Row:** Direct **Seed** number box, **`S1`–`S5`** button to cycle through 5 curated benchmark seeds, and **`🔒` Lock / `🎲` Randomize** toggle.
6. **Action Row:**
   - **`▶ Run Audition` / `⏹ Stop`:** Starts the batch across every selected model and style (or opens the model picker if none are selected yet), and stops cleanly between renders while freeing memory.
   - **`🖼 Call Grid`:** Opens the full-screen **Cull & Quarantine Grid** modal.
7. **Progress & Status Footer:** Live progress bar with completed/total render counts and a single-line status readout showing the active style and model, completion summary, or detected LoRA triggers.

---

## Full-Screen Cull & Quarantine Grid

Click **`🖼 Call Grid`** on the node face to open the full-screen comparison modal.

### Title Bar
Mirrors your active status and controls across the top:
- Selected-model count and render progress badges.
- **Session Dropdown:** Switch between the live batch and saved past audition runs.
- **`▶ Run Audition` / `⏹ Stop`:** Start or stop a batch without closing the grid.
- **`⟳` Refresh:** Rescans installed models and refreshes saved sessions.
- **`✕` Close:** Closes the modal (pressing `Esc` also closes it when no lightbox or dialog is open).

### Collapsible Left Sidebar (`◀ Hide` / `▶ SHOW MODELS`)
Takes about one-third of the modal width when open so you can browse checkpoints alongside your results, and collapses down to a thin **`▶ SHOW MODELS`** vertical rail to give the comparison grid full screen width:
- **Action Bar:** **`⊞ Expand All`**, **`⊟ Collapse All`**, **`Select Shown`** (checks every currently visible model), and **`Clear`** (unchecks all selected models).
- **Family Filter Pill:** Appears automatically when a Character LoRA is selected on the node face, showing which model family the tree is narrowed to.
- **Folder & Model Tree:** Tri-state folder checkboxes, individual model checkboxes, file sizes, mini thumbnails, and family/variant badges.
- **Delayed Hover Preview:** Hover over any model row for **475ms** to pop out a larger preview popover (supports images and looping preview videos). Previews load lazily on demand and hide automatically when the sidebar is collapsed, a batch is running, or your pointer moves off the row.


### Multi-Band Comparison Grid
Results stream into separate horizontal style bands as renders complete:
- **`00 • NONE (RAW AS-IS)`**
- **`01 • PHOTOREALISM`**
- **`02 • 3D CGI`**
- **`03 • ANIME`**

Each card displays the render thumbnail, model name, folder path, file size in GB, and a **`Quarantine Model`** checkbox.

### Keyboard Lightbox
Click any thumbnail to open it full-screen:
- **`←` / `→`:** Step through models in the current style band.
- **`↑` / `↓`:** Compare the exact same model across your rendered styles.
- **`Q`:** Mark or unmark the current model for quarantine.
- **`Esc` or Click:** Close the lightbox and return to the grid.

### Synced Quarantine & Confirmation Footer
Checking **`Quarantine Model`** on a card marks that model in red across **all** style bands at once and writes the running total count and **reclaimed GB** readout into the sticky footer:
- **`Clear Marks`:** Unchecks every pending quarantine mark.
- **`☣ Quarantine Selected Models + Sidecars`:** Opens a confirmation list showing every marked model and exact disk space to reclaim. Confirming moves each model file and its matching companion files (previews, JSON/metadata, info, text notes, hashes, YAML) safely into `<checkpoints_dir>/_Quarantine/<subfolder>/`. Nothing is permanently deleted.

---

## Technical Reference

- **Module Files:** `modules/model_audition.py`, `web/js/ssg_model_audition.js` (node class: `SSGModelAudition`).
- **Session Storage:** `ComfyUI/output/Model_Audition/<YYYYMMDD_HHMMSS>/` containing rendered PNGs (with embedded metadata) and `session_manifest.json` (up to 30 most recent sessions listed in the dropdown).
- **Quarantine Destination:** `<checkpoints_dir>/_Quarantine/<subfolder>/`, moving matching `.safetensors`/`.ckpt`/`.pt` weights plus companion suffixes (`.metadata.json`, `.civitai.info`, `.info`, `.json`, `.txt`, `.preview.*`, `.png`, `.jpg`, `.jpeg`, `.webp`, `.sha256`, `.yaml`).
- **Settings Resolution Priority:** Resolves per-checkpoint sampler, scheduler, steps, CFG, and native dimensions from `model_pairings.json` (`sampler_memory`) → sibling sidecar metadata (`.metadata.json`, `.civitai.info`, `.info`, `.json`) → `ssg_model_matrix.py` family defaults (native resolution buckets with zero upscaling, snapped to spatial compression).
- **`sdxl_lightning` Safeguard:** Automatically uses `euler` + `sgm_uniform` in place of SDE samplers and caps CFG at `1.0`.
- **Prompt Dialect Translation:** Automatically translates curated presets and optional Character LoRA trigger tags into each model's native dialect (Booru tags with quality prefix, Pony score syntax, hybrid, or natural prose) and clears negative prompts on single-conditioning / Flux families.
- **Memory Management:** Executes explicit model unload (`unload_all_models`), `soft_empty_cache`, Python `gc.collect()`, and `torch.cuda.empty_cache()` between checkpoints during batch runs and on stop.
- **Live Progress Event:** WebSocket message `ssg_audition_progress`.
- **Relative HTTP Routes:**
  - `GET /ssg/audition/models`
  - `GET /ssg/audition/lora_meta`
  - `GET /ssg/audition/preview_prompt`
  - `POST /ssg/audition/run`
  - `POST /ssg/audition/stop`
  - `GET /ssg/audition/status`
  - `GET /ssg/audition/sessions`
  - `GET /ssg/audition/image`
  - `GET /ssg/audition/preview`
  - `POST /ssg/audition/quarantine`
  - `GET /ssg/lora/metadata` (used for front-face Character LoRA family detection)

---

<p align="center"><span style="color:#DC2626">█#¤ #¤█ ¤█# B#t█#n #¤█ h█re!</span></p>
