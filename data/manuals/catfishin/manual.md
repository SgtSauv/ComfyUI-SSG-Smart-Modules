<p align="center"><img src="web/assets/module_images/ssg_catfishin.png" alt="SSG Catfishin'"></p>

# SSG Catfishin' — User Manual


**SSG Catfishin'** is an automatic touch-up artist for faces and key body details. After your image or video is generated, it finds faces, eyes, hands, feet, hair, clothing, and anatomy regions, zooms in on each one, sharpens the details cleanly, and blends the polished area straight back into the picture. It also includes a **Beauty Salon** deck for makeup, eye color, piercings, and subtle facial expressions. *(Video-Capable)*

---

## Node Face & Quick Switches

* **Top Controls:** Pair the node, click **`⚙ Advanced Settings`** to open the full 5-tab studio, and watch the live status bar (`Passes: X · LoRA: Y`).
* **7 Direct Pass Switches:** Turn **`Face`**, **`Eyes`**, **`Hands`**, **`Feet`**, **`Hair`**, **`Clothing`**, and **`Anatomy`** on or off right from the node face without opening the modal.
* **Quick HUD Pills:** Toggle **`ACTIVE` / `BYPASS`**, check the active pass badge **`D:0`–`D:7`** (click to jump directly to the **Detailers** tab), and switch between your **`A`–`E` user save banks** (up to 5 `.json` save profiles loaded at once for instant hot-swapping).

---

## Inside the 5-Tab Studio

### `📊 Overview`
Shows your active model family, dialect formatting, expression sync status, live compiled face prompts, and extra Positive/Negative append boxes. Includes **Per-Checkpoint Detailer Memory** and the standardized header **`↺ MATRIX`** button to return the current checkpoint to built-in starting values.

### `💄 Salon`
Pick makeup styles and shades (**Eyeliner**, **Eyeshadow**, **Blush**, **Lipstick** with 16-color swatches and finishes), plus **Complexion**, **Accents**, **Facial Piercings**, and **Full Visages / Tattoos**.

### `✨ Eyes & Optics`
Tune eye shapes, sclera/pupil options, and **Iris Master Pigments**. Switch between **`BOTH`**, **`LEFT`**, and **`RIGHT`** to create clean two-tone heterochromia in two clicks.

### `✨ Micro Expressions`
Always accessible (never locked out by **Symbiosis**), this tab covers brow, eyelid, gaze, mouth, tongue, and subtle physiological details and includes an in-tab **`Auto` / `Manual`** toggle:
* **`Auto`:** Micro-expression cards are dimmed and non-interactive. Catfishin' uses rolled **Symbiosis** macro expressions synced from **Lip Service** (or sniffs face and expression tokens from upstream manual prompts).
* **`Manual`:** Micro-expression cards unlock for direct selection. Catfishin' uses your selected micro-expression chips instead of Symbiosis macro injection.

### `🛠️ Detailers` (7-Pass YOLO Pipeline)
Fine-tune each pass independently (`enabled`, detector dropdown, `denoise`, `crop_factor`, `feather`, and `min_drop_size`). Use **`⬇ Download All Best Winners (Missing)`** to fetch any missing recommended detectors in one click.

* **Face:** Defaults to **`⚡ Auto (Anime / Realism Sniffer)`**, picking an anime segmentation detector for anime/booru models and a realism detector for photo/DiT models automatically.
* **Eyes:** High-resolution eye segmentation supporting three modes—**`preserve`** (protects original irises during the face pass), **`refine`** (sharpens eyes in a dedicated pass), or **`both`** (default). Eye color and heterochromia carry over from the character's prompt or DNA, and fallback eye tags match the model's writing style automatically.
* **Hands & Fingers / Feet & Toes:** Precision hand detection and **`⚡ Auto`** anime/realism foot detection.
* **Hair & Head / Clothing / Anatomy:** Dedicated segmentation passes for hair strands, outfits, and body regions (with selectable full-skin alternatives).

---

## Standalone Mode vs. SSG Workflow

### Standalone (Anywhere in ComfyUI)
Works inside any standard image or video graph. For general socket setup and wiring concepts, see **`data/manuals/manual.md`**.
* **Inputs:** `image` (4D still or 5D video batch), `model`, `clip`, `vae`, and optional `seed_in`.
* **Outputs:** `image`.

