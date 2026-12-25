# SSG Casting Couch (`/ssg/casting_couch`) — User Manual

Exploring combinations of checkpoints, Character LoRAs, cast sizes, and themes from the couch usually means sitting at a desktop, swapping files by hand between renders, double-checking which LoRA belongs to which model family, and sorting outputs out of one crowded folder afterward.

**SSG Casting Couch (`/ssg/casting_couch`)** is a **strictly mobile web app** served directly from ComfyUI for rolling curated, multi-character surprise galleries straight from your phone. It is never placed on a ComfyUI canvas and never wired into a desktop `B1`–`B5` workflow. Instead, it puts you in the director's chair on top of **The Big Red Button's** full 7-module headless pipeline: pick exact pools of checkpoints, compatible Character LoRAs, cast counts (`1`–`4`), content ratings, cast pairings, base mediums, and themes—then tap **`ROLL CASTING`** and watch finished, detailed, upscaled renders land in clean dated session folders.

---

## Strictly Mobile Execution Model

Casting Couch is purpose-built for phone browsers (including Add-to-Home-Screen standalone web app support) and operates completely independently from your desktop ComfyUI workspace:

* **Zero Canvas Nodes, Zero Desktop Tab Required:** Start ComfyUI with network listening enabled (for example with `--listen` over your LAN or Tailscale) and open `/ssg/casting_couch` on your phone browser.
* **Isolated Bus Lane 99 Queue & Session Galleries:** Every batch executes headlessly on isolated **Bus Lane 99** with dedicated Casting Couch queue scoping—keeping job tracking, WebSocket progress, and output galleries strictly separate from desktop lanes (`B1`–`B5`), Mobile Companion (`Lane 98`), `/ssg/brb`, and Matrix Sweep.
* **Optional VRAM Lockout Guard:** If an optional external VRAM-lock guard is configured and reports an LLM holding GPU memory, Casting Couch displays a red top banner and disables **`ROLL CASTING`** so you never accidentally trigger an out-of-memory collision from your phone *(no external app required)*.
* **Fast Incremental Library Caching:** Maintains a local catalog cache that refreshes only when LoRA files or sidecars change on disk, keeping mobile catalog loads snappy even with large libraries.

---

## Top Bar, Latest Preview & Multi-Select Pools

### Top Bar & Session Controls
* **Live Connection & Filter Readout:** A live WebSocket status dot beside the **`CASTING COUCH`** header confirms connection to ComfyUI, while the subtitle summarizes your active session and active filters at a glance (for example, `Session 2026-12-20 / #1 · SFW · 2M · 4L · Cast 1/2`).
* **`New Session`:** Spins up the next sequential session folder for today (`<YYYY-MM-DD>/<session>`) and clears the active gallery view so each casting run stays neatly grouped.
* **`Gallery` Toggle:** Switches cleanly between the **Setup** controls and your active session's **Gallery**.
* **Latest Render Preview Card:** Appears automatically at the top of Setup as soon as your first render finishes, flashing a **`New render ready!`** banner and opening the full-screen lightbox when tapped.

### Model Pool (Multi-Select Folder Tree)
* Defaults to **`All Compatible Models (Random)`**. Tap the card to open the searchable multi-select folder picker.
* Toggle entire directories in one tap (**`Select Folder`**, partial **`◐ X/Y`**, or **`✓ All`**) or pick individual checkpoints. Every model displays its architecture badge alongside any **`⚠`** compatibility warning notices.
* Tap **`Clear`** (or **`All Random`** inside the picker) at any time to release your filter back to all compatible image models.

### Character LoRA Pool (Auto-Synced Folder Tree)
* Defaults to **`All Compatible Character LoRAs (Random)`** and syncs live to whichever architectures exist in your active **Model Pool**.
* **Automatic Incompatible Pruning:** Narrowing your Model Pool immediately prunes any selected Character LoRAs that belong to another architecture (with a toast confirmation so you always know right away when a selection is trimmed).
* **Collapsed `Incompatible / Non-Character` Drawer:** Non-character LoRAs (styles, clothing, concepts) and mismatched architectures stay cleanly out of the selectable tree inside a collapsed, read-only inspection drawer at the bottom of the picker—showing why each file was filtered without cluttering your cast choices.
* **Rich Search:** Search matches folder paths, filenames, primary anchor triggers, architecture names, and trigger words.

---

## Scene & Cast Rules, Action Bar & Gallery

### Scene & Cast Rules
* **Rating Cycler (`SFW Only` → `Both` → `NSFW`):** Tap to cycle content ratings. Switching rating automatically filters and prunes the **Themes** picker so hidden themes never stay selected accidentally.
* **Cast Pairing Cycler (`Auto/Any` → `Hetero` → `Yuri` → `BL` → `Futa`):** Guides gender pairing across solo and multi-character casts.
* **Cast Count Chips (`1 · Solo`, `2 · Duo`, `3 · Trio`, `4 · Quad`):** Toggle any subset of headcounts to roll from, or leave none (or all four) active for **`Random 1–4`**. If your active Model Pool contains only step-distilled or Turbo models, 3+ cast requests safely cap down to `2` subjects so renders stay coherent.
* **Base Medium Chips:** Toggle any combination of visual mediums (`Photorealistic`, `Semi-Realistic / 3D`, `Anime / Illustrated`, `Painterly / Graphic`) or leave clear for **`All Random`**.
* **Themes Tree (Multi-Select Folder Picker):** Browse grouped theme categories and individual theme packs (filtered by your active Rating; internal `Keepers` lists stay hidden). Selecting a single **sequential-walk** theme automatically sets your **`BATCH`** count to match that theme's scenario count (up to `20`) so one tap walks straight through the entire sequence.

