<p align="center"><img src="web/assets/module_images/ssg_lora_toolbox.png" alt="SSG LoRA Toolbox"></p>

# SSG LoRA Toolbox — User Manual


Loading LoRAs in ComfyUI usually means chaining a separate loader box for every single file, scrolling through one endless flat dropdown to find the right version for your checkpoint, and keeping a stack of browser tabs open just to copy and paste trigger words. Worse, the moment you try to blend two Character LoRAs in one scene—or apply a dedicated detail LoRA only to zoomed-in faces—standard loaders apply every LoRA blindly across the entire image.

**SSG LoRA Toolbox** brings that whole chain together inside one tidy, intelligent rack. You organize **Global**, **Regional**, and **Detailer** LoRAs right on the node face, browse your library through a visual folder tree with live previews and automatic compatibility sorting, inspect creator notes and trigger chips in one click, and drag LoRAs freely between stacks—or even across different SSG LoRA Toolbox nodes on your canvas. It shines as a full-featured standalone LoRA deck in any standard ComfyUI graph, and unlocks live bi-directional trigger syncing and isolated character/detailer routing the moment you run it inside an SSG pipeline.

---

## Everyday Controls on the Node Face

SSG LoRA Toolbox keeps its node face clean and interactive so you can adjust weights, audition ideas, and reorganize stacks without ever opening a menu:

* **3 Purpose-Built Stack Tiers (Reactive Node-Face Visibility):**
  * **`GLOBAL STACK` (`+ Add Global LoRA Slot`):** Shown automatically whenever **Hold My Beer**, **Lip Service**, or any stock/custom **Sampler** (`KSampler`, `KSamplerAdvanced`, `SamplerCustom`, `SamplerCustomAdvanced`, etc.) is present on the same bus lane / graph. Applies style, lighting, lens, clothing, or solo character LoRAs across the whole image, scaled together by the **Global Master Strength** multiplier.
  * **`REGIONAL STACK` (`+ Add Region LoRA Slot`):** Requires **both** **Lip Service** and **Hold My Beer** on the same bus lane. Holds isolated Character LoRAs routed to individual people in multi-character scenes; each slot keeps its own independent strength (unaffected by Global Master Strength).
  * **`DETAILER STACK` (`+ Add Detailer LoRA Slot`):** Shown automatically when **Catfishin'** is present on the same bus lane (dimming automatically if Catfishin' is soft-bypassed). Holds specialty LoRAs (skin texture, eyes, hands, lighting polish) applied strictly inside zoomed detailer crops—keeping independent weights and staying isolated from your main scene prompt.
  * **Non-Destructive Guardrail:** If a stack already has LoRAs loaded without a compatible host on the lane/graph (or when its host is removed or hard-bypassed), that stack stays visible and **dimmed** so no slots or weights are ever lost.
  * **Empty / Naked State (`NO SAMPLER FOUND`):** When all three stacks are hidden and empty (for example, on a fresh canvas or parked on lane `B0`), the node collapses to a single compact red **`NO SAMPLER FOUND`** banner box until a compatible host node is added.
* **Per-Row Controls:**
  * **`☰` Drag Handle:** Grab any loaded row to reorder it within a stack, move it between **Global**, **Regional**, and **Detailer**, or drop it onto **another SSG LoRA Toolbox node** anywhere on the canvas. Hold **`Ctrl`** (Windows/Linux) or **`Cmd`** (macOS) while dropping to **copy/clone** the row instead of moving it. Dropping across stacks or nodes automatically checks family compatibility, refreshes metadata, and syncs downstream buses cleanly.
  * **`●` Mute Dot:** Green means active; grey means muted. Muting a Regional Character LoRA **non-destructively stashes** its paired **Lip Service** regional box, stage geometry, chips, and trigger selections—unmuting brings the entire box right back without losing your layout.
  * **LoRA Name Slot:** Click any slot (or **`[Load LoRA]`**) to open the 3-tier split-pane folder-tree picker. Rows that do not match the active model family highlight **pink** right on the node face so accidental mismatches jump out immediately.
  * **`(i)` Quick-HUD Button:** Turns **emerald** when Civitai metadata is linked. Click **`(i)`** to pop open a compact floating card right next to the node showing preview media, base model, full-word variant pill, category badge, hash, direct Civitai link, variant-mismatch advisories (for example, pairing a Turbo LoRA with a Base checkpoint), and clickable trigger chips.
  * **`STR` & `CLIP` Weight Pills (`-20.00` to `+20.00`):** Drag horizontally, scroll the mouse wheel (`0.05` steps), or click to type an exact weight. Whenever a LoRA ships with a creator-recommended weight, SSG LoRA Toolbox applies it automatically—safely clamped between **`0.35`** and **`1.25`**—while strictly preserving any weight you edit manually.
  * **`✖` Delete:** Removes the slot cleanly and compacts regional box references.
