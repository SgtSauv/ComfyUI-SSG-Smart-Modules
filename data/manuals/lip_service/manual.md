<p align="center"><img src="web/assets/module_images/ssg_lip_service.png" alt="SSG Lip Service"></p>

# SSG Lip Service — User Manual


Writing good image prompts in ComfyUI usually means memorizing dozens of model-specific tag rules, typing out repetitive camera and lighting phrases by hand, and crossing your fingers whenever you want more than one person in the same picture. Switch from an anime checkpoint to a photorealistic DiT model, and suddenly the whole prompt format needs to be rewritten from scratch.

**SSG Lip Service** turns all of that into a visual, point-and-click creative desk. Instead of staring at a blank text box, you snap together ideas from organized chip decks, stage up to six characters directly on a live composition board, design reusable characters in the built-in **Build-a-Bae Lab**, or flip on the **Procedural Generator** and let Lip Service roll entire cohesive scenes for you automatically. Whether you want total manual control over every pixel of your layout or effortless one-click inspiration, Lip Service translates your choices into clean, model-ready prompts behind the scenes.

---

## Everyday Controls on the Node Face

Lip Service keeps its node face slim so your ComfyUI canvas stays uncluttered, while putting your daily controls one click away:

* **`⚙ Advanced Settings` & `[👁]` Live Prompt Compile Toggle:** Click **`⚙ Advanced Settings`** to open the full 3-column Studio modal. Click the **`[👁]`** eye button right beside it to pop out the floating **Live Prompt Compile** window—a movable, resizable panel that stays visible over your canvas and cleanly separates **Global (Box 0) — Positive / Negative** from **Regional (Boxes 1–6)** so you can always see the exact text leaving the node.
* **4 Quick-Access Dropdowns (Synced with the Studio):**
  * **`aspect_ratio`:** Picks your framing and shot ratio from `None` through `Extreme Close-Up (1:1)`, `Tight Portrait (4:5)`, `Glamour Editorial (3:4)`, `Cowboy Shot (2:3)`, `Full Body (9:16)`, `Standard Medium (4:3)`, `Cinematic Wide (16:9)`, `Theatrical Flat (1.85:1)`, `Anamorphic Scope (2.39:1)`, and `Panoramic Vista (21:9)`.
  * **`base_medium`:** Chooses the visual medium (`Photorealistic`, `Semi-Realistic / 3D`, `Anime / Illustrated`, `Painterly / Graphic`, or `None`).
  * **`camera_angle`:** Sets camera vantage (`Eye-Level`, `Top-Down / Overhead`, `Low-Angle / Upward`, `High-Angle`, `Dutch Angle / Tilted`, `Wide-Angle / Head-On`, `Wide-Angle / From Above`, `Wide-Angle / From Below`, or `None`).
  * **`lens_aperture`:** Picks optical depth (`24mm f/8`, `35mm f/4`, `50mm f/2`, `85mm f/1.4`, `135mm f/2`, or `None`).
* **Prompt Boxes & Core Dials:** Direct `positive_prompt` and `negative_prompt` text fields, `auto_quality`, `seed` + `control_after_generate`, and a compact live status bar.
* **`model` Input Socket & DiT Negative Auto-Hide:** Detects the loaded model family and applies Central Model Matrix defaults automatically. On single-conditioning DiT models, the negative prompt box hides itself unless **`NAG`** is active in Hold My Beer.
* **Quick HUD Pills:** Toggle between **`NORM`** (manual chip picking) and **`GEN`** (Generator armed) right from the SSG Smart HUD.
* **`A`–`E` User Save Banks:** Switch among up to 5 loaded `.json` save profiles at once for instant hot-swapping.

---

## Clickable Chip Decks — The Heart of Lip Service

Open **`⚙ Advanced Settings`** and the entire left column of the Studio is your **Chip Deck Rack**—an expandable accordion of clickable prompt cards so you can build rich scenes without hand-typing boilerplate. Each accordion header displays a live badge counting how many chips (or armed generator candidates) are active inside that deck.

### Key Decks in the Left Rail
* **`⚡ LoRA Triggers`:** Whenever you load LoRAs in **SSG LoRA Toolbox**, their anchor tags and individual trigger chips appear right at the top of the rack. Toggle individual triggers on or off for the Global scene or for any specific Regional Box—every toggle stays **mirrored live in both directions** with SSG LoRA Toolbox. If you mute a Character LoRA in SSG LoRA Toolbox, Lip Service non-destructively stashes that character's regional box and restores it cleanly when you unmute.
* **`🎨 Global Canvas`:** Your four foundational visual pillars in one place:
  * **Base Medium:** `Photorealistic`, `Semi-Realistic / 3D`, `Anime / Illustrated`, and `Painterly / Graphic`.
  * **Camera Framing:** 11 shot-framing and aspect-ratio cards that simultaneously shape your prompt and update the stage's aspect ratio.
  * **Camera Angle & Perspective:** 8 vantage options from eye-level to dramatic overhead or low-angle perspectives.
  * **Lens & Aperture:** 6 focal-length options accompanied by a built-in quick-reference legend (`24mm f/8` Wide Deep Focus, `35mm f/4` Street / Environmental, `50mm f/2` Standard Prime, `85mm f/1.4` Portrait Bokeh, `135mm f/2` Telephoto Compression).
* **Modular Styles & Additional Decks:** Extra decks loaded from your decks folder (including **Modular Styles**, **Expressions**, **Subject Position**, **Composition**, **Optical Effects**, and **Lighting Rigs**) slot neatly into the same accordion.
  * **Smart Medium Filtering on Modular Styles:** Modular Style chips are tied to their matching Base Medium family. Switching your `base_medium` automatically clears any incompatible Modular Style chips from your active selections and dims out mismatched style families (for instance, choosing `Semi-Realistic / 3D` clears cel-shading styles so your prompt never contradicts itself).

### `NORM` vs. `GEN` Mode on Chips
Chips behave intuitively depending on whether the Generator is idle or armed:
* **In `NORM` (Idle) Mode — Cyan Selection:** Clicking a chip turns it **cyan** and adds it directly to your prompt. Mutually exclusive sections (like Base Medium, Camera Framing, Lens, and Modular Styles) swap cleanly to a single choice, while box-scoped sections (like **Subject Position** and **Expressions**) tag whichever region pill is currently focused and display **rainbow indicator dots** (White for Global, Red/Orange/Yellow/Green/Blue/Purple for Regions `A`–`F`) so you can see at a glance who has which tag.
* **In `GEN` (Armed) Mode — Emerald Candidate Pools:** Clicking chips in Global Canvas and compatible decks turns them **emerald green**, marking them as **eligible candidates** for the Generator to roll from. Use the green **`All`** button to arm every eligible chip in a section or the red **`Clear`** button to exclude that section completely.

### `A`–`E` User Save Banks & Right-Click Bank Menu
Across the **top-center** of the Studio DOM modal sit five user save bank slots (**`A`**–**`E`**). You can create **as many save profiles (`.json`) as you want** for Lip Service, and the **`A`–`E`** banks let you keep **up to 5 separate profiles loaded at once** for instant hot-swapping. Left-click any letter to switch between loaded profiles. **Right-click** any bank button to open the disk menu:
* **`Save Bank [A–E]`:** Saves the bank's prompts, chip selections, regional layout, and generator settings to a reusable `.json` save profile.
* **`Load into Bank [A–E]`:** Loads any saved Lip Service profile `.json` into that slot.
* **`Empty Bank [A–E]`:** Wipes that slot back to a clean slate without touching your other banks.

---

## The Procedural Generator

When you want fresh creative ideas—or want to batch-generate varied scenes without manually rewriting prompts every run—the **Procedural Generator** in the right column takes the wheel. Instead of dumping random gibberish into your prompt, it acts like an art director that picks a cohesive theme, casts your characters, chooses framing and camera optics from your green pools, and stages everyone automatically on every **Queue Prompt**.

### Arming & Using the Generator
1. Click the **`Gen: IDLE`** toggle pill in the right-column **Engine Controls** grid so it lights up green as **`Gen: ARMED`** (or click **`GEN`** in the SSG Smart HUD).
2. In the left rail, your chip decks switch into **green candidate pools**. Keep everything green for maximum variety, or toggle specific mediums, aspect ratios, angles, and lenses on or off using individual chips, **`All`**, and **`Clear`**.
3. Under **`🎭 THEMES`** at the bottom of the right column, leave all eligible themes active (`ALL ACTIVE`) or click individual theme packs (plus **`All`** / **`Clear`**) to narrow the roll to your favorites. Custom user themes display a **`★`** marker, and whichever theme gets rolled lights up with **`⚡`**.
4. Queue a generation. On every run, Lip Service rolls a fresh combination, refreshes the stage layout and live preview cards, and compiles everything for your active model. When you click **`Gen: ARMED`** again to disarm back to **`Gen: IDLE`**, Lip Service cleanly clears all auto-rolled chips, themes, and auto-spawned boxes while leaving your own manual prompt edits and LoRA triggers untouched.

### Engine Controls (6-Button 3x2 Grid)
The right column organizes all runtime toggles into a compact **6-button (3x2) Engine Controls grid**:
* **`Gen: ARMED` / `Gen: IDLE`:** Compact toggle pill that arms or disarms the Procedural Generator.
* **`Auto Quality` (`ON` / `OFF`):** Appends clean, dialect-appropriate quality baselines for UNet checkpoints (`Standard`, `Booru`, `Pony`). On Natural-Prose DiT models and fast step-distilled checkpoints (`turbo`, `lightning`, `schnell`, `fast`, `hyper`), Auto Quality disables itself automatically (displaying **`🚫DiT Loaded`** on Natural-Prose DiTs) so boilerplate tags stay out of clean prose.
* **`Rating` (`SFW Only` / `ALL` / `NSFW Only`):** Immediately filters which themes and pools are eligible for rolls. On NSFW runs, a subtle natural matte-skin baseline applies automatically unless your prompt or theme explicitly calls for wet, sweaty, or glossy skin.
* **`Pairing` (`Auto/Any` / `Hetero` / `Yuri` / `BL` / `Futa`):** Guides gender selection across solo and multi-character cast rolls.
* **`Mode` (`Harmony Mode` / `Chaos Mode`):** **`Harmony Mode`** rolls one cohesive **Theme** per run and pulls matching environments, lighting, wardrobes, props, and scenarios together—even filtering out incompatible wide-angle vantages and stripping footwear or lower-body wardrobe clauses when a tight close-up portrait is rolled. **`Chaos Mode`** loosens thematic coupling for wilder, unexpected mashups across pools.
* **`Random` (`No-Repeat` / `Pure`):** **`No-Repeat`** remembers recent draws during your session so consecutive rolls stay fresh; **`Pure`** draws completely independently every run.

**Always-On Symbiosis:** **Symbiosis** between Lip Service and **SSG Catfishin'** is always active over the bus whenever both modules are in a workflow, automatically syncing rolled facial and macro expressions into Catfishin'. Inside Catfishin', the **Micro-Expressions** tab remains accessible with an in-tab **`Auto` / `Manual`** toggle to choose between Lip Service's synced macro expressions and manual micro-expression chip selection.
* **`Cast Size` (Stage Header):** Auto-rolling (**`RND (1-4)`**) goes up to **4 characters (`1–4`)**, weighted toward 1–2 characters and capped safely to fit your active model's resolution and aspect ratio. Manual stage layouts support up to **6 characters** (**`Solo (1G)`** through **`Hexa (6R)`**).
  * *6-Character Stage Note:* The stage supports up to 6 characters in the hopes of pulling 6-character generations, but past 4 characters the success rate drops off drastically and is hit-or-miss—try at your own risk.
  * *Smart Solo Locks:* Placing a Character LoRA in the **Global Stack** of SSG LoRA Toolbox—or manually attaching a **Build-a-Bae DNA** character to Global Box 0—displays a status banner and locks `Cast Size` to **`Solo (1G)`** so your global character isn't duplicated across multiple boxes. Move Character LoRAs to the **Regional Stack** in SSG LoRA Toolbox for multi-character rolls.
  * *Distilled / Turbo Advisory:* When a fast step-distilled model is active and you select 3 or more regional characters, Lip Service displays a gentle reminder that a full base checkpoint is recommended for crowded multi-character passes.

### The Automatic Cast Waterfall
Whenever the Generator rolls a scene and fills character slots, it follows a strict three-tier **Automatic Cast Waterfall** (while always respecting any manual actor you already locked into a box):
1. **Tier 1 — Active Character LoRAs:** Loaded Character LoRAs from your Regional Stack (or Global Stack in Solo) get first priority and assign one per character slot without duplicates.
2. **Tier 2 — Saved Build-a-Bae DNA Characters:** Any remaining open slots draw matching characters from your saved **Build-a-Bae** library that fit your active **`Pairing`** rule (never casting the same DNA character twice in one scene).
3. **Tier 3 — Randomized Stunt Doubles:** Any slots still open receive distinct **Stunt Doubles**—each automatically given varied hair color, hairstyle, eye color, and facial/build traits so multi-person scenes look like a real cast instead of identical clones.

---

## Build-a-Bae Lab, 6-Box Regional Stage & Live Preview

### `🧬 Build-a-Bae Lab` (Parametric Character Designer)
Click **`🧬 Build-a-Bae Lab`** at the top of the right column to design consistent, reusable characters without training a LoRA:
* **3 Clean Control Sections:** Shape **`1. Identity`** (Species, Lineage, Sex, Age, Fem-to-Masc Bias), **`2. Head`** (Hair Color, Hair Style, Eye Color, Face Shape), and **`3. Body`** (Height, Size, Body Shape, Muscle/Soft Composition, Chest Size & Type, Butt Size, Primary & Secondary Pigment).
* **Instant Tools:** Roll a coherent character in one click with **`🎲 RANDOM`**, reset sliders with **`↺ RESET`**, save and reload presets using **`💾 Save`** and the **`-- Saved BAEs --`** dropdown, or click **`⚡ Push to Box`** to attach the character live to whichever Lip Service box (Global or `A`–`F`) is currently active.
* **4-Dialect Live Telemetry:** The right half of the Lab previews your character compiled simultaneously into **`Prose`** (`SDXL/1.5`), **`Natural`** (`Flux/DiT`), **`Booru Tags`**, and **`Pony Score`**, complete with individual token health meters.

### The 6-Box Regional Stage (Center Column)
The center column keeps the visual stage locked at a generous working height above a scrollable preview dock, so your layout never collapses while you edit prompts.
* **Region Pills (`Global` + `A`–`F`):** Click **`Global`** to edit the overall scene (white) or click any active character region **`A`–`F`** (Red, Orange, Yellow, Green, Blue, Purple). Pick a headcount in **`Cast Size`** (`Solo (1G)` through `Hexa (6R)` manually, or `RND (1-4)` when auto-rolling; see the 6-character note above) or click **`Clear Stage`** to return to a single Global Canvas.
* **Drag, Resize & On-Stage Controls:** Move chest pins or resize regional boxes directly on the canvas. Each selected region displays a compact control bar right below the stage:
  * **`Depth` (`FG` / `MG` / `BG`):** Places characters in the foreground, midground, or background—controlling both prompt depth cues and front-to-back layering order during multi-pass renders.
  * **`Facing` (`AUTO`, `Front`, `3/4 L`, `3/4 R`, `Prof L`, `Prof R`, `Rear L`, `Rear R`, `Away`):** Directs which way the subject turns (and smartly avoids forcing rigid mugshot angles during multi-character interactive poses).
  * **`Style` (`Match Scene` / `2D / Anime Slot`):** Lets you lock an individual character slot to a crisp 2D/Anime silhouette pass inside a photorealistic scene (`2D-IN-PHOTO`).
  * **Contextual `Actor` Selector:** Assign `None (Prompt Only)`, `Female (1girl)`, `Male (1boy)`, Stunt Doubles, or any saved **Build-a-Bae DNA** character directly to the active slot.
* **`CC1`–`CC6` Copycat Badges:** When **SSG Copycat** runs in **Mode A (Regional)** on the same bus lane, linked regional boxes automatically show cyan **`CC1`**–**`CC6`** corner badges so you can verify which reference image is paired with which character.
* **`ℹ Seg Tiers` Button:** Click **`ℹ Seg Tiers`** in the stage header to inspect and select your silhouette segmentation tier in fallback priority order:
  1. **Tier 1 (`SAM 3`)** — Supports SAM 3 `.safetensors` weights loaded via Mugshot's shared loader.
  2. **Tier 2 (`SAM 2.1`)** — Supports Meta SAM 2.1 `.pt` weights.
  3. **Tier 3 (`YOLOv11x-seg Default`)** — Zero-setup default silhouette detector.
  4. **Soft Radial Fallback** — Automatic geometric fallback when no detector tier is active.
  * Each tier row displays a status badge (**`Available`**, **`Unavailable`**, or **`Runtime Missing`**), detected weight filenames, and a selectable **Active** checkmark. Selecting a tier pins it with a **`[Pinned]`** indicator (click **`Reset Auto`** to return to automatic tier selection). Choices persist in `user/ssg_suite/telemetry/module_defaults.json`.
* **Latent-Grid Snapping & Visual Composition Guides (`Guides` / `Snap` / `Arrange`):**
  * Boxes snap automatically to your active checkpoint's latent grid (**`8px`** on UNet models, **`16px`** on DiT models) with architecture-aware seam spacing. Click **`Arrange`** to tidy multi-box spacing in one click.
  * Toggle **`Guides: ON/OFF`** to display **Rule-of-Thirds** lines, a center crosshair reticle, **Anatomical Horizon Ticks** (`EYE ~18%`, `CHEST ~38%`, `HIP ~55%`, `FLOOR ~92%`), live pixel dimensions while dragging, and automatic **Posture Target Zones** (**`STAND`**, **`SEATED`**, **`LOW / KNEEL`**, **`RECLINE`**) whenever your prompt describes a matching posture.
  * Toggle **`Snap: ON/OFF`** for magnetic alignment to thirds, centerlines, and neighboring box edges (hold **`Alt`** while dragging to bypass snapping temporarily).

### Token Meters & Live Prompt Previews
* **Focused Token Health Meter (Right Column):** Tracks token weight for whichever slot you are currently editing (`GLOBAL TOKENS` or `BOX 1 (A) TOKENS`, etc.) using architecture-aware chunk math (`75t` CLIP chunks on UNet models; `256t` native / `512t` extended windows on DiTs).
* **`COMBINED SEQUENCE` Token Budget Meter (Stage Footer):** Sums **Global + all active Regional Boxes** together against the active model's total sequence ceiling (`256t` native / `512t` extended on DiTs; `225t` safe / `300t` dilution warning on CLIP/UNet) with clear green/amber/red status tags so tail-end character boxes avoid silent truncation.
* **Live Compiled Preview Dock & Floating `[👁]` Panel:** Inside the Studio, the scrollable preview dock below the stage shows formatted cards for **`[GLOBAL BASE]`** and every **`[REGION A–F]`** (marked **`ROLLED`** once executed). Outside the Studio on the main canvas, click **`[👁]`** next to **`⚙ Advanced Settings`** to keep the floating **Live Prompt Compile** window open while tweaking other nodes.

---

## Automatic Dialect, Conditioning & Final Cleanup

Lip Service reads the loaded checkpoint family automatically through the Central Model Matrix (including in standalone graphs via its `model` input socket):
* **Automatic Dialect Selection:** Formats tags, Build-a-Bae DNA, and theme entries in the active model's native language (`Standard`, `Natural`, `Booru`, or `Pony`)—including structured formatting for specialized models such as Ideogram 4.0 and NewBie-Image.
* **Automatic Conditioning Mode:** Dual-conditioning models (SDXL, Pony, Illustrious, SD 1.5) show the negative prompt box automatically, while single-conditioning DiT models hide it automatically unless **`NAG`** is enabled in Hold My Beer.
* **Final Prompt Cleanup:** Immediately before encoding, Lip Service runs an automatic dedupe and cleanup pass that strips redundant phrases and resolves conflicting positive/negative token pairs so your conditioning stays crisp.

---

## How Lip Service & Hold My Beer Work Together on `AUTO`

When **SSG Lip Service** and **SSG Hold My Beer** share a bus lane and Hold My Beer is set to **`AUTO`**, the two nodes operate like a single coordinated studio so you rarely have to juggle technical settings by hand:

1. **Automatic Aspect Ratio & Native Resolution Sizing:** Framing cards and Generator rolls broadcast straight to Hold My Beer, which computes area-preserving, 64px-aligned pixel dimensions for your active checkpoint's native pixel budget.
2. **Regional Boxes & Chest Pins Drive Multi-Pass Silhouettes:** Active regional boxes, `(x, y)` chest pins, `FG`/`MG`/`BG` depth planes, character prompts, and `2D / Anime Slot` locks flow directly to Hold My Beer. Hold My Beer switches to its **Regional Profile** automatically and isolates each character's silhouette in depth order when regional Character LoRAs are active.
3. **Smart Negative Prompt Visibility (`NAG` Handshake):** Single-conditioning DiT checkpoints hide the negative prompt box by default. Enabling **`NAG`** in Hold My Beer signals Lip Service across the bus to reveal it immediately.
4. **Synchronized Model & Bank Switching:** Changing checkpoints or banks in **SSG Model Omnibus** switches prompt dialect, `Auto Quality` eligibility, stage snapping grid (`8px` UNet / `16px` DiT), and Build-a-Bae DNA compilation in lockstep with Hold My Beer's Model Matrix defaults and sampler memory.

---

## Standalone Mode vs. Full SSG Workflow

### Standalone (Anywhere in ComfyUI)
Pair Lip Service with an **SSG Smart Socket** inside any standard ComfyUI graph (see `data/manuals/manual.md` for Smart Socket setup and bus lane basics).
* **Socket Inputs:** `model` *(detects the loaded model family and applies Central Model Matrix defaults automatically, including in standalone use)*, `clip`.
* **Socket Outputs:** `model`, `positive`, `negative`, `clip`, `seed`.
* **Advanced Settings / DOM Modal Gate:** Outside a full SSG workflow, the **`⚙ Advanced Settings`** button is **dimmed/disabled** and the DOM modal is blocked unless **Model Omnibus**, **LoRA Toolbox**, and **Hold My Beer** are all present and active on the same lane.
* **What Still Works in Standalone Mode:**
  * You still have the **node-face chip selectors** for global chip injection (`aspect_ratio`, `base_medium`, `camera_angle`, `lens_aperture`, and `auto_quality`).
  * Those chips do **not** appear inside the raw positive/negative prompt text boxes on the node face, because they are injected in Python during `execute()` and encoded directly into the standard **`positive`** (and **`negative`**, when in `DUAL` mode) conditioning outputs.
  * You **still have full access to the eyeball (`[👁]`) compiled preview button** so you can inspect the full compiled prompt output without any issue.

### In an SSG Workflow
* **With SSG Model Omnibus:** Automatic dialect, conditioning mode, Auto Quality, latent-grid stride, and Build-a-Bae recompilation whenever you switch checkpoints or banks.
* **With SSG LoRA Toolbox:** Live two-way LoRA trigger mirroring across Global Box 0 and Regional Boxes 1–6, automatic Character LoRA anchor injection, and non-destructive regional box stashing when Character LoRAs are muted or unmuted.
* **With Copycat & Puppeteer:** Displays **`CC1`**–**`CC6`** links with Copycat Mode A and mirrors regional geometry, depth planes, and aspect ratios with Puppeteer.
* **With Hold My Beer, Catfishin' & SSG Money Shot:** Drives `AUTO` resolution sizing and silhouette passes in Hold My Beer, forwards facial expression intents to Catfishin', and exports theme, dialect, and prompt telemetry into SSG Money Shot `.txt` sidecar reports.
* **With Smart Assistant:** Receives audited prompts, dialect translations, and non-overlapping chest pins while protecting any bank where the Procedural Generator is **`ARMED`**.

---

## Resetting
* Click **`↺ RESET`** in the Studio title bar to reset the active bank to clean defaults.
* To inspect or wipe saved Model Matrix overrides across SSG without touching your saved banks or Build-a-Bae characters, open **`?` Hub Document Viewer → Saved Overrides → Complete Reset**.

---

## Technical Reference

* **Storage Paths:**
  * Saved `A`–`E` Banks: `ComfyUI/user/ssg_suite/stacks/lip_service/`
  * Build-a-Bae DNA Characters: `ComfyUI/user/ssg_suite/dna_chars/`
  * Built-In Chip Decks: `data/decks/`
* **Relative API Routes:** `/ssg/dna_chars`, `/ssg/dna_chars/load`, `/ssg/dna_chars/save`, `/ssg/wildcards/list`, `/ssg/themes/list`, `/ssg/models/seg_tier`, `/ssg/matrices/expression`, `/ssg/stacks/save`, `/ssg/stacks/load`.
* **Key Limits & Defaults:**
  * Regional Stage Capacity: `1`–`6` boxes (`A`–`F`), `96px` minimum box dimension, latent-grid snap stride `8px` (UNet) or `16px` (DiT).
  * Token Ceilings: CLIP/UNet tracks `75t` per chunk (`150t` safe Global / `75t` safe Regional / `225t` safe Combined, `300t` dilution cap); DiT tracks `256t` native / `512t` extended sequence window.
  * Auto Cast Weights (`RND (1-4)`): 1 subject (`35%`), 2 subjects (`40%`), 3 subjects (`15%`), 4 subjects (`10%`), automatically capped to your model's safe pixel-floor ceiling (and `1`–`2` on step-distilled models).
  * Stage Viewport Geometry: Top stage locks between `560px` and `760px` (`64vh`) above the scrollable Live Compiled Preview Dock.

---

<p align="center"><span style="color:#DC2626">T#¤ #¤█ ¤█# B#¤█o¤ w¤█ h█#¤!</span></p>
