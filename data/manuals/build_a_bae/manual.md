# SSG Build-a-Bae (DNA Lab) — User Manual

**SSG Build-a-Bae (DNA Lab)** is a visual character creator tucked right inside **SSG Lip Service**. Pick a species, build, hair, eyes, and features with simple dropdowns and `-3` to `+3` sliders, save your character to your library, and reuse them across different image and video models—their description automatically rewrites itself to match whichever model you pick.

---

## How to Open It

Build-a-Bae lives inside **SSG Lip Service** rather than as its own node. Open **`⚙ Advanced Settings`** on Lip Service, then click **`🧬 Build-a-Bae Lab`** at the top of the right-hand column.

---

## Title Bar Controls

* **`-- Saved BAEs --`:** Load any saved character from your vault.
* **`💾 Save`:** Store the current character in your permanent DNA library.
* **`⚡ Push to Box`:** Attach the live character DNA to Lip Service's active Global or Regional Box (`1`–`6`).
* **`🎲 RANDOM`:** Roll a balanced, coherent random character (automatically skipping hair color when `Bald` is rolled, and keeping chest style sensible).
* **`↺ RESET`:** Restore the clean baseline `Human` defaults.

---

## 18 Character Controls (Left Column)

* **1. Identity:** **`Species`** (12 options: `Human`, `Elf`, `Orc/Goblinoid`, `Demi-Human`, `Anthro`, `Draconic`, `Little Folk`, `Lycanthrope`, `Undead`, `Celestial`, `Fiend`, `Cybernetic / Synth`), dynamic **`Lineage`**, **`Sex`** (`Female`, `Male`, `Androgynous`), **`Age`** (`-3` to `+3`), and **`Bias`** (`-3` Fem to `+3` Masc).
* **2. Head:** **`Hair Color`**, **`Hair Style`** (picking `Bald` cleanly omits hair color), **`Eye Color`** (natural, stylized, glowing, and `Heterochromia`), and **`Face`** (`-3` Soft to `+3` Chiseled).
* **3. Body:** **`Height`**, **`Size`**, **`Body Shape`** (`Hourglass`, `Pear`, `Apple`, `Inverted Triangle`, `Rectangle`), **`Comp`** (soft to muscular), **`Chest Size`** + **`Chest Type`** (respects male/feminine chest rules based on `Sex` and `Bias`), **`Butt Size`**, and **`Primary` / `Secondary Color`** (organic, fantasy, and synthetic finishes).

Leaving any slider at `0` or dropdown at `Default` skips it cleanly so your prompt stays short and uncluttered.

---

## Live 4-Dialect Preview (Right Column)

Watch your character compile in real time across the four positive writing styles, each with token health gauges:
* **`Prose`** (`SDXL/1.5`) — concise comma-separated phrases.
* **`Natural`** (`Flux/DiT`) — 2–3 crisp, grammatical sentences ready for image and video DiT models.
* **`Booru Tags`** — clean underscored anime tags.
* **`Pony Score`** — Booru-formatted tags suited for Pony workflows.

The Compiled Dialect Telemetry panel focuses exclusively on these four positive dialect previews.

---

## Standalone Mode vs. SSG Workflow

### Standalone (Inside Standalone Lip Service)
Works anywhere **Lip Service** is used. For general socket setup and wiring concepts, see **`data/manuals/manual.md`**. Saving stores all four compiled dialects together inside one file, and pushing an edited character refreshes its existing attachment cleanly without duplicates.

### In an SSG Workflow
* **With SSG Model Omnibus:** Switching models or `A`–`E` banks automatically recompiles every attached DNA character into the active model's native dialect.
* **With Lip Service Generator & SSG LoRA Toolbox:** Saved DNA characters act as **Priority 2** in the automatic cast waterfall—stepping in right after active Character LoRAs, filtered by Lip Service's **Pairing** rule (`Auto/Any`, `Hetero`, `Yuri`, `BL`, `Futa`) without duplicates, before falling back to Stunt Doubles.
* **Protected From Override Resets:** Character files live in their own vault and stay untouched by **Complete Reset**.

---

## Technical Reference

* **Core Files:** `web/js/engines/ssg_build_a_bae.js`, `web/js/engines/ssg_bae_topography.js`, `web/js/engines/ssg_bae_compiler.js`.
* **Compiler Safeguards:** `compileDNA()` deduplicates tokens via `dedupeCommaString()`, avoids `"tall petite"` contradictions by mapping `body_size: -1` + `body_height >= 1` to `slight frame` / `slim_frame`, suppresses hair color when `hair_style === "Bald"`, and switches chest wording cleanly using `sex !== "Male" || anatomical_bias < 0`.
* **Storage Path:** `ComfyUI/user/ssg_suite/dna_chars/`.
* **Relative API Routes:** `/ssg/dna_chars`, `/ssg/dna_chars/load`, `/ssg/dna_chars/save`.

---

<p align="center"><span style="color:#DC2626">?░% ░i? %e░ ?░%t░% ░%s %?░e!</span></p>