* **LTX-Video 6-Track Sliders:** When an LTX-Video model is active (and `Force Single Strength` is off), each row expands smoothly into **`VID`**, **`CLIP`**, **`V2A`**, **`AUD`**, **`A2V`**, and **`OTH`** weight pills so visual style LoRAs never distort generated audio tracks.
* **`A`–`E` User Save Banks:** Create **as many save profiles (`.json`) as you want** for LoRA Toolbox and load **up to 5 separate profiles at once** into the top-center **`A`–`E`** banks inside the DOM modal for instant hot-swapping. Cycle loaded banks straight from the SSG Smart HUD pill, or open **`⚙ Advanced Settings`** and right-click any **`A`–`E`** bank button in the top-center title bar to save your stack profile to disk, load a saved `.json` profile, or empty that bank.

---

## Folder-Tree Picker & Smart Metadata Sniffing

### 3-Tier Split-Pane Folder-Tree Picker
Clicking any LoRA row opens a searchable split-pane browser designed for large libraries. Folders start collapsed (automatically expanding only to reveal your currently loaded LoRA or live search matches), with a **`[None / Clear]`** row pinned at the top and every file sorted into three clear compatibility tiers:
1. **`Direct Match` (Cyan):** Exact architecture match for your active model (for example, `Illustrious`, `Flux`, `Pony`, `Z-Image`, `SDXL`, `LTX-Video`).
2. **`Compatible` (Emerald):** Cross-compatible families that can still run cleanly (such as `Chroma` ↔ `Flux`, `Flux.2` ↔ `Flux.2 Klein`, or `NoobAI` ↔ `Illustrious`).
3. **`Incompatible / Other` (Slate):** Remaining architectures kept accessible below compatible matches whenever you want to experiment.

Each file row shows a compact single-letter variant badge—**`L`** (Lightning), **`T`** (Turbo), **`F`** (Fast), **`D`** (Distilled), **`B`** (Base), or **`R`** (Raw). **Single-click** any file to stage it and view its preview image or looping video, base model, variant badge, file size, recommended weight, hash, top trigger chips, and description in the right-hand pane. **Double-click**, click **`OK / Select`**, or press **`Enter`** to load it.

> **See it *before* you load it:** Traditional LoRA loaders only give you a node-face `(i)` or eye button *after* you've already blindly picked and loaded a file into a slot. SSG LoRA Toolbox flips that workflow—single-clicking inside the folder tree shows the preview image/video, base model, variant badge, trigger chips, and description *before* the LoRA ever hits your loader.

### Civitai-First Sidecars, `.safetensors` Header Reading & Safe Default Weights
SSG LoRA Toolbox builds rich local metadata automatically without making you hand-maintain spreadsheets:
* **Multi-Source Sniffing Priority:** Reads `ComfyUI-Lora-Manager` databases and local `.metadata.json` / `.civitai.info` sidecars first, then inspects sibling preview media (`.png`, `.jpg`, `.webp`, `.gif`, `.mp4`, `.webm`) and embedded **`.safetensors` binary headers** (extracting dataset tag frequencies and embedded weights safely from headers up to `100 MB`).
* **Clean Trigger Extraction:** Strips HTML tags, web links, boilerplate blurbs, and training-spec noise before showing triggers. Unmistakable inline author trigger lines (such as `Main trigger: ...` or `Activation words: ...`) promote cleanly to the top, and raw `<lora:...>` syntax is stripped automatically so triggers paste cleanly into prompts.
* **Creator-Recommended Weight Clamping:** Checks usage tips, Civitai example-image resource medians, `<lora:name:weight>` prompt medians, description notes, and `.safetensors` headers in priority order. Valid recommendations seed both `STR` and `CLIP` automatically on load, clamped safely to **`0.35`–`1.25`** so extreme demo values never blow out your image—and once you touch a weight manually, your custom value is never overwritten.

---

## Inside the Big LoRA Inspector Modal (`⚙ Advanced Settings`)

Opening **`⚙ Advanced Settings`** gives you a left sidebar with **`Overview / General`** at the top followed by dedicated color-coded sections for every loaded **Global**, **Regional**, and **Detailer** LoRA:

* **Overview / General Tab:**
  * **`Target Architecture / Filter Mode`:** Defaults to **`AUTO (Bus / Wire Sniffed)`** (reading either the SSG bus or your physical upstream model wire), or lets you switch to **`Unfiltered (Show All LoRAs)`** or lock any specific model family manually.
  * **`Global Master Strength` (`0.00`–`2.00`):** Scales every active Global LoRA together while leaving Regional and Detailer stacks independent.
  * **`Force Single Strength (LTX / Multi-Modal)`:** Collapses the 6-track LTX-Video sliders back to a standard `STR` + `CLIP` pair.
  * **`Civitai Web & API Service Provider`:** Choose between **`Civitai Standard`** (`civitai.com`) and **`Civitai Red`** (`civitai.red`).
  * **`Auto-Fetch Civitai Metadata on Run` (Default `ON`):** Looks up missing local `.metadata.json` sidecars by SHA-256 hash on execution and caches misses so private/local LoRAs aren't queried repeatedly.
  * **`Auto-Download Civitai Preview on Run` (Default `OFF`):** Optionally saves a matching local preview image alongside the LoRA file during metadata fetches.
* **Dedicated Per-LoRA Inspector Tabs:** Click any mounted LoRA in the sidebar to access:
  * **Strength Controls:** Tune **`Model Strength`** and **`CLIP Strength`** (double-click any slider value to type a number) and review the creator-recommended weight readout (including any clamping note).
  * **Classification & Civitai Actions:** Override **Classification** (`Subject/Character`, `Attire/Clothing`, `Style/Aesthetic`, `Detail/Concept`), click **`⬇ Fetch from Civitai`** or **`🌐 Open on Civitai`**, and inspect the full raw sidecar JSON.
  * **Preview Media & Triggers:** Browse the **Preview Media Carousel** (with one-click copy buttons for example positive/negative prompts and seeds) and manage every trigger tag.

---

## Trigger Injection & Filtering into Lip Service

When **SSG LoRA Toolbox** and **SSG Lip Service** share a bus lane, you never have to hand-type or chase LoRA triggers across nodes. SSG LoRA Toolbox provides four tightly connected trigger pathways—all staying **mirrored live in both directions** across **Lip Service's Global Box `0`** and **Regional Boxes `1–6`**:

1. **Automatic Main Anchor Injection (`★`):**
   Every active Global and Regional LoRA automatically identifies its primary **`★` anchor trigger** (prioritizing Civitai author trained words, unmistakable inline author trigger declarations, and alphanumeric character codes like `2b` or `t1fa`), pre-selects it on load, and dispatches it straight into **Lip Service's `⚡ LoRA Triggers`** deck and matching Global or Regional box.
2. **Automatic Physical Trait Triggers (`◆`) on Character LoRAs:**
   * For any **`Subject/Character`** LoRA (including Regional Character LoRAs), SSG LoRA Toolbox auto-selects up to **6** deduplicated **`◆` physical descriptors** (eye color, hair color, build/stature, hairstyle, freckles, pointed ears, horns, wings).
   * Excludes clothing, props, expressions, scenery, and camera tags, and deduplicates conflicting multi-outfit hair or eye colors.
   * Click the **`◆` / `◇`** diamond marker (or **`Shift+Click`** any eligible chip) to customize which physical traits stay auto-armed; choices save persistently for that LoRA.
3. **Fast Filtering via the Node-Face `(i)` Quick-HUD:**
   Click **`(i)`** on any row right on the ComfyUI canvas to toggle individual trigger chips on or off, hit **`Select All`** or **`Clear`**, or click **`📋 Copy Selected`** for instant clipboard use in standalone graphs. The Quick-HUD shows your clean, curated trigger deck and intentionally keeps unverified bonus tags out of the way so fast daily filtering stays clutter-free.
