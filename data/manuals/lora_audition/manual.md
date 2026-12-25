<p align="center"><img src="web/assets/module_images/ssg_lora_audition.png" alt="SSG LoRA Audition"></p>

# SSG LoRA Audition


**SSG LoRA Audition** helps you spot duplicate Character LoRAs in your library and test them side by side against a **single reference image model**. It automatically groups look-alike or multi-version LoRAs for the same character, renders comparison grids so you can see which versions hold up best, and lets you safely move redundant LoRAs—along with all matching preview and metadata files—into a `_Quarantine` folder with one confirmation click.

It is a completely self-contained tool: drop it on the canvas, pick 1 solid reference checkpoint, and open the full-screen comparison grid whenever you are ready. For general ComfyUI and pack-wide basics, see the Master Manual (`data/manuals/manual.md`).

---

## Node Face Controls

The node face matches **SSG Model Audition** with 7 compact rows:

1. **Status Banner (Top Row):** A full-width informational readout displaying your selected LoRA count and detected duplicate cluster count.
2. **Rating & Theme Row:**
   - **SFW / NSFW Toggle:** Switches between safe-for-work and adult test scenes (and re-scans LoRA trigger tags to match).
   - **Theme / Preset Dropdown:** Offers 3 curated test scenes per mode:
     - *SFW:* `Cyberpunk Rain Street`, `Sunlit Alpine Meadow`, `Royal Stone Courtyard`
     - *NSFW:* `Open-Air Hot Spring`, `Solo Explicit Anatomy`, `Neon Cyberpunk Boudoir`
3. **Model / Checkpoint Picker (`Model`):** Full-width folder-tree picker where you select **1 solid reference checkpoint** to pit candidate LoRAs against.
   - **Automatic Family Filtering & Cluster Recomputation:** Selecting a reference checkpoint automatically filters the candidate LoRA list to compatible families and recomputes duplicate character clusters for that filtered set.
