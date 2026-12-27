<p align="center"><img src="web/assets/module_images/ssg_puppeteer.png" alt="SSG Puppeteer"></p>

# SSG Puppeteer — User Manual


If you are brand new to ControlNet, this guide explains everything in plain English—what Puppeteer does, how to get clean poses and hands on the first try, how to use the built-in **`user/ssg_suite/staging/`** converter, and how Puppeteer stays synced with **Lip Service**, **Mugshot**, and **Hold My Beer**.

---

## What Is ControlNet (in Plain English)?

When you type a prompt, the image model guesses *where* to put every person, arm, hand, and prop. Sometimes it nails it; other times it gives you extra limbs, melted fingers, or two people standing in the wrong spots.

**ControlNet** is like placing a **tracing paper blueprint** under the canvas before the AI paints:
* **DWPose / Pose:** Stick-figure skeletons that lock body posture, head direction, and finger placement.
* **Canny:** Crisp white outline tracings of edges and contours.
* **LineArt:** Clean ink-style drawings (Puppeteer automatically flips black-on-white sketches to white-on-black).
* **Depth:** Soft grayscale silhouettes showing what is close to the camera (bright) versus far away (dark).

**SSG Puppeteer** lets you combine those blueprints inside one clean **3-column Studio**—arranging up to **6 regional characters (`A`–`F`)** plus a **Global (`G`)** layer on a pure black (`#000000`) stage that mirrors **Lip Service** live.

---

## Everyday Controls on the Node Face

Puppeteer keeps its node face compact and visual so you can check active ControlNet layers, assigned poses, and quick overrides at a glance:

* **`⚙ Advanced Settings`:** Opens the 3-column Puppeteer Studio modal.
* **Live Status Banner (Slot 0):** Displays active ControlNet dispatch state and layer count with a matching glow:
  * **`STAGE READY · 0 LAYERS`** *(cyan)* — Stage armed with no active layers yet.
  * **`UNION · N LAYER(S)`** / **`DISCRETE · N LAYER(S)`** *(emerald)* — Active layers running (includes modality count when stacking multiple modalities).
  * **`BYPASSED`** *(amber)* — ControlNet dispatch bypassed.
  * **`IMG` / `MSK` tags** — Appended automatically when an enabled, unmuted layer pulls from `image_ref` / `mask_ref`.
* **7-Tile Stage Pose Grid (`G` + `1`–`6`):** A full-width top tile for **Slot `0` (`G` — Global)** above two rows of square tiles for regional boxes **`1`–`6`**. Click any tile to open the Studio directly on that layer. Armed tiles outline cyan (Global) or emerald (Regional) with a checkerboard transparency preview and shortened pose label.
* **Core Controls:** **`master_strength`** (`0.00`–`2.00`, default `1.00`) multiplies every active layer's strength together, and **`ending_step`** (`0.00`–`1.00`, default `0.60`) acts as the global ceiling when **`Cap Slots at Global End`** is checked in the Studio (otherwise it dims and disables automatically).
* **Quick HUD Pills:** Toggle **`ACTIVE` / `BYPASS`** and cycle your **`A`–`E` User Save Banks** right from the SSG Smart HUD.

---

## Inside the Studio (Unified 60 / 40 Layout)

Both **Puppeteer** and **Lip Service** share the exact same **60% top / 40% bottom** center-column layout so your stage canvas lines up pixel-for-pixel when jumping between modules.

### Top Bar Controls
* **`Global` / `A`–`F`:** Click **`G` (`Global`)** for full-frame background poses, or click **`A`–`F`** to spawn and select regional boxes.
* **`Guides: ON / OFF`:** Toggles subtle dashed **EYE / CHEST / HIP / FLOOR** reference lines on the black canvas (off by default).
* **`🔒 Lock Boxes` / `🔓 Lock Boxes`:** Locks regional box frames so dragging pans the **pose inside the box** instead of moving the box border. (Hold **`Shift`** while dragging to pan a pose even when boxes are unlocked.)
* **`Clear Poses`:** Removes assigned poses while keeping your boxes intact.
* **`Clear Boxes`:** Deletes all spawned regional boxes (`A`–`F`) and immediately syncs the clean stage to **Lip Service**.
* **Per-Box `×` Delete Button:** Every regional box (`A`–`F`) has a red **`×`** button in the bottom-right corner to remove just that box.

