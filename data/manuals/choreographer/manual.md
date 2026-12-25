<p align="center"><img src="web/assets/module_images/ssg_choreographer.png" alt="SSG Choreographer"></p>

# SSG Choreographer — User Manual


Preparing a real video clip for AI video generation in ComfyUI usually involves a tedious chain of manual steps: converting the footage to the video model's exact frame rate, guessing safe frame counts that fit inside your GPU's memory without crashing, trimming clips to match `4n + 1` or `8n + 1` latent rules, running slow pose and depth preprocessors over and over every time you tweak a prompt, and manually slicing the soundtrack so audio stays in sync.

**SSG Choreographer** automates reference-video preparation once and caches results permanently on disk *(Video-First)*. Drop in a clip and pick the tracks you need—Choreographer resamples to your video model's native FPS and splits long footage cleanly on scene cuts or calm pauses. It extracts source chunks, DWPose, Depth Anything V2, Canny, optional LineArt, optional Face Video (`512×512`), optional Face/Head Track Mask, and optional Person Mask videos alongside synced WAV audio slices. Cached chunks then play back instantly with zero detector VRAM overhead on every subsequent render.

**Unique Standalone + Smart Socket Design:** SSG Choreographer is unique in the pack: it is built to run **standalone** (`OUTPUT_NODE = True` — nothing needs to be hooked up to its outputs for it to execute), **but it still requires a paired Smart Socket** (unlike **Model Audition** and **LoRA Audition**, which are JS-only UI nodes).

---

## Everyday Controls on the Node Face & Preview Player (`270px`)

Choreographer uses the standard compact **`270px`** node width matching the other compact modules, keeping its face streamlined around daily clip playback and chunk stepping:

* **`⚙ Advanced Settings`:** Opens the full 2-tab Choreographer Studio modal (**Controls** and **Library**).
* **Live Status Banner:** Displays current readiness and extraction progress—`NOMINAL`, `CACHED PLAYBACK • C1/N`, live extraction progress (`EXTRACTING CHUNK 1/N`), `RE-EXTRACT ARMED ON NEXT RUN`, `NO SOURCE VIDEO SELECTED`, `UNPAIRED — ASSIGN SMART SOCKET`, or `BYPASSED`.
* **Clip Selector & Refresh (`↻`):** Switch immediately among any extracted clips in your cache library (showing resolution, native FPS, and chunk count) or your active source video, and click **`↻`** to rescan the cache directory from disk.
* **Chunk Stepper (`◀` / `▶`) & `AUTO-ADV`:** Step manually through **`Chunk 1 of N`** with **`◀`** and **`▶`**, or toggle **`AUTO-ADV: ON`** so Choreographer advances automatically to the next chunk after each completed render—making sequential multi-chunk batch queues effortless.
* **Security-Camera Preview Player:** One compact looping video preview on the node face with a **2-row (4 + 3) pill switcher bar** and top corner overlays (`AUTO • POSE`, `C1/N`):
  * **Row 1:** **`AUTO`**, **`SOURCE`**, **`POSE`**, **`DEPTH`**
  * **Row 2:** **`CANNY`**, **`LINEART`**, **`FACE`**
  * In **`AUTO`** mode, the preview rotates smoothly every **`2.5` seconds** across available video tracks (masks stay off the preview switcher), and shows live pass previews as chunks finish extracting.
  * Click **`SOURCE`**, **`POSE`**, **`DEPTH`**, **`CANNY`**, **`LINEART`**, or **`FACE`** to lock the preview onto that track; click the same pill again (or click **`AUTO`**) to resume rotating. Available tracks highlight brightly while unextracted tracks dim cleanly.
* **Quick HUD Pills:** Toggle **`ACTIVE` / `BYPASS`**, step chunks via **`C1/N`**, and toggle **`ADV:ON` / `ADV:OFF`** directly from the SSG Smart HUD.

---

## Inside the 2-Tab Studio (`⚙ Advanced Settings`)

### Title Bar & 3-State Sync Badge
The Studio title bar includes **`↺ RESET`**, **`ACTIVE / BYPASS`**, and a **3-state Sync Badge** positioned directly to the left of `ACTIVE / BYPASS`:
* **`AUTO: BUS`** *(Cyan)* — SSG Bus active & synced with **SSG Model Omnibus**.
* **`STANDALONE`** *(Green)* — No SSG Bus workflow present.
* **`MANUAL`** *(Orange)* — SSG Bus active, user manually overrode **`Target Architecture`**.