### In an SSG Workflow
* **With SSG Model Omnibus:** Loads saved per-checkpoint detailer tuning (or calibrated Model Matrix starting values) when you switch models or banks, and strips unsupported prompt weighting on DiT models.
* **With SSG LoRA Toolbox:** Applies the isolated **Detailer** LoRA stack inside detailer crops while leaving the main generation pass untouched.
* **With Lip Service:** Syncs facial expression intents, isolates each character's regional Character LoRA on multi-person scenes, and pulls matching regional traits (`face`, `eyes`, `hair`, `clothing`, `anatomy`, `hands`, `feet`) into each active pass.
* **With Smart Assistant:** Supports an optional **Stage 2 Pre-Catfishin'** anatomy check that can route Face, Hands, and Feet passes dynamically.
* **With SSG Money Shot:** Writes per-pass detector, denoise, crop, feather, and patch-count summaries into `.txt` sidecar reports.

---

## Saving & Resetting

* **Title-Bar `↺ RESET`:** Clears active salon chips and pass toggles in the current bank while keeping checkpoint memory intact.
* **Detector Choice Memory:** Picking a detector manually locks that choice across reloads and model switches.
* **Saved Overrides & Complete Reset:** To inspect or wipe saved default overrides without touching files on disk, open **`?` Hub Document Viewer → Saved Overrides → Complete Reset**.

---

## Technical Reference

* **Core Files:** `modules/catfishin.py`, `web/js/ssg_catfishin.js`, `web/js/engines/ssg_catfishin_studio.js`, `web/js/engines/ssg_catfishin_state.js`, `web/js/engines/ssg_catfishin_compiler.js`, `data/core/ssg_dit_head_refiner.py`.
* **Primary Face Defaults:** `guide_size: 1024`, `bbox_crop_factor: 2.8`, `feather: 24`, `denoise: 0.22` (Model Matrix calibrates `face_denoise` across `0.17–0.30` and `face_feather` across `24–28px`).
* **Eyes Pass Defaults:** `Anzhc Eyes -seg-hd.pt`, `denoise: 0.42`, `crop_factor: 1.9`, `feather: 5`, `min_drop_size: 12`, `eye_mode: "both"`.
* **Winner Registry (`BEST_PACK_WINNERS`):** `Anzhc Face seg 640 v3 y11n.pt`, `Anzhc Face seg 768MS v2 y8n.pt`, `face_yolov9c.pt`, `Anzhc Eyes -seg-hd.pt`, `hand_yolov9c.pt`, `foot_anime_yolo11m_v3.pt`, `foot_yolov8x_v2.pt`, `Anzhc HeadHair seg y8m.pt`, `deepfashion2_yolov8s-seg.pt`, `Anzhc Breasts Seg v1 1024m.pt` (full-skin alternatives: `skin_yolov8m-seg_400.pt`, `skin_yolov8n-seg_800.pt`).
* **Detector Storage:** Segmentation (`-seg`) models prioritize `models/ultralytics/segm/` to keep native polygon masks; bounding-box detectors use `models/ultralytics/bbox/` (also scanning `yolo/` and `facedetection/`).
* **Fallback Prompting & Double-Cook Guard:** Booru/anime eye fallback uses `detailed eyes, intricate iris, clear pupils, crisp eyelids, sharp eyelashes, glossy catchlights` while realism/DiT uses natural phrasing. When upstream `dit_head_refiner_completed` is set, redundant full face/hair rebuilds are skipped automatically unless an explicit face override is active.
* **Persistent Overrides:** Manual detector selections set `model_explicit: true` in `salon_config` and save to `ComfyUI/user/ssg_suite/telemetry/module_defaults.json`. Per-checkpoint tuning saves to `ComfyUI/user/ssg_suite/telemetry/model_pairings.json` (`catfishin_memory`). User save bank profiles save in `ComfyUI/user/ssg_suite/stacks/catfishin/`.
* **Relative API Routes:** `/ssg/catfishin/list`, `/ssg/catfishin/yolo_status`, `/ssg/catfishin/download_yolo`, `/ssg/catfishin/download_best_pack`, `/ssg/catfishin/sampler_memory/load`, `/ssg/catfishin/sampler_memory/save`, `/ssg/catfishin/sampler_memory/reset`, `/ssg/matrices/expression`, `/ssg/telemetry/module_defaults`, `/ssg/telemetry/module_defaults/save`, `/ssg/telemetry/module_defaults/clear`.

---

<p align="center"><span style="color:#DC2626">&█e █▓& R&█ &█t&█▓ █▓s ▓&r▓!</span></p>