4. **Medium Checkboxes:** Inline checkboxes for **`Raw`** (`None (Raw)` — default so each LoRA's native look stays clear), **`Photo`** (`Photorealism`), **`3D CGI`**, and **`Anime`**.
5. **Seed Row:** Direct **Seed** number box, **`S1`–`S5`** curated seed-bank cycler, and **`🔒` Lock / `🎲` Randomize** toggle.
6. **Action Row:**
   - **`▶ Run LoRA` / `⏹ Stop`:** Runs every selected LoRA against the selected reference checkpoint and style, or stops cleanly while freeing memory.
   - **`🖼 Call Grid`:** Opens the full-screen **Cull & Quarantine Grid** modal.
7. **Progress & Status Footer:** Live progress bar with completed/total render counts and a status line showing the active checkpoint/LoRA, completion summary, or duplicate cluster count.

---

## Full-Screen Duplicate-Character Cull & Quarantine Grid

Click **`🖼 Call Grid`** on the node face to open the full-screen modal.

### Title Bar
- Selected LoRA count and render progress badges.
- **Session Dropdown:** Jump between the current batch and saved past audition runs.
- **`▶ Run LoRA` / `⏹ Stop`:** Start or stop the batch directly from the modal.
- **`⟳` Refresh:** Rescans LoRAs, checkpoints, and saved sessions.
- **`✕` Close:** Closes the modal (pressing `Esc` closes the **Ignored Words** popover first, or the modal if none is open).

### Collapsible Left Sidebar (`◀ Hide` / `▶ SHOW LORAS`)
Takes about one-third of the modal width when open and collapses to a vertical **`▶ SHOW LORAS`** rail so the results grid can fill the screen:
- **Tree Action Bar:** **`⊞ Expand All`**, **`⊟ Collapse All`**, **`Select Shown`**, and **`Clear`**.
- **Duplicate-Cluster Bar:**
  - **`Select All Dupes`:** Checks every LoRA inside a detected duplicate cluster in one click.
  - **`🧬 Group by Duplicate` Toggle:** Switches seamlessly between **`Tree`** (folder browser with amber `DUPE ×N` pills, recommended sidecar strength, file size, and family badges) and **`Clusters`** (grouped by detected character with a per-cluster **`Select All Duplicates`** button).
  - **`🚫 Ignored Words`:** Opens the in-sidebar **IGNORED WORDS** popover panel.
- **Cluster Match-Reason Badges & One-Click `Ignore Word`:** Inside each duplicate cluster card, a **`Matched:`** row displays the exact word tokens that grouped those LoRAs together. Click any token badge to ignore that word immediately, or click **`Ignore Word`** to add the primary match token and re-scan clusters on the spot.
- **Ignored Words Popover Panel:** Type any noisy creator tag or series word (press Enter or click **`+ Add`**) to exclude it before duplicate clustering runs, so unrelated LoRAs stop getting bundled together. Every saved word appears as a removable chip with an **`×`** button, and adding or removing words immediately re-scans the list.
- **Family Filter Pill:** Appears when a reference checkpoint is selected on the node face, showing which compatible LoRA family set is active.
- **Delayed Hover Preview:** Hover over any LoRA row for **475ms** to pop out a larger lazy-loaded preview popover (images or looping preview videos). Previews hide automatically while a batch is running or when the sidebar is collapsed.


### Cluster-Grouped Results Grid & Lightbox
- Results stream into sections organized by **`CLUSTER • <CHARACTER>`** and **`CHECKPOINT: <NAME>`** sub-headers, displaying each LoRA's active medium, applied sidecar strength, and file size.
- Click any thumbnail to open the full-screen **Lightbox**:
  - **`←` / `→`:** Step across renders.
  - **`Q`:** Mark or unmark the current LoRA for quarantine.
  - **`Esc` or Click:** Close the lightbox.

### Synced Quarantine & Confirmation Footer
- Checking **`Quarantine LoRA`** on any card marks that LoRA in red across every card for it simultaneously and displays the running count and reclaimed MB/GB total in the footer.
- **`Clear Marks`:** Clears all pending quarantine selections.
- **`☣ Quarantine Selected LoRAs + Sidecars`:** Opens a confirmation list before moving each checked LoRA and all matching companion sidecar/preview files safely into `<loras_root>/_Quarantine/<subfolder>/`. Nothing is permanently deleted.

---

## Technical Reference

- **Module Files:** `modules/lora_audition.py`, `web/js/ssg_lora_audition.js` (node class: `SSGLoraAudition`).
- **Session Storage:** `ComfyUI/output/LoRA_Audition/<YYYYMMDD_HHMMSS>/` containing rendered PNGs and `session_manifest.json` (up to 30 most recent sessions listed in the dropdown).
- **Quarantine Destination:** `<loras_root>/_Quarantine/<subfolder>/`, moving matching LoRA weights and companion sidecars/previews safely out of ComfyUI's scan folders.
- **Ignored Words Persistence:** `ComfyUI/user/ssg_suite/lora_audition/ignore_words.json`, dynamically resolved through ComfyUI's user directory helper (`get_user_ssg_dir()`).
- **Duplicate Clustering:** Normalizes character identity from primary trigger word → sidecar title → filename stem, strips parentheses/brackets, author suffixes, noise tokens, version tags, and user-configured ignored words/phrases, then merges overlapping or subset token sets into canonical clusters.
- **Reference Checkpoint Limit:** Locked to `1` reference checkpoint per batch (pick one solid reference checkpoint and pit candidate LoRAs against it).
- **Sidecar Strength & Triggers:** Reads recommended LoRA strength and separates SFW vs. NSFW trigger tags automatically for each LoRA using `parse_lora_audition_profile`.
- **Memory Management:** Executes explicit VRAM/RAM purges (`purge_vram_and_ram`) when switching checkpoints so large batches stay stable.
- **Live Progress Event:** WebSocket message `ssg_lora_audition_progress`.
- **Relative HTTP Routes:**
  - `GET /ssg/lora_audition/scan`
  - `GET /ssg/lora_audition/ignore_words`
  - `POST /ssg/lora_audition/ignore_words`
  - `DELETE /ssg/lora_audition/ignore_words`
  - `POST /ssg/lora_audition/run`
  - `POST /ssg/lora_audition/stop`
  - `GET /ssg/lora_audition/status`
  - `GET /ssg/lora_audition/sessions`
  - `GET /ssg/lora_audition/image`
  - `GET /ssg/lora_audition/preview`
  - `POST /ssg/lora_audition/quarantine`

---

<p align="center"><span style="color:#DC2626">█#¤ #¤█ ¤█# B#t█#n #¤█ h█re!</span></p>