### Tab 1 — `Controls`
* **Model Grid Telemetry & Standalone Selector:** Shows five even telemetry boxes (`Active Model`, `Native FPS`, `Frame Modulo`, `Spatial Grid`, and `Audio Path`) above a widened **`Target Architecture`** dropdown and helper note. Set it to **`AUTO`** to follow **SSG Model Omnibus** across the Bus Lane, or pick any video model manually for standalone ComfyUI graphs (`Wan 2.1 / 2.2`, `LTX-Video 0.9.x / 2.0 / 2.3 / 2.5`, `HunyuanVideo 1.0 / 1.5`, `CogVideoX`, `Mochi`, `MiniMax H3`, `Kandinsky 5 / 6`, `Cosmos 7B / 14B`, and `AnimateDiff SD1.5 / SDXL`).
* **Reference Video Source Viewer:** Clean looping, default-muted `<video>` player displaying the actual source video (via `/ssg/choreographer/source_preview`) with a corner **`Click / Drop to Replace`** badge, Play/Pause, Restart, scrub bar, Mute/Unmute, and no filename overlay. Drag and drop or click to replace `.mp4`, `.mov`, `.mkv`, `.webm`, `.avi`, `.m4v`, or `.gif` files straight into your input folder.
* **`↻ Force Re-Extract`:** Arms a clean re-extraction on the next queue run whenever you want to regenerate passes or change thresholds on an already cached clip.
* **Control Video Passes & Detector Readiness:** Toggle any combination of extraction tracks—detectors flush VRAM cleanly between every pass:
  * **`Source Video (Silent Chunk)`** *(Always `ON`)*: Clean aligned RGB chunk (`source_video`, silent).
  * **`DWPose`** *(Default `ON`)*: 133-keypoint whole-body skeleton on pure `#000000` black (`pose_video`).
  * **`Depth Anything V2`** *(Default `ON`)*: Metric-normalized depth map preserving scene volume and camera motion (`depth_video`).
  * **`Canny`** *(Default `ON`)*: Crisp structural edge map (`canny_video`), with tunable **`Canny Low / High`** hysteresis thresholds (`10`–`250` / `20`–`300`, defaults `80` / `180`).
  * **`LineArt`** *(Default `OFF`)*: Stylized ink/contour extraction (`lineart_video`).
  * **`Face Video (512×512)`** *(Default `OFF`)*: Centered cropped RGB face pass (`face_video`, silent, holds last valid box across spins/occlusions).
  * **`Face / Head Track Mask`** *(Default `OFF`)*: Feathered per-frame face/head track matte (`face_mask`) ready for downstream video face detailing.
  * **`Person Mask (Silhouette)`** *(Default `OFF`)*: Optional clean body silhouette matte (`person_mask`) for character replacement.
  * Each detector displays a live readiness badge and a one-click **`⬇ Fetch`** button whenever ONNX or YOLO weights are missing, plus an optional **`Auto-Fetch Missing Detector Weights`** toggle (default **`OFF`**).
    * Once weights are downloaded locally, they never need to be re-fetched.
    * If weights are missing while **Auto-Fetch** is **`OFF`**, Choreographer logs a warning, shows an amber banner on the node face, and falls back to lightweight built-in extraction (e.g., OpenCV relative depth) instead of aborting.
* **Live Hardware VRAM Chunk Meter:** Reads your CUDA GPU capacity and classifies your card into VRAM tiers (`8GB`, `12GB`, `16GB`, `24GB+`) with a live **Green / Yellow / Red** safety bar calibrated to leave `~20%–25%` headroom below the hard GPU ceiling. Click **`🛡 Auto-Safe Default`** at any time to snap chunk length straight back to the Green safe limit.
* **`Max Chunk Frames` & `Chunk Split Mode`:** Adjust maximum frames per chunk with live duration readout in seconds—values snap automatically to your active video architecture's temporal modulo (`4n + 1`, `8n + 1`, `6n + 1`, or `1n`). Choose between:
  * **`Scene Cut + Low-Motion Pause (Recommended)`:** Runs a lightweight zero-VRAM first pass to split on hard scene transitions—or picks the calmest, lowest-motion frame inside the trailing `~20%` window so every chunk ends on a crisp, blur-free anchor frame.
  * **`Fixed Modulo Intervals`:** Splits strictly at uniform modulo-aligned frame intervals.

* **Synced Audio Slicing (Always On):** Sample-accurate `chunk_XX_audio.wav` slicing runs automatically for every video chunk and outputs a native ComfyUI `AUDIO` object ready for joint Audio-Visual VAEs (such as `LTX-2.3` / `LTX-2.5`) or external video muxing. If the source video has no audio track, slicing is gracefully skipped.
* **`Stitch Full-Length Reference Video`:** Leaves all `chunk_XX_<pass>.mp4` and `chunk_XX_audio.wav` files untouched and writes **only** the single aligned **`full_source.mp4`** (matched to the exact target FPS, frame count, spatial grid, and crop/letterbox mode, with audio muxed if present). All other passes stay **chunks-only**.

### Tab 2 — `Library`
* **Single-Line `CACHE DIR:` Bar:** Horizontal directory override bar with **`Apply`** and **`Default`** buttons. Leave blank to store cached clips in the default git-safe user folder, or point it at a custom path (such as a fast secondary SSD or shared drive).
* **5-Across Clip Card Grid:** Vertically scrollable **5-across** grid of cached clips featuring first-frame preview thumbnails, truncated filenames, pass badges, **`Load` / `✓ Loaded`** status buttons, and confirmed **`Delete`** actions to reclaim storage safely.

---

## Standalone Mode vs. SSG Workflow Mode