### Interactive Zoom, Pan & Reset (`Global` + `A`–`F`)
Every box—including **`Global (G)`**—is fully interactive:
* **Left-click:** Select `Global` or any regional box (`A`–`F`).
* **Scroll wheel:** Zoom the pose from **`0.25×` to `3.0×`**.
  * **Zoom out (`< 1.0×`):** Shrinks the figure inside the box, leaving pure black padding around the edges so the AI has room to draw extensions like **wings, capes, or weapons**.
  * **Zoom in (`> 1.0×`):** Lets you reframe tightly for waist-up shots or close-ups.
* **Click-and-drag:** Repositions the pose freely inside its box (normalized X/Y offset). On regional boxes, hold `Shift` or turn on `Lock Boxes` to pan the pose instead of moving the box.
* **Double-click (or click the small `1.25× ↺` badge):** Snaps zoom and offset right back to **`1.0×` centered**.
* Your Python generation canvas clips zoomed poses sharply at each box edge, matching the studio preview pixel-for-pixel.

---

## How to Dial Results In (Settings Explained)

### Right Rail — Target Architecture & Master Controls
* **Target Architecture:** Leave on **`AUTO`** so Puppeteer detects your loaded model family automatically and pins compatible **`[UNION]`** checkpoints to the top of every layer dropdown.
  * **ControlNet-Union vs. Discrete:** If your model family supports a **`[UNION]`** checkpoint, one model handles Pose, Depth, Canny, LineArt, and Tile together. Otherwise pick task-specific discrete checkpoints for each layer.
  * **ControlNet Auto-Download Buttons:** Inside the **Target Architecture** card, Puppeteer shows one-click download buttons for recommended ControlNet models matching your active model family. Hover any button for a tooltip listing the filename, **file size**, model type, and destination path. Downloads write atomically (via a temporary `.part` file swapped cleanly when complete) into **`models/controlnet/`**, and completed items switch to a **`✓`** installed badge.
  * **Per-Model ControlNet Memory:** Puppeteer automatically loads your last ControlNet checkpoint pairing per model/family (`model_pairings.json` and `module_defaults.json`), while per-shot values like strength, end-step, and per-slot curves stay inside the workflow JSON only.
* **`Master Strength` (`0.00`–`2.00`, default `1.00`):** Multiplies every active ControlNet layer's strength together. Start at `1.00` for poses and adjust down (`0.65`–`0.85`) if the result looks stiff or overly traced.
* **`Start Step` / `End Step` (`0.00`–`1.00`):** Controls *when* the AI listens to the blueprint during generation.
  * Ending Pose/Canny around **`0.55`–`0.65`** locks anatomy and composition early, then lets go so the model renders natural skin, hair, lighting, and clothing folds during the final steps.
  * **`Cap Slots at Global End`:** Check this box to enable the **`Global End Step`** ceiling slider (both in the Studio and on the node face). When unchecked, both controls dim and disable automatically so each layer uses its own individual `End Step`.
* **Depth Planes (`FG` / `MG` / `BG`):** Puppeteer paints layers onto pure black back-to-front: **`Global` → `BG` → `MG` → `FG`**. Foreground characters naturally cover characters behind them.
* **`Stage Aspect` & `Ref Mode` (`image_ref` + `mask_ref`):**
  Puppeteer keeps **`Mugshot.mask`** permanently wired to **`Puppeteer.mask_ref`** so you never have to rewire anything. Whenever an **`image_ref`** is plugged in, choose one of two automatic modes:
  1. **`Ratio-Lock` (Full Frame):** Locks and disables aspect ratio controls on both Puppeteer and Lip Service, picks the closest native **Model Matrix** resolution bucket for your reference image, and center-crops to fill the frame with zero black borders.
  2. **`Char Mask` (Character Mask / Cutout):** Puppeteer asks **Mugshot** to automatically segment the person and send the cutout mask over `mask_ref`. Puppeteer isolates the character onto pure `#000000` black so you can use **any** aspect ratio plus free zoom/pan without borders or background bleed.
  * **Hold My Beer Conflict Guard:** If **Hold My Beer** is currently set to **`INGEST`** mode on the same bus lane, Hold My Beer keeps priority over Mugshot's mask and VAE/latent inpaint pipeline so the two nodes never fight. You will see a subtle amber note under `Ref Mode` whenever this guard is active.
  * **Lazy Eval / Active-Slot Gating:** Both **`image_ref`** and **`mask_ref`** use lazy evaluation — Puppeteer only pulls **Mugshot** upstream when at least one **enabled, unmuted** layer slot is actually set to **`image_ref`**. Switching your active slots to **Stage Canvas** or **Pose Library** skips Mugshot completely and uses zero extra VRAM or compute.

---

## Pose & Hand Troubleshooting