4. **Complete Unfiltered Triggers & Quarantined Bonus Tags in the Main Modal:**
   * **Unfiltered Cloud (`ALL SHIPPED TRIGGER TAGS — UNFILTERED`):** Open **`⚙ Advanced Settings`** and pick a LoRA tab to see *every* tag from sidecars and `.safetensors` headers, including auto-filtered dataset tags (dashed outlines with training frequency counts) so you can opt back into niche outfit, prop, or pose tags in one click.
   * **Quarantined Bonus Tags (`Possible Bonus Tags`):** Lists extra comma-separated tags sniffed from Civitai descriptions separately below the main cloud—kept strictly out of the Quick-HUD and main cloud.
   * **Live Two-Way Sync:** Clicking any chip in either section mirrors live straight into **Lip Service** (and toggling inside Lip Service's `⚡ LoRA Triggers` deck mirrors right back into both the modal inspector and `(i)` Quick-HUD).

---

## Standalone Mode vs. Full SSG Workflow

### Standalone (Anywhere in ComfyUI)
SSG LoRA Toolbox is a complete, full-featured LoRA workstation even if it is the only SSG module in your graph. Pair it with an **SSG Smart Socket** between your model loader and sampler/encoders (see `data/manuals/manual.md` for Smart Socket setup and bus lane basics):
* **Socket Inputs:** `model`, `clip`.
* **Socket Outputs:** `model`, `clip` (patched with every active **Global Stack** LoRA).
* Even completely standalone, SSG LoRA Toolbox includes:
  * Upstream wire sniffing for the 3-tier folder tree and pink mismatch highlighting.
  * Civitai sidecar and `.safetensors` header reading with clamped creator-recommended default weights.
  * Node-face `(i)` Quick-HUD and full Inspector modal with `📋 Copy Selected`.
  * Drag-and-drop reordering, cross-node transfers, LTX-Video 6-track sliders, and 5 independent **`A`–`E`** banks.

### In an SSG Workflow
* **With SSG Model Omnibus:** Switching checkpoints or `A`–`E` banks immediately re-sorts the 3-tier folder tree, refreshes mismatch highlighting, and toggles LTX-Video 6-track sliders automatically.
* **With Lip Service:** Mirrors **`★`** main anchors, **`◆`** physical traits, curated Quick-HUD selections, unfiltered modal tags, and opted-in Possible Bonus Tags live in both directions across Global Box `0` and Regional Boxes `1–6`. Feeds active Character LoRAs directly into Lip Service's Automatic Cast Waterfall and non-destructively stashes regional boxes whenever a Regional Character LoRA is muted.
* **With Hold My Beer & Catfishin':** Routes **Regional Stack** LoRAs directly to Hold My Beer's isolated character silhouette passes and routes **Detailer Stack** LoRAs strictly into Catfishin's zoomed detailer crops.
* **With SSG Money Shot:** Exports complete `[Global]`, `[Region #]`, and `[Detailer]` LoRA lists, weights, and primary anchors straight into SSG Money Shot `.txt` sidecar reports.

---

## Resetting
* Click **`↺ RESET`** in the modal title bar to clear all slots in the active bank and return **Global Master Strength** to `1.00`.
* To inspect or wipe saved Model Matrix overrides across SSG without touching your saved LoRA banks or metadata caches, open **`?` Hub Document Viewer → Saved Overrides → Complete Reset**.

---

## Technical Reference

* **Storage Paths & External Configs:**
  * Saved `A`–`E` Stack Banks: `ComfyUI/user/ssg_suite/stacks/lora/`
  * Civitai Hash-Miss Cache: `ComfyUI/user/ssg_suite/telemetry/civitai_hash_misses.json`
  * Optional `ComfyUI-Lora-Manager` Integration: Automatically reads `settings.json`, SQLite model databases, and configured example media folders when installed.
* **Relative API Routes:** `/ssg/lora/metadata`, `/ssg/lora/civitai`, `/ssg/lora/physical_tags`, `/ssg/lora/preview`, `/ssg/lora/list`, `/api/ssg/lora/list`, `/ssg/lora/variant_map`, `/ssg/stacks/save`, `/ssg/stacks/load`.
* **Key Limits & Defaults:**
  * Weight Pill & Slider Range: `-20.00` to `+20.00` (`0.05` drag/scroll step); Global Master Strength: `0.00`–`2.00` (default `1.00`, applies strictly to Global Stack).
  * Creator-Recommended Default Weight Clamp: `0.35`–`1.25` (applied automatically on load only when no manual weight is set).
  * Physical Trait Auto-Selection Cap: Up to `6` deduplicated core/secondary physical descriptors per Character LoRA (persisted per LoRA when customized).
  * `.safetensors` Header Inspection Cap: Safely reads embedded JSON metadata headers up to `100 MB`.
  * Civitai Sync Defaults: `Auto-Fetch Civitai Metadata on Run` defaults `ON`; `Auto-Download Civitai Preview on Run` defaults `OFF`.
  * Cross-Stack & Cross-Node Drag-and-Drop: Standard drop moves the row; holding `Ctrl` (Windows/Linux) or `Cmd` (macOS) copies/clones the row into the target stack or SSG LoRA Toolbox node.

---

<p align="center"><span style="color:#DC2626">░h▒ B▒░ ▒░= ░u▒░=n =a░ ▒e=▒!</span></p>