Pair Choreographer with an **SSG Smart Socket** inside any standard ComfyUI video graph (such as **Wan 2.1/2.2** or **LTX-2.3/2.5**) or run it inside a full SSG workflow. See `data/manuals/manual.md` for Smart Socket setup and bus lane basics.

* **Socket Inputs:** None.
* **9-Output Smart Socket Schema (Exact Order):**
  1. `source_video` (`IMAGE` — clean aligned RGB chunk, silent)
  2. `pose_video` (`IMAGE`)
  3. `canny_video` (`IMAGE`)
  4. `lineart_video` (`IMAGE`)
  5. `depth_video` (`IMAGE`)
  6. `face_video` (`IMAGE` — optional `512×512` centered cropped RGB face pass, silent, holds last valid box across spins/occlusions)
  7. `face_mask` (`MASK` — feathered face/head track matte)
  8. `person_mask` (`MASK` — optional clean body silhouette matte for character replacement)
  9. `audio` (`AUDIO` — chunked `chunk_XX_audio.wav` synced to each chunk)
* **Unwired Output Support:** `SSGChoreographer` is marked `OUTPUT_NODE = True` so it executes even when nothing is wired to its outputs, and `allow_unwired_outputs: True` lets the output-only Smart Socket stay completely unwired without triggering an orange warning (it stays neutral default/gray).
* **Standalone vs. Bus Difference:** The only real difference between running standalone and running inside an SSG workflow is that on the bus Choreographer **sniffs the active bus network** (syncing model specs from **SSG Model Omnibus** automatically) and its **`face_mask`** can feed directly into **Catfishin'**.

---

## Resetting
* Click **`↺ RESET`** in the Studio title bar to restore factory extraction controls, reset `chunk_index` to `1`, disable `AUTO-ADV`, and recalculate safe VRAM chunk length without deleting your cached clip library.
* To inspect or wipe saved Model Matrix overrides across SSG globally without touching cached clips, open **`?` Hub Document Viewer → Saved Overrides → Complete Reset**.

---

## Technical Reference

* **Storage Paths:**
  * Uploaded Reference Videos: `ComfyUI/input/ssg_choreographer/`
  * Default Extracted Clip Cache: `ComfyUI/user/ssg_suite/choreographer_cache/` (stores `chunk_XX_<pass>.mp4`, `chunk_XX_audio.wav`, optional `full_source.mp4`, and `metadata.json` per settings-hashed clip folder)
  * Detector Weights (auto-discovered or fetched via `⬇ Fetch`): `ComfyUI/models/onnx/dwpose/` (DWPose YOLOX-L + WholeBody 133-pt ONNX), `ComfyUI/models/onnx/depth-anything/` (Depth Anything V2 Small ONNX), and `ComfyUI/models/ultralytics/bbox/` (`face_yolov8m.pt`)
* **Relative API Routes:** `/ssg/choreographer/status`, `/ssg/choreographer/library`, `/ssg/choreographer/input_videos`, `/ssg/choreographer/upload_video`, `/ssg/choreographer/delete_clip`, `/ssg/choreographer/preview`, `/ssg/choreographer/source_preview`, `/ssg/choreographer/detectors`, `/ssg/choreographer/download_detector`, `/ssg/choreographer/vram_budget`.
* **Key Limits & Defaults:**
  * Supported Video Formats: `.mp4`, `.mov`, `.mkv`, `.webm`, `.avi`, `.m4v`, `.gif`; `chunk_index` `1`–`9999`.
  * Default Passes: `Source Video (Silent Chunk)` (always on), `DWPose`, `Depth Anything V2`, and `Canny` default `ON`; `LineArt`, `Face Video (512×512)`, `Face / Head Track Mask`, and `Person Mask (Silhouette)` default `OFF`.
  * Synced Audio Slicing: `chunk_XX_audio.wav` slicing is always on and skips gracefully when the source has no audio.
  * Auto-Fetch Weights: `Auto-Fetch Missing Detector Weights` defaults `OFF`.
  * Canny Thresholds: Low `10`–`250` (default `80`), High `20`–`300` (default `180`).
  * Pixel Budget Tiers: `480p` (`399,360 px` cap, default), `720p` (`921,600 px` cap; scales recommended frame count by `0.68×`), and `1080p` (`2,073,600 px` cap; scales recommended frame count by `0.42×`); `AUTO` Security-Camera preview cycles every `2.5s`.
  * Full-Length Stitching: `Stitch Full-Length Reference Video` writes only the single aligned `full_source.mp4` (with muxed audio if present). All other passes remain chunks-only.
  * Video Grid Examples: `Wan 2.1/2.2` (`16 fps`, `4n + 1`, `mod 16`), `LTX-2.3/2.5` (`25 fps`, `8n + 1`, `mod 32`, native Audio VAE), `HunyuanVideo 1.0/1.5` (`24 fps`, `4n + 1`, `mod 16`), `CogVideoX` (`8 fps`, `4n + 1`, `mod 16`), `Mochi` (`24 fps`, `6n + 1`, `mod 16`), `AnimateDiff` (`8`–`12 fps`, `1n`, `mod 8`).