If a generated pose looks wrong or fingers drift:
1. **Raise `Master Strength` to `1.00`** (or slightly higher, up to `1.15`, for stubborn poses).
2. **Lower LoRA strength slightly** if a style or character LoRA is fighting the skeleton pose.
3. **Bump `End Step` up** to **`0.65`–`0.75`** (or higher if needed) when hands or limbs drift during the final steps.
4. **Watch for tight hand gestures:** Fine gestures like an **“OK” sign** or intertwined fingers are easy for DWPose alone to lose to prompt bias. Always add a short description of the gesture in your prompt if the skeleton alone isn't enough.
5. **Solid-background Depth warning (`SOLID` badge):** Depth maps without transparent borders can cover characters placed behind them. Use **`FG` / `MG` / `BG`** carefully or switch to a flood-filled map.

---

## Converting Your Own Maps (`ComfyUI/user/ssg_suite/staging/`)

> **Pose Packs Coming Soon:** Downloadable, pre-converted **pose packs** (created by **SgtSauv**) will be available for download as they are released—ready to drop straight into your Puppeteer pose library without manual staging or conversion.

Standard pose, edge, lineart, and depth images downloaded from the web usually have **solid black or solid white backgrounds**. If you drop two solid-background images onto the same canvas, the top image covers the bottom character like a cardboard box. That breaks Puppeteer's regional canvas setup and prevents you from layering separate poses for multiple regional characters on the same stage.

Puppeteer automatically creates a **permanent staging folder** inside **`ComfyUI/user/ssg_suite/staging/`** on install/init (containing 8 simple subfolders plus a **`README_STAGING.txt`** guide right next to `SFW/` and `NSFW/`):
* `SFW/dwpose/`, `SFW/canny/`, `SFW/lineart/`, `SFW/depth/`
* `NSFW/dwpose/`, `NSFW/canny/`, `NSFW/lineart/`, `NSFW/depth/`

1. Copy the staging path shown in the right-rail **Conversion** card (directly under Master Controls) and open **`ComfyUI/user/ssg_suite/staging/`**.
   * External staging folders outside ComfyUI are no longer supported—all staging stays permanently inside `ComfyUI/user/ssg_suite/staging/`.
2. Drop your raw `.png` / `.jpg` / `.webp` maps into the matching subfolder (you don't need to create category subfolders).
3. *(Optional)* Check **`Delete after conversion finishes`** if you want Puppeteer to clean up processed raw files from **`user/ssg_suite/staging/`** once everything succeeds.
   * **Safety Guarantee:** This option only ever deletes processed image files inside `user/ssg_suite/staging/`, leaves the folder tree and `README_STAGING.txt` intact, and skips deletion automatically if any conversion error occurs.
4. Click **`⚡ Convert`**:
   * Puppeteer automatically knows each file's rating (`SFW`/`NSFW`) and type (`dwpose`/`canny`/`lineart`/`depth`) from its folder:
     * **DWPose / Canny:** Keys near-black backgrounds cleanly to transparent alpha with soft edge feathering.
     * **LineArt:** Automatically detects black-on-white sketches, inverts lines to white, and strips the background cleanly.
     * **Depth:** Runs border-connected flood fill so dark shadows *inside* a character never get punched with holes.
   * All finished RGBA PNGs (capped safely at `1024px` max dimension) are written directly into **`ComfyUI/user/ssg_suite/poses/<SFW|NSFW>/<type>/`** and appear immediately in the Pose Library below the stage.

> **Honest Expectations & Manual Fallback:** Automatic conversion works best on clean, high-contrast maps with solid black/white backgrounds in the **768px–1536px** range (avoid maps under **512px**; Puppeteer does **not** include a built-in upscaler). Some source images will not convert cleanly with automatic processing at all. If a map fails, open it in an image editor (Photoshop, GIMP, Krita, Photopea, etc.) to mask, clean up, or trace it with a pure black/transparent background, then drop the PNG back into the matching staging folder (or directly into `ComfyUI/user/ssg_suite/poses/<SFW|NSFW>/<type>/` if already formatted as clean RGBA). See **`README_STAGING.txt`** inside the staging folder for a quick reference.

---

## Operational Modes: Standalone vs. Full SSG Workflow

> **Warning — Severely Hindered Outside an SSG Workflow:** Puppeteer's abilities are **severely hindered when not running in an SSG workflow** — do not expect good results. For full multi-character staging, automatic model/aspect syncing, and reliable pose alignment, run Puppeteer on an active SSG bus lane alongside **Model Omnibus**, **Lip Service**, and **Hold My Beer**.

### Standalone Mode (Always Requires an `SSGSmartSocket`)
Puppeteer **always requires an SSG Smart Socket** (`target_socket`) — it does not wire directly into stock ComfyUI nodes with `target_socket` set to `None`. Pair Puppeteer with a Smart Socket when dropping it into a non-SSG graph:
* **Socket Inputs:** `model` *(fallback only — lets a Puppeteer + socket pair sniff the model family in non-SSG workflows)*, `positive` *(optional)*, `negative` *(optional)*, `image_ref` *(optional, lazy)*, `mask_ref` *(optional, lazy)*, `vae` *(optional)*.
* **Socket Outputs:** `model`, `positive`, `negative`.
* Even standalone, the socket exposes the 3-column Studio, automatic **`[UNION]`** prioritization, ControlNet auto-download buttons, per-model ControlNet memory, the permanent **`user/ssg_suite/staging/`** converter, lazy `image_ref` / `mask_ref` gating, manual family override (or **`Unfiltered`**), and **`A`–`E` user save banks** (up to 5 hot-swappable `.json` profiles loaded at once from unlimited saved profiles).

### Full SSG Workflow (Bound to `SSGSmartSocket`)
Select your **`SSGSmartSocket`** in **`target_socket`** to sync Puppeteer across the SSG bus lane:
* **Automatic Model & Aspect Sync:** Reads your active model family, checkpoint name, and stage aspect ratio directly from the bus lane whenever you swap checkpoints or banks.
* **Two-Way Sync with Lip Service:** Spawning, moving, resizing, changing depth planes (`FG` / `MG` / `BG`), deleting, or clearing regional boxes **`A`–`F`** in Puppeteer immediately creates, updates, and deletes the matching boxes in **Lip Service** on the same lane. When **`Ratio-Lock`** is active with a linked `image_ref`, aspect ratio controls lock together across both nodes.
* **Conflict Guard with Hold My Beer:** Whenever **Hold My Beer** is set to **`INGEST`** mode on the same bus lane, Hold My Beer keeps priority over Mugshot's mask and VAE/latent inpaint pipeline so the two nodes never fight (an amber notice appears under `Ref Mode`).
* **Lazy Wiring with Mugshot:** Keep **`Mugshot.mask`** connected to **`Puppeteer.mask_ref`** permanently; Puppeteer only pulls Mugshot upstream when an enabled, unmuted layer slot uses `image_ref`.

---

## Workflow Notes & Tips for First-Time Users

> **Ask SSG Smart Assistant for Deeper Help:** Want tailored advice on ControlNet drift, `master_strength` / `ending_step` tuning, `[UNION]` vs. discrete checkpoints, or pose map preparation? **SSG Smart Assistant** *(recommended with an **8B–9B class local model**)* can search the expanded troubleshooting library (`data/assistant_kb/`), all SSG manuals, and live **Model Matrix** specs right alongside your active workflow.

* **Prompting + ControlNet work best together:** You can try generating using only LoRA triggers and ControlNet, but if specific fine details (like exact hand gestures or camera angles) refuse to stick, explicitly prompting them remains the most reliable fix.
* **Start simple:** Test with **one Global pose** and one **`[UNION]`** ControlNet layer at `Strength 1.00` and `End Step 0.60` before layering multiple characters and Canny/Depth maps.
* **Experiment in small steps:** Once a single pose tracks cleanly, try these adjustments one at a time:
  * Nudge **`Master Strength`** down (`0.70`–`0.85`) for looser, more natural shading.
  * Push **`End Step`** up (`0.65`–`0.75`) when limbs drift during final steps.
  * Mix complementary layers (like Pose + Depth or soft Canny) and test **`FG` / `MG` / `BG`** plane ordering for multi-character overlap.
  * Save working variations across **`A`–`E`** banks to compare results side-by-side without losing a good baseline.
* **Two-way sync with Lip Service:** Spawning, moving, deleting, or clearing boxes in Puppeteer automatically creates, updates, and deletes the matching boxes in **Lip Service** on the same bus lane.
* **Resetting:** Click **`↺ RESET`** in the Studio title bar to reset the active bank back to a clean Global stage and remove all spawned regional boxes across both Puppeteer and Lip Service.
* **Saved locations & APIs:**
  * User pose library: `ComfyUI/user/ssg_suite/poses/`
  * Permanent staging folder: `ComfyUI/user/ssg_suite/staging/` (includes `README_STAGING.txt`)
  * Saved `A`–`E` banks: `ComfyUI/user/ssg_suite/stacks/puppeteer/`
  * Staging conversion route: `/ssg/puppeteer/convert_staging_folder`

---

<p align="center"><span style="color:#DC2626">░h▒ B▒░ ▒░= ░u▒░=n =a░ ▒e=▒!</span></p>
