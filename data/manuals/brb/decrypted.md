# The Big Red Button — Classified Manual (Decrypted)

> **DECRYPTION STATUS:** `VERIFIED — DRIVE SECTOR 0x99 UNLOCKED`  
> Congratulations — you found the Easter egg! Click the BRB button in the node dispensary before reading this manual if you got here from decrypting the cipher.

Most image workflows ask you to pick a checkpoint, pair matching text encoders and VAEs, choose compatible Character LoRAs, write a scene prompt, dial in solver math, set up face detailing, and configure an upscaler before you see a single picture. Sometimes you just want to slam one glowing red button and watch the entire studio roll something wild and finished from top to bottom.

**The Big Red Button** is a hidden, zero-settings surprise generator built into SSG Smart Modules. It has zero sliders, zero dropdowns, and zero wires by design—it never plugs into a normal `B1`–`B5` ComfyUI workflow. Instead, it runs the full 7-module SSG studio headlessly on its own isolated **Bus Lane 99** through two dedicated interfaces: a standalone **ComfyUI canvas node** (`TheBigRedButton`) and a touch-friendly **mobile web app** (`/ssg/brb`). It also hides a powerful **Matrix Sweep** developer tool capable of stress-testing every compatible image model family installed on your machine in one unattended pass.

---

## Pushing Past the Reaper (First-Time Unlock)

The Big Red Button guards its Easter egg behind a 3-press Reaper unlock sequence shared across desktop and mobile:

1. **Press 1 (Strike 1):** The bezel flashes cyan **3 times** and the Reaper appears with a playful first warning.
2. **Press 2 (Strike 2):** The bezel flashes cyan **2 times** and the Reaper delivers one last chance to walk away.
3. **Press 3 (Activation):** The dome fires your very first full-rig surprise render! Once that run completes:
   * The Reaper Finale modal appears (including a one-click **`📂 Open Output / The Big Red Button`** button on desktop) confirming this classified manual is decrypted.
   * The compact **Batch** counter appears beneath the dome (`1`–`50` on desktop; `1`–`20` on mobile).
   * The **`BRB`** chip inside the **SSG Smart HUD** node dispensary unlocks permanently for one-click spawning.

---

## What Happens Under the Hood on Every Press

Every single press (and every tick of a batch) runs an isolated 8-stage pipeline on **Bus Lane 99** without touching or altering your desktop `B1`–`B5` lanes or presets:

1. **Random Compatible Model (`SSG Model Omnibus`):** Picks a random compatible native image checkpoint or diffusion model from your installed library and pairs it strictly using built-in **Model Matrix** CLIP + VAE baselines so personal overrides never destabilize a random roll.
   * *Automatically skips* video models, wrapper-only non-native families (`Sana` & `Kolors`), unsupported dual-loader `Ideogram 4.0`, and any family you remove from your allowlist (`Ideogram 4.6` is enabled and eligible).
2. **Automatic Casting (`SSG LoRA Toolbox`):** Casts **1–4 subjects** using strict exact-architecture **Character LoRAs** (excluding non-character and multi-character combo LoRAs, and keeping Turbo/Fast/Distilled Z-Image LoRAs off Z-Image Base), filling any remaining open slots with saved **Build-a-Bae** DNA characters or randomized **Stunt Doubles**.
3. **Procedural Director (`Lip Service`):** Rolls a fresh cohesive theme, camera framing, wide-lens safeguard (`24mm` / `35mm`) on multi-character casts, lighting, and regional box layout (**SFW Only** by default; see Customization below to allow unfiltered rolls).
4. **Full Matrix Sampling (`Hold My Beer`):** Samples using clean Model Matrix baselines with **Tiled VAE** (`512px`) enabled, an automatic **`1.5×` Hi-Res** pass on classic UNet checkpoints (native resolution on DiT models), landscape wide-frame guardrails (`16:9`, `21:9`, or `3:2`) for 3+ character casts, and automatic **Multi-Pass Silhouette Isolation** (`0.28` seam blend) whenever regional Character LoRAs are active.
5. **Face & Eye Detailing (`Catfishin'`):** Runs automatic face detailing (up to 4 faces) plus automatic eye detailing whenever a compatible eye YOLO weight is installed locally.
6. **VRAM Purge & Finishing (`Spit Shine`):** Purges VRAM and RAM cleanly, then applies a clean capped **`2×` upscale** (`2K`) with **True Color Clean** finishing.
7. **Stealth Save & Executive Report (`SSG Money Shot`):** Saves a metadata-free PNG alongside a matching `.txt` **Executive Report** listing the exact checkpoint, family, Character LoRAs, prompts, and solver settings used.
8. **Clean Exit:** Guarantees a full VRAM and RAM purge at the end of every press or batch tick so back-to-back batches never accumulate memory pressure.

---

## Two Dedicated Interfaces — Canvas Node & Mobile App (`/ssg/brb`)

Both interfaces execute the exact same full-rig 7-module pipeline on isolated **Bus Lane 99** without touching desktop `B1`–`B5` workflow lanes or Mobile Companion (`Lane 98`).

### ComfyUI Canvas Node (`TheBigRedButton`)

* **Zero-Wire Isolated Execution:** Drop `TheBigRedButton` anywhere on your canvas with zero wires and zero Smart Sockets.
* **Animated Bezel & Batch Strip (`1`–`50`):** Pulses red while cooking (`Cooking...` / `Cooking (N left)...`), or cyan during a Matrix Sweep (`Matrix Sweep...`). Once unlocked, use the compact **`Batch`** strip (`-` / `+` or direct entry, `1`–`50`) beneath the dome—every batch tick rolls a fresh model, cast, scene, and seed while wiping VRAM between renders.

### Mobile Web App (`/ssg/brb`)

* **Standalone Phone Access:** Start ComfyUI with network listening enabled (for example with `--listen` over your LAN or Tailscale) and open `/ssg/brb` on your phone browser—no desktop canvas tab needs to be open, and it supports Add-to-Home-Screen installation.
* **Touch Controls & Surprise Gallery:** Smash the dome, queue batches (`1`–`20`), toggle the completion **`Chime`**, cancel runs with **`Cancel`**, start fresh dated session folders by closing and re-opening the app, and inspect renders + `.txt` Executive Reports inside the pinch-zoom **Surprise Gallery** (`ComfyUI/output/mobile_apps/BRB/<YYYY-MM-DD>/<session>/`).
* **Optional VRAM Lockout Guard:** Automatically disables the dome and displays a clear red banner if an optional external VRAM-lock guard is configured and reports an LLM holding GPU VRAM *(inactive by default; no external app required)*.

---

## Customization, Disclaimers & Push Alerts (`big_red_button_state.json`)

Both the desktop canvas node and `/ssg/brb` share `ComfyUI/user/ssg_suite/telemetry/big_red_button_state.json`:

* **Unfiltered (SFW + NSFW) Rolls (`allow_nsfw`):**
  * Defaults to **SFW Only** (`"allow_nsfw": "NO"`) on both desktop and mobile.
  * *Disclaimer:* If you have NSFW-biased checkpoints or LoRAs installed locally, SFW mode cannot strictly guarantee 100% SFW-only outputs whenever those weights get rolled.
  * To allow unfiltered (SFW + NSFW) rolls, open `big_red_button_state.json`, find `"allow_nsfw": "NO"`, delete `NO` (leaving `"allow_nsfw": ""`), and save.
* **Filtering Model Families (`allowed_model_families`):**
  * Delete any family key you want skipped during normal random rolls from `"allowed_model_families"` and save. Future Model Matrix image families append cleanly without re-adding families you removed.
* **Dispensary Drop-In (`dispensary_drop_animation`):**
  * Defaults to `false`. Set `"dispensary_drop_animation": true` in `big_red_button_state.json` and save if you want The Big Red Button to drop in when grabbed from the node dispensary.
* **Lock-Screen Push Alerts (`ntfy`):**
  * Set `"ntfy_topic": "your-private-topic"`, `"ntfy_enabled": true`, and optionally `"ntfy_server_url"` (defaults to the public `ntfy.sh` service, or point to your own self-hosted ntfy server), `"ntfy_token"`, and `"ntfy_click_url"` to receive phone alerts when a single surprise, full batch, or Matrix Sweep finishes—or immediately if a stage fails.

---

## Hidden Dev Mode — Matrix Sweep (Full Model-Family Rundown)

Built inside The Big Red Button is a hidden compatibility stress-tester called **Matrix Sweep**. Instead of rolling one random checkpoint, Matrix Sweep scans every compatible native image model installed on your disk (ignoring your personal `allowed_model_families` filter so nothing installed is overlooked), selects **one clean representative model per installed family** (preferring standard base checkpoints over novelty or GGUF builds), and runs an unattended, standardized test across every installed family using clean **Model Matrix** baselines.

### How Each Matrix Sweep Run Works

* **Fast Raw-Sampler Pipeline:** Every job runs **SSG Model Omnibus → SSG LoRA Toolbox → Lip Service → Hold My Beer (raw native sampling only — Hi-Res `OFF`, `Catfishin'` bypassed, `Spit Shine` bypassed)** and flushes VRAM and RAM cleanly between every single job.
* **Locked Base Mediums & SFW Prompts:** Every sweep job runs **SFW Only** and locks base mediums strictly to **`Photorealistic`** and **`Anime / Illustrated`** (choosing between those two locked mediums per run) so outputs stay easy to compare across architectures.
* **Native Resolution Capping (`≤ 1.35 MP`):** Each job selects a native resolution bucket for that family capped at **`1.35 MP`** (for example, `768×1344` portrait and `1344×768` / `1280×768` / `1280×720` landscape), always staying strictly inside the family's declared native buckets (so square-only families such as `SD 2.0 / 2.1` stay at `768×768` rather than stretching).
* **Exact 2-Slot Rule Per Installed Family:** Every installed eligible family queues **2 runs**:
  1. **Slot 1 — `Solo 9:16`:** Single-subject portrait test (`1` character).
  2. **Slot 2 — Multi-Character `16:9`:**
     * **Full Base Image Models (`26` eligible families):** Runs **`4-Cast 16:9`** (`4` characters) to test multi-character regional layout, Character LoRA casting, and Multi-Pass Silhouette isolation.
     * **Step-Distilled / Turbo / Lightning & Legacy UNet Models (`SD 1.5`, `SD 2.0 / 2.1` — `16` eligible families):** Runs **`Duo 16:9`** (`2` characters) matched to their safe crowd ceiling.

### Exact Maximum Scope & Runtime / Disk Heads-Up

Before kicking off a Matrix Sweep, keep the full scope in mind:

* **Model Matrix Breakdown:** Out of **63** total entries in the Central Model Matrix, **19** are video families and **2** are wrapper-only non-native image families (`Sana` and `Kolors`), leaving an exact maximum of **`42` eligible native image model families** (`26` full base families + `16` distilled/legacy families).
* **Exact Maximum Image Count (if all 42 eligible families are installed):**
  * **`42` eligible families × `2` slots per family = `84` images** *(plus `84` matching `.txt` Executive Report sidecars and `1` live-updating `MATRIX_SWEEP_SUMMARY.txt`)*:
  * **`42`** Solo `9:16` renders + **`26`** 4-Cast `16:9` renders + **`16`** Duo `16:9` renders = **`84` total renders**.
  * Any family without a compatible model, CLIP, and VAE on disk is logged as `SKIPPED` without queueing jobs, so your actual run count is always **`2 × [your installed eligible families]`**.
* **Time & Storage Planning:** Even with Catfishin' and Spit Shine bypassed, loading and unloading every installed model family sequentially takes significant GPU time (from several minutes on a small library to an hour or more if most of the 42 families are installed) and several hundred MB of disk space for PNGs and reports. You can stop early anytime via ComfyUI's Interrupt button or Mobile **Cancel**, which aborts remaining runs and writes a `CANCELLED` / `ABORTED` summary.

### Triggers, Outputs & Live Summary File

* **Desktop Canvas Node (`TheBigRedButton`):**
  * Hold **`Ctrl + Alt + Shift`** and click the red dome. The bezel flashes cyan 3 times, turns blue (**`Matrix Sweep Ready`**), locks the batch strip to **`N/A`**, and reveals the **`Character Preference`** button on the outskirts of the blue dome (plus a compact **`✕`** button to disarm back to red).
  * Click the blue dome to launch (**`Matrix Sweep...`**). Outputs and `MATRIX_SWEEP_SUMMARY.txt` write into **`ComfyUI/output/Matrix_Sweep/`**.
* **Mobile App (`/ssg/brb`):**
  * Tap the **`THE BIG RED BUTTON`** header title **7 times quickly** (within `1.8s` between taps) to flash cyan, then tap the button to arm **`Matrix Sweep Ready`** (button switches to blue, batch counter locked to **`N/A`**, revealing **`Character Preference`** beneath the dome).
  * Tap the cyan dome to launch into **`ComfyUI/output/mobile_apps/Matrix_Sweep/<YYYY-MM-DD>/<session>/`** alongside `MATRIX_SWEEP_SUMMARY.txt`.
  * When finished, tap the dome to either **Run Another Matrix Sweep** or return **Back to The Big Red Button**.
* **Live Summary Report (`MATRIX_SWEEP_SUMMARY.txt`):** Rewrites after every completed job with per-family `PASS` / `FAIL` / `SKIPPED` status, actual rendered resolution, elapsed time, completion timestamp, applied Character LoRAs (noting DNA / Stunt Double fallbacks when no family Character LoRA is installed), and running totals.

### Preferred Character LoRAs (Character Preference Picker)

* **Blue Button Trigger Only (Desktop & Mobile):**
  * Whenever Matrix Sweep mode is active (blue dome armed, running, or on the completion screen), a **`Character Preference`** button appears beside the dome with a count badge (for example, `3/8`) once selections exist.
  * You can open it before or during a sweep—updates apply live to subsequent jobs, and normal red BRB behavior stays completely unchanged.
* **Filtered Directory & Preview-Pane Checkmark Flow (Zero Typing):**
  * Opens the SSG directory explorer in Character-only mode, showing **model-family groupings** and eligible **Character LoRAs** (excluding styles, clothing, concepts, poses, tools, actions, and non-character/multi-character folders).
  * Single-click any Character LoRA to inspect its preview photo and metadata, then toggle **`Preferred for Matrix Sweep`** with a checkmark (**up to 8 preferred Character LoRAs**, with max-limit feedback, quick chips, and **Clear All**).
* **Priority Routing & Automatic Fallback:**
  * Preferences save under `ComfyUI/user/ssg_suite/telemetry/matrix_sweep_preferred_loras.json`.
  * Matching preferred picks cast first and record **`preferred_override`** in the sweep's verbose `.txt` sidecar diagnostics.
  * When the list is empty, has no match for the job's model family, or needs additional cast members, Matrix Sweep falls back cleanly to its popularity-weighted picker (and `uniform_fallback` if local sidecar metadata is sparse).

---

## A Note from SgtSauv

> Getting hooked on BeMyHero's random prompt generator is what pushed me to build my own generator in the first place, and the very first thought that hit me was: *"Could we build a true one-button push that just rolls everything?"*
> 
> Early on I was told it was too much to juggle, so I shelved it until we built the rest of the pack right up to the border of making it possible—then I jumped on it. I kept it hidden as an Easter egg so you'd stumble across it by accident. Hope you have half as much fun smashing this button as I do.

---

## Technical Reference

* **Storage & Output Paths:**
  * Shared State, Allowlist & ntfy Config: `ComfyUI/user/ssg_suite/telemetry/big_red_button_state.json`
  * Active Matrix Sweep Plan State: `ComfyUI/user/ssg_suite/telemetry/brb_matrix_sweep_plan.json`
  * Matrix Sweep Preferred Character LoRAs: `ComfyUI/user/ssg_suite/telemetry/matrix_sweep_preferred_loras.json`
  * Desktop BRB Outputs & Executive Reports: `ComfyUI/output/The Big Red Button/`
  * Desktop Matrix Sweep Outputs & Summary: `ComfyUI/output/Matrix_Sweep/` (`MATRIX_SWEEP_SUMMARY.txt`)
  * Mobile BRB Outputs: `ComfyUI/output/mobile_apps/BRB/<YYYY-MM-DD>/<session>/`
  * Mobile Matrix Sweep Outputs & Summary: `ComfyUI/output/mobile_apps/Matrix_Sweep/<YYYY-MM-DD>/<session>/` (`MATRIX_SWEEP_SUMMARY.txt`)
* **Relative API Routes:** `/ssg/brb`, `/ssg/brb/state`, `/ssg/brb/reaper_avatar`, `/ssg/brb/open_output_folder`, `/ssg/brb/arm_matrix_sweep`, `/ssg/brb/cancel_matrix_sweep`, `/ssg/brb/matrix_sweep_preferences`, `/ssg/brb/matrix_sweep_character_loras`, `/ssg/mobile/session`, `/ssg/mobile/session/new`, `/ssg/mobile/queue_status`, `/ssg/mobile/vram_lock`, `/ssg/mobile/gallery`, `/ssg/mobile/image`, `/ssg/mobile/report`, `/ssg/mobile/manifest_brb.json`.
* **Key Limits & Defaults:**
  * Execution Isolation: Dedicated **Bus Lane 99** (`0` inputs, `0` outputs on canvas node); never connects to desktop `B1`–`B5` lanes.
  * Batch Limits: Desktop canvas `1`–`50`; Mobile `/ssg/brb` `1`–`20`; Matrix Sweep batch cap `200` (auto-sized to `2 × installed eligible families`, up to `84`).
  * Matrix Sweep Ceiling: `42` max eligible native image model families (`26` full base × 2 + `16` distilled/legacy × 2 = `84` max images); resolution capped at `≤ 1.35 MP`; locked to `2` base mediums (`Photorealistic`, `Anime / Illustrated`), SFW Only, raw Hold My Beer only.
  * Reaper & Gesture Constants: `2` warning strikes before first-run activation; mobile Matrix Sweep arm gesture = `7` header taps within `1.8s` per tap.
