<p align="center"><img src="web/assets/module_images/ssg_mug_shot.png" alt="SSG Mugshot"></p>

# SSG Mugshot — User Manual


**SSG Mugshot** is an image loader, folder batch runner, mask painter, and automatic cutout tool all in one place. Use it to load a single picture, step through a folder of images, accept live image or video frames, paint or auto-detect the exact area you want to edit, crop or pad it to a target aspect ratio, and prepare it for editing or inpainting. *(Video-Capable)*

---

## Node Face & Quick Pills

* **Image Picker & Live Preview:** Choose or upload an image and view the image with its active mask layered directly on the node face. Picking a different file clears any leftover mask automatically so old selections never bleed onto the next image.
* **`⚙ Advanced Settings`:** Opens the 2-tab studio (**Mask Studio** and **Settings**).
* **Quick HUD Pills:** See whether Mugshot is in **`IMG`** (single image) or **`DIR`** (folder batch) mode, whether **`MASK`** is active, and whether **`VAE: ARMED` / `VAE: AUTO`** is ready.

---

## Inside the 2-Tab Studio

### `🎨 Mask Studio`
Paint, refine, or auto-detect clean masks right inside ComfyUI:
* **Brush & Canvas Tools:** Zoom (`15%–800%`), **`🔍 Reset View`**, **`🖌 Paint`**, **`🧹 Eraser`** (`1–250px`), **`↶ Undo` / `↷ Redo`** (24 steps), **`⇄ Invert`**, **`💾 Save Mask`** (locks your mask so headless auto-segmentation preserves it), and **`✖ Clear`**.
* **BiRefNet Subject Cutout:** One-click **`Person / Subject`** or **`Background (Invert)`** separation.
* **ATR + SAM 3 / SAM 2.1 Garment Parsing:** One-click **`Upper Body`**, **`Lower Body`**, **`Full Outfit`**, and **`Face & Skin`** masks.
* **`🎯 Point-Snap`:** Click directly on an object to snap a mask to it—Left-Click adds areas, and Right-Click or `Shift+Click` subtracts areas.

### `⚙ Settings`
* **Directory Batching:** Switch between **`Single Image`** and **`Directory Batch`**, set **`Folder Path`**, **`Recursive`**, **`Sort Order`**, **`Chunk Size`**, **`Batch File Limit`**, **`Batch Cursor`** (`↺ Reset to Start`), and **`Headless Auto-Mode`**.
* **Geometry & Framing:** Choose **`Target Ratio`** (`Original`, `1:1`, `16:9`, `9:16`, `4:3`, `3:4`, `21:9`), **`Crop Mode`** (`Center Crop` or `Pad / Letterbox`), and **`Max Resolution`** (`2048px` default).
* **Mask & VAE Conditioning:** Adjust **`Mask Grow Pixels`** (`0–64px`), **`Mask Feather Radius`** (`0–32px`), **`Invert Mask`**, **`Encode Mask to Latent`**, and **`Tiled VAE Encode`** (`512px` default).

---

## Standalone Mode vs. SSG Workflow

### Standalone (Anywhere in ComfyUI)
Drop Mugshot into any standard image or video workflow. For general socket setup and wiring concepts, see **`data/manuals/manual.md`**.
* **Inputs:** `image_in` (optional live image or 5D video batch), `vae` (optional image or 3D video VAE).
* **Outputs:** `image`, `mask`, `latent` (includes packed `noise_mask` when a VAE is connected).

### In an SSG Workflow
* **With Hold My Beer:** Switching Hold My Beer to **`INGEST`** signals Mugshot (`VAE: ARMED`) to encode your loaded image and mask automatically. Mugshot also shares incoming dimensions and mask state (`DETECTED` vs. `NONE (FULL FRAME)`) so Hold My Beer picks the matching Img2Img or Inpaint denoise and engages masked diffusion automatically.
* **With Smart Assistant:** Supports the Co-Pilot **`Mugshot Edit`** macro for face-preserving edit, pose, and inpaint routing.

---

## Saving & Resetting

* **Title-Bar `↺ RESET`:** Clears the active mask and restores framing, mask, and VAE controls to clean starting values.
* **Remembered Preferences:** Preferred framing, mask grow/feather, and VAE defaults save automatically so every fresh Mugshot starts the way you like.
* **Saved Overrides & Complete Reset:** Inspect or clear saved default overrides inside **`?` Hub Document Viewer → Saved Overrides → Complete Reset**.

---

## Technical Reference

* **Core Files:** `modules/mug_shot.py`, `web/js/ssg_mug_shot.js`.
* **Auto-Segmentation Weights & Fallback Order:**
  * BiRefNet ONNX (`birefnet-general.onnx`) scans `models/onnx/`, `models/background_removal/`, and `models/birefnet/`.
  * Interactive / hybrid segmentation scans `models/sam3/`, `models/sam2/`, and `models/sams/`, prioritizing `sam3.safetensors` first and falling back cleanly to `sam2.1_hiera_base_plus.pt` (or pure ATR) when SAM 3 weights or config are absent.
* **5D Video Latent Masks:** Unpacks `(B, F, H, W, C)` batches automatically, aligns 5D `noise_mask` shapes for video VAEs, and repacks outputs cleanly. Without a connected `vae`, Mugshot emits a shape-matched placeholder zero-latent.
* **Persistent Overrides:** Framing, masking, and VAE defaults persist to `ComfyUI/user/ssg_suite/telemetry/module_defaults.json`.
* **Relative API Routes:** `/ssg/mugshot/sam_diagnostics`, `/ssg/mugshot/auto_segment`, `/ssg/mugshot/sam2_point`, `/ssg/mugshot/download_sam2_weights`, `/ssg/telemetry/module_defaults`, `/ssg/telemetry/module_defaults/save`, `/ssg/telemetry/module_defaults/clear`.

---

<p align="center"><span style="color:#DC2626">▓▒^ ▒^g ^▓d ▓u^▓o^ ▒a▓ ^e▒^!</span></p>