### Bottom Action Bar & Live Progress
* **Batch Stepper (`1`–`20`):** Queue up to `20` sequential Casting Couch renders in one tap.
* **`ROLL CASTING`:** Dispatches your filtered batch to **Bus Lane 99** and shows live remaining run counts while active (`CASTING… (N)`).
* **Completion Chime (`🔔`):** Toggle subtle audio chime alerts when your batch completes (saved locally in your phone browser).
* **`Cancel`:** Deletes queued Casting Couch jobs from the ComfyUI queue and sends an immediate interrupt without touching desktop jobs.
* **Live WebSocket Progress Bar:** Displays real-time sampling step progress (`Sampling · Step X/Y`), pauses WebSockets cleanly when your phone screen locks or backgrounds, and falls back to automatic `3`-second queue polling whenever WebSocket reconnects.

### Session Gallery, Pinch-Zoom Lightbox & Executive Reports
* Every finished render and its matching `.txt` **Executive Report** sidecar save into `ComfyUI/output/mobile_apps/Casting_Couch/<YYYY-MM-DD>/<session>/`—completely separate from `/ssg/brb` and mobile Matrix Sweep folders.
* Tap **`Gallery`** to browse the active session's grid (with a one-tap **`↻ Refresh`** chip), tap any thumbnail to open the full-screen lightbox with pinch-to-zoom (`1×`–`5×`), double-tap zoom (`2.5×`), pan, and previous/next navigation, and tap **`Read Report`** to inspect the full `.txt` Executive Report directly on your phone.

---

## Full 7-Module Headless Pipeline & Shared Ecosystem Assets

* **Built-In Model Matrix Defaults:** Every Casting Couch run executes the full 7-module SSG studio headlessly (`SSG Model Omnibus` → `SSG LoRA Toolbox` → `Lip Service` → `Hold My Beer` → `Catfishin'` → `Spit Shine` → `SSG Money Shot`) using built-in **Model Matrix** baselines for CLIP/VAE pairing, sampler, scheduler, steps, CFG, `1.5×` Hi-Res on UNet checkpoints (native resolution on DiTs), landscape wide-frame guardrails for 3+ character casts, automatic **V8 Multi-Pass Silhouette Isolation**, automatic Face + Eye detailing, capped `2×` upscale (`2K`) with **True Color Clean** finishing, stealth metadata-free PNG export, and full VRAM/RAM purges between renders.
* **Shared Library, Zero Desktop Collisions:** Draws automatically from your installed checkpoints, Character LoRAs (with trigger and provenance metadata), and saved **Build-a-Bae** DNA characters—while never overwriting your desktop presets or saved overrides.
* **Inspecting & Resetting Saved Overrides:** To inspect or clear saved Model Matrix overrides across SSG without touching your disk libraries or sessions, open `/ssg/docs` (or desktop **`?` Hub Document Viewer**) → **Saved Overrides** → **Complete Reset**.

---

## Technical Reference

* **Storage & Output Paths:**
  * Session Outputs & `.txt` Executive Reports: `ComfyUI/output/mobile_apps/Casting_Couch/<YYYY-MM-DD>/<session>/`
  * Shared Build-a-Bae DNA Characters: `ComfyUI/user/ssg_suite/dna_chars/`
  * Incremental Mobile Catalog Cache: `ComfyUI/user/ssg_suite/telemetry/mobile_catalog_cache.json`
* **Relative API Routes:** `/ssg/casting_couch`, `/ssg/casting_couch/catalog`, `/ssg/casting_couch/queue`, `/ssg/mobile/session`, `/ssg/mobile/session/new`, `/ssg/mobile/queue_status`, `/ssg/mobile/vram_lock`, `/ssg/mobile/gallery`, `/ssg/mobile/image`, `/ssg/mobile/report`, `/ssg/mobile/manifest_casting_couch.json`.
* **Key Limits & Defaults:**
  * Execution Architecture: Strictly mobile web app (no ComfyUI canvas node); isolated headless **Bus Lane 99** (`casting_couch` queue scope).
  * Batch Stepper Range: `1`–`20` renders per launch (sequential-walk themes auto-match scenario count up to `20`).
  * Default Filters: All Compatible Models (Random), All Compatible Character LoRAs (Random), `SFW Only`, `Auto/Any` pairing, `Random 1–4` cast count, All Random base mediums, All Random themes.
  * Catalog & Polling Timings: Server-side catalog cache TTL `300s` with incremental mtime/size delta syncing; WebSocket fallback queue poll interval `3s`; lightbox zoom range `1×`–`5×` (double-tap `2.5×`).