<p align="center"><img src="web/assets/module_images/ssg_mobile.png" alt="SSG Mobile Companion"></p>

# SSG Mobile Companion — User Manual


**SSG Mobile Companion** is a touch-friendly phone web app built right into your ComfyUI server. As long as your computer is running ComfyUI with remote listening turned on, you can pick models, stack LoRAs, write or auto-roll prompts, adjust detailer and finishing settings, queue batches, read documentation, and inspect finished images straight from your phone browser—no app store download or cramped node graph required.

---

## Opening on Your Phone

Start ComfyUI on your computer with remote listening enabled (for example, `--listen 0.0.0.0 --port 8188`), then connect over your private **Tailscale** network (no router port-forwarding needed) and open these relative routes from your phone browser:

* **`/ssg/mobile`** — Opens the **SSG Mobile Companion** (use **Add to Home Screen** for an app-like icon).
* **`/ssg/docs`** — Opens the mobile **Document Viewer** directly (also reachable anytime via the **`? Docs`** button in the top bar).
* **`/ssg/assistant/voice`** — Opens the hands-free **Push-to-Talk Voice Relay** for speaking commands to **SSG Smart Assistant** when your computer has no microphone.

---

## Tabs & Everyday Controls

All 8 module tabs sit in a compact **two-row, non-scrolling tab bar** at the top of the screen so every tab is visible at once without horizontal scrolling. The bottom sticky bar stays visible on every tab so you can queue a **`Batch` (`1`–`20`)**, watch live progress, or tap **`Cancel`** anytime. An optional **Phone Completion Chime** alerts you when renders finish.

> **Streamlined by Design:** To keep SSG Mobile slim, fast, and easy to use on a phone screen without getting convoluted, certain advanced desktop canvas-workflow options are intentionally streamlined or omitted. Load a saved desktop bank profile whenever you want to bring in deeper desktop tuning settings.

* **`Omnibus`:** Pick a saved read-only bank and browse the folder-tree **Model** picker. **Monolithic checkpoints** automatically hide the external **`CLIP 1`–`3`** and **`VAE`** pickers (since those components are built in); non-monolithic diffusion/UNet models auto-populate and display only the required **`CLIP`** slot(s) and **`VAE`**.
* **`LoRAs`:** Stack up to **`5` Global**, **`4` Regional** (filtered to `Subject/Character`), and **`3` Detailer** LoRAs with Model and CLIP weights. Incompatible LoRAs are separated into the **`Incompatible / Other Families`** folder inside the picker.
  * **Regional Character LoRA Auto-Lock:** Adding/enabling any Character LoRA in the **Regional** stack automatically sets the **Director Generator** to **ARMED** and **locks it ON** (so multi-character scenes always route cleanly). While locked, you cannot switch the Generator back to Idle; disable or remove all Regional Character LoRAs to unlock the toggle again.
* **`Director`:** The **Generator** selector (**Idle** / **Armed**, respecting the Regional lock) sits at the very top of the card directly below the save banks bar, and switches the tab layout cleanly between manual and procedural modes:
  * **When Generator = IDLE (default):** Shows the manual prompt box(es) (**Positive** only for single-conditioning models, or **Positive + Negative** for dual-conditioning models), directly followed by all **Lip Service node-face switch dropdowns** (**`Base Medium`**, **`Aspect Ratio`**, **`Shot Framing / Crop`**, **`Camera Angle`**, **`Lens & Aperture`**, and **`Auto Quality`** — automatically disabled on Natural Prose / DiT models), with **`Master Seed`** (randomize or lock) underneath. Generator settings are hidden in Idle mode.
  * **When Generator = ARMED (manual toggle or auto-locked by a Regional LoRA):** Hides the manual prompt boxes and manual node-face dropdowns to stay slim, and shows **Generator settings** in their place—starting with multi-select **`Base Medium`** toggle pills (choose which base mediums are allowed to be rolled), followed by **`Content Rating`** (`SFW Only` / `NSFW` / `Both`), **`Cast Pairing`**, and **`Harmony Mode`**.
* **`Sampler`:** Dial **`Steps`**, **`CFG`**, **`Sampler`**, **`Scheduler`**, and **`Denoise`** (uses automatic model resolution and `batch_size = 1`).
* **`Detailer`:** Pick the **`Face YOLO Model`**, adjust solver settings, and toggle the 6 extra passes (**`Eyes`** on by default, **`Hands`**, **`Feet`**, **`Hair & Head`**, **`Clothing`**, **`Anatomy`**).
* **`Finish`:** Choose **`Upscale Model`**, **`Target Scale`** (`OFF` / `2K` / `4K`), **`Blend`**, and any of the **20 Quick Chips** (full `FINISH` stage).
* **`Output`:** Choose **`PNG` / `WEBP` / `JPG`**, quality, **`Embed Metadata`**, **`Save Executive Report (.txt)`**, and the completion chime.
* **`Gallery`:** Filter by date folder, tap any render to open the pinch-zoom lightbox, and tap **`Read Report`** to inspect its matching `.txt` recipe report right on your phone.

---

## Read-Only Banks & Saved Overrides

* **Shared Vault (Read-Only):** Saved `A`–`E` desktop user save bank profiles, Build-a-Bae DNA characters, and learned model pairings are all available on mobile. Loading a bank profile on your phone is read-only—it carries every hidden desktop tuning setting into your render without ever modifying your saved desktop profiles.
* **Inspecting & Resetting Overrides:** Tap **`? Docs`** (or open `/ssg/docs`), choose **Saved Overrides** to review active saved defaults, and tap **Complete Reset** (with confirmation) to return to built-in Matrix defaults without touching files on disk.

---

## Technical Reference

* **Core Files:** `data/core/ssg_mobile_routes.py`, `data/web_apps/mobile/index.html`, `data/web_apps/mobile/mobile.js`, `data/web_apps/mobile/mobile.css`, `data/web_apps/mobile/docs.html`, `data/web_apps/mobile/docs_viewer.js`.
* **Isolated Headless Execution:** Runs queued graphs directly on isolated **Bus Lane `98`**, keeping phone jobs separated from desktop lanes (`B1`–`B5`).
* **Optional VRAM-Lock Guard:** Respects an external VRAM-lock guard if configured *(inactive by default; no external app required)*.
* **Output & Storage Paths:**
  * Mobile Companion renders and `.txt` sidecars: `ComfyUI/output/mobile/<YYYY-MM-DD>/` (Gallery strictly scoped to `output/mobile/`).
  * Read-only shared desktop save bank profiles: `ComfyUI/user/ssg_suite/stacks/<module>/`; saved defaults: `ComfyUI/user/ssg_suite/telemetry/model_pairings.json` and `module_defaults.json` (falling back to `data/core/ssg_model_matrix.py`).
* **Relative Routes:**
  * Pages & Docs: `/ssg/mobile`, `/ssg/docs`, `/ssg/docs/data`, `/ssg/assistant/voice`.
  * Mobile APIs: `/ssg/mobile/bootstrap`, `/ssg/mobile/model_defaults`, `/ssg/mobile/queue_status`, `/ssg/mobile/vram_lock`, `/ssg/mobile/gallery`, `/ssg/mobile/image`, `/ssg/mobile/report`, `/ssg/mobile/session`, `/ssg/mobile/session/new`, `/ssg/stacks/load`, `/ssg/lora/variant_map`.

---

<p align="center"><span style="color:#DC2626">█#¤ #¤█ ¤█# B#t█#n #¤█ h█re!</span></p>
