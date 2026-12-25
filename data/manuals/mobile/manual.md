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

The bottom sticky bar stays visible on every tab so you can queue a **`Batch` (`1`–`20`)**, watch live progress, or tap **`Cancel`** anytime. An optional **Phone Completion Chime** alerts you when renders finish.

* **`Omnibus`:** Pick a saved read-only bank, browse the folder-tree **Model** picker, and choose auto-matched **`CLIP 1`–`3`** and **`VAE`** files.
* **`LoRAs`:** Stack up to **`5` Global**, **`4` Regional** (filtered to `Subject/Character`), and **`3` Detailer** LoRAs with Model and CLIP weights.
* **`Director`:** Edit Positive and Negative prompts, pick **`Base Medium`**, **`Camera Framing`**, **`Camera Angle`**, **`Auto Quality`**, **`Master Seed`** (randomize or lock), or toggle the **Procedural Generator** (`SFW Only` / `NSFW` / `Both`, `Cast Pairing`, `Harmony Mode`).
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
