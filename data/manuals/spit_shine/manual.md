<p align="center"><img src="web/assets/module_images/ssg_spit_shine.png" alt="SSG Spit Shine"></p>

# SSG Spit Shine — User Manual


**SSG Spit Shine** is your darkroom and finishing desk. It enlarges finished images or videos cleanly to **2K**, **4K**, or **8K**, lets you drag a live before-and-after divider while tweaking color and contrast, applies film LUTs, soft glow (halation), film grain, and cinema letterbox bars, and locks in your original colors so upscaling never looks washed out. *(Video-Capable)*

---

## Node Face, HUD & User Save Banks

* **Node Face Controls:** Choose **`upscale_model_name`**, **`target_scale`** (`OFF`, `2K`, `4K`, `8K`), **`finishing_stage`** (`RAW` upscale only, `COLOR` upscale + tone/color/LUTs, `FINISH` full pipeline), and **`blend`** (`0.00–1.00`). A bottom status bar shows `● Profile`, `○ Baseline`, or `▲ Manual Override`.
* **Quick HUD Pills:** Toggle **`ACTIVE` / `BYPASS`**, cycle **`OFF` / `2K` / `4K` / `8K`**, and switch between your **`A`–`E` user save banks** (create as many `.json` save profiles as you want and load up to 5 at once top-center inside the DOM modal for instant hot-swapping; right-click to save or load `.json` profiles).

---

## Inside the Darkroom Studio (`⚙ Advanced Settings`)

### Left Column — 20 Quick Chips
Click any look for an instant starting grade:
`Normal / Neutral`, `True Color Clean`, `B&W Fine Art`, `Noir Low-Key`, `High Key Soft`, `Portra 400 Soft`, `Golden Hour Boho`, `Cool Editorial`, `Matte Faded Film`, `Bleach Bypass`, `Cinematic Teal/Orange`, `Moody Earth / Forest`, `Retro Kodachrome`, `Fuji Astia Pastel`, `Cross-Processed`, `Sun-Drenched Riviera`, `Cyber Neon Night`, `Archival Sepia`, `Vibrant Pop`, and `Anamorphic Scope`.

### Center Column — Tone, Color & Optics
Double-click any slider value to type an exact number:
* **Tone (`↺ Reset Tone`):** `Exposure Compensation (EV)`, `Brightness Offset`, `Midtone Contrast S-Curve`, `Highlights Recovery / Lift`, `Shadows Lift / Crush`, `Whites Clip Point`, `Blacks Pedestal`.
* **Color (`↺ Reset Color`):** `Color Temp (Amber/Blue)`, `Tint (Magenta/Green)`, `Hue Angle Rotation`, `Global Saturation`, `Adaptive Vibrance`, `Color Anchor Strength` (locks original color tone while keeping sharp upscaled detail), plus **`3D .cube LUT Profile`** and **`LUT Intensity`**.
* **Optics (`↺ Reset Optics`):** `High-Freq Sharpness`, `Micro-Clarity Bandpass`, `Peripheral Vignette`, `Optical Halation Bloom` + `Halation Cutoff Threshold`, `Film Grain Amount` (`35mm` / `16mm`), and **`Letterbox`** (`None`, `1.85:1`, `2.39:1`).

### Right Column — Live Split-Wipe & Engine Dock
Drag the **`GRADED` / `RAW`** divider across the preview image (click to toggle `2x` zoom), and tune **`Stage`**, **`Scale`**, **`Model`**, **`Blend`**, **`Tile Dim`** (`512px`/`768px`/`1024px`), and **`Overlap`** (`32px–128px`).

---

## Standalone Mode vs. SSG Workflow

### Standalone (Anywhere in ComfyUI)
Drop Spit Shine at the end of any still-image or video workflow before saving. For general socket setup and wiring concepts, see **`data/manuals/manual.md`**.
* **Inputs:** `image` (4D still or 5D video batch), `mask` (optional—limits color and film finishing to the masked area while keeping the upscaled base outside).
* **Outputs:** `image`.

### In an SSG Workflow
* **With SSG Model Omnibus:** Displays the active model family badge right in the Darkroom Studio header.
* **With Smart Assistant:** Runs an optional **Stage 3 Pre-Spit Shine** final QC check before heavy tiled upscaling.
* **With Catfishin':** Handles 5D video batches seamlessly downstream of video detailing.
* **With SSG Money Shot:** Sends finishing preset, stage, target scale, upscaler, `.cube` LUT/intensity, halation, and grain details into `.txt` sidecar reports.

---

## Saving & Resetting

* **Section & Title-Bar Resets:** Use **`↺ Reset Tone`**, **`↺ Reset Color`**, **`↺ Reset Optics`**, or title-bar **`↺ RESET`** to restore `Normal / Neutral` in the current bank.
* **Remembered Defaults:** Choosing a preferred upscaler or finishing default saves automatically across future nodes and mobile sessions.
* **Saved Overrides & Complete Reset:** Open **`?` Hub Document Viewer → Saved Overrides → Complete Reset** to clear saved default overrides without touching your `A`–`E` banks or LUT files.

---

## Technical Reference

* **Core Files:** `modules/spit_shine.py`, `web/js/ssg_spit_shine.js`.
* **Scale Caps & Tiling:** `OFF`, `2K` (`2560px`), `4K` (`3840px`), `8K` (`7680px`) long-edge caps; tiled processing (`512px` / `768px` / `1024px` tiles, `32px–128px` overlap) with automatic 5D `(B, F, H, W, C)` video frame unpacking.
* **Asset & Storage Paths:** Upscalers: `models/upscale_models/`; `.cube` LUTs: `models/luts/`; user save bank profiles: `ComfyUI/user/ssg_suite/stacks/spit_shine/`; optional custom wipe-preview image: `ComfyUI/user/ssg_suite/example/example.png` (see `example/instructions.txt`); default overrides: `ComfyUI/user/ssg_suite/telemetry/module_defaults.json`.
* **Relative API Routes:** `/ssg/example_image`, `/ssg/telemetry/module_defaults`, `/ssg/telemetry/module_defaults/save`, `/ssg/telemetry/module_defaults/clear`.

---

<p align="center"><span style="color:#DC2626">▓▒^ ▒^g ^▓d ▓u^▓o^ ▒a▓ ^e▒^!</span></p>
