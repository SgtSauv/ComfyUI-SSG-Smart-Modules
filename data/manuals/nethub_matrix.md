# SSG NetHub: Master Model Family & Architecture Matrix (Runtime SSOT)

> **Hardware Calibration Note:** All baseline defaults (steps, CFG, samplers, schedulers, FlowMatch shifts, and resolutions) are calibrated starting points verified on an NVIDIA RTX 5080 (16 GB VRAM) consumer workstation. Community fine-tunes and distilled merges may require different step/CFG sweet spots; heavy models exceeding 16 GB VRAM have not been locally bench-tested.

---

## 1. Image Runtimes (46 Families)

<details class=ssg-docs-details>
<summary><strong>SD 1.5 (<code>sd15</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `comma_tags`
* **Text Encoders:** **CLIP 1:** CLIP-L (ViT-L/14) · **CLIP 2/3:** None
* **VAE / Latent:** SD 1.5 VAE (4-ch) · 8x / 4-ch · **Weighting:** Yes · **LoRA Key:** `sd15`
* **Sampling Defaults:** **Resolutions:** 512x512, 512x768, 768x512, 512x896, 896x512 · **Sampler / Sched:** `euler_ancestral` / `normal` · **CFG:** 6.0 – 8.0 (7.0) · **Steps:** 20 – 30 (20)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.35 / 0.75 · **Face Detail:** 0.22 / 24px / 4.0
* **Routing:** **Copycat:** **G1: `ipadapter`** (`ip-adapter-plus_sd15`, ViT-H) · **ControlNet:** Discrete (Pose / Depth / Canny)

</details>

---

<details class=ssg-docs-details>
<summary><strong>SD 2.0 / 2.1 (<code>sd2</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `comma_tags`
* **Text Encoders:** **CLIP 1:** OpenCLIP ViT-H · **CLIP 2/3:** None
* **VAE / Latent:** SD 2.x VAE (4-ch) · 8x / 4-ch · **Weighting:** Yes · **LoRA Key:** `sd2`
* **Sampling Defaults:** **Resolutions:** 768x768, 512x512 · **Sampler / Sched:** `dpmpp_2m` / `karras` · **CFG:** 6.0 – 7.5 (7.0) · **Steps:** 20 – 30 (20)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.35 / 0.75 · **Face Detail:** 0.22 / 24px / 4.0
* **Routing:** **Copycat:** **G1: `ipadapter`** (`ip-adapter_sd2`, ViT-H) · **ControlNet:** Discrete (Pose / Depth / Canny)

</details>

---

<details class=ssg-docs-details>
<summary><strong>SDXL 1.0 Base (<code>sdxl_base</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Dual · **Conditioning:** Dual · **Dialect:** `hybrid_prose_tags`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** OpenCLIP ViT-bigG
* **VAE / Latent:** SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** Yes · **LoRA Key:** `sdxl`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 640x1536, 1536x640 · **Sampler / Sched:** `dpmpp_2m_sde` / `karras` · **CFG:** 5.0 – 7.5 (6.5) · **Steps:** 25 – 35 (30)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.30 / 0.70 · **Face Detail:** 0.22 / 24px / 3.8
* **Routing:** **Copycat:** **G1: `ipadapter`** (`ip-adapter-plus_sdxl`, ViT-bigG) · **ControlNet:** **Union (Xinsir ProMax)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>SDXL Turbo (Distilled) (<code>sdxl_turbo</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** OpenCLIP ViT-bigG
* **VAE / Latent:** SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** No · **LoRA Key:** `sdxl`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152 · **Sampler / Sched:** `euler` / `sgm_uniform` · **CFG:** 1.0 – 1.5 (1.0) · **Steps:** 1 – 6 (4)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.25 / 0.50 · **Face Detail:** 0.18 / 24px / 1.0
* **Routing:** **Copycat:** **G1: `ipadapter`** (`ip-adapter-plus_sdxl`, ViT-bigG) · **ControlNet:** Discrete Only

</details>

---

<details class=ssg-docs-details>
<summary><strong>SDXL Lightning (<code>sdxl_lightning</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** `hybrid_prose_tags`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** OpenCLIP ViT-bigG
* **VAE / Latent:** SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** No · **LoRA Key:** `sdxl`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896 · **Sampler / Sched:** `euler` / `sgm_uniform` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 4 – 8 (8)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.25 / 0.55 · **Face Detail:** 0.18 / 24px / 1.0
* **Routing:** **Copycat:** **G1: `ipadapter`** (`ip-adapter-plus_sdxl`, ViT-bigG) · **ControlNet:** **Union (Xinsir ProMax)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>Pony Diffusion V6 XL (<code>pony_v6</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Dual · **Conditioning:** Dual · **Dialect:** `score_syntax`
* **Text Encoders:** **CLIP 1:** CLIP-L (Skip 2) · **CLIP 2/3:** OpenCLIP ViT-bigG (Skip 2)
* **VAE / Latent:** SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** No · **LoRA Key:** `pony`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768 · **Sampler / Sched:** `euler_ancestral` / `karras` · **CFG:** 5.5 – 7.5 (7.0) · **Steps:** 25 – 35 (25)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.30 / 0.68 · **Face Detail:** 0.19 / 28px / 3.5
* **Routing:** **Copycat:** **G1: `ipadapter`** (`ip-adapter-plus_sdxl`, ViT-bigG) · **ControlNet:** **Union (Xinsir ProMax)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>Illustrious / NoobAI (<code>illustrious</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Dual · **Conditioning:** Dual · **Dialect:** `danbooru_tags`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** OpenCLIP ViT-bigG
* **VAE / Latent:** SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** Yes · **LoRA Key:** `illustrious`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768 · **Sampler / Sched:** `euler_ancestral` / `normal` · **CFG:** 4.0 – 5.5 (4.5) · **Steps:** 20 – 28 (24)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.30 / 0.65 · **Face Detail:** 0.28 / 28px / 3.2
* **Routing:** **Copycat:** **G1: `ipadapter`** (`ip-adapter-plus_sdxl`, ViT-bigG) · **ControlNet:** **Union (Xinsir ProMax)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>Illustrious Fine-Tune (Anime / Low-CFG) (<code>illustrious_finetune</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Dual · **Conditioning:** Dual · **Dialect:** `danbooru_tags`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** OpenCLIP ViT-bigG
* **VAE / Latent:** SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** Yes · **LoRA Key:** `illustrious`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768 · **Sampler / Sched:** `euler_ancestral` / `simple` · **CFG:** 3.5 – 5.0 (4.0) · **Steps:** 20 – 28 (24)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.28 / 0.62 · **Face Detail:** 0.28 / 28px / 3.0
* **Routing:** **Copycat:** **G1: `ipadapter`** (`ip-adapter-plus_sdxl`, ViT-bigG) · **ControlNet:** **Union (Xinsir ProMax)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>Illustrious Pie / Dessert (DPM++ 2M Karras) (<code>illustrious_pie</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Dual · **Conditioning:** Dual · **Dialect:** `danbooru_tags`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** OpenCLIP ViT-bigG
* **VAE / Latent:** SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** Yes · **LoRA Key:** `illustrious`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768 · **Sampler / Sched:** `dpmpp_2m` / `karras` · **CFG:** 4.5 – 6.0 (5.0) · **Steps:** 25 – 35 (30)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.28 / 0.64 · **Face Detail:** 0.30 / 28px / 3.5
* **Routing:** **Copycat:** **G1: `ipadapter`** (`ip-adapter-plus_sdxl`, ViT-bigG) · **ControlNet:** **Union (Xinsir ProMax)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>Flux.1 [Dev] (<code>flux_dev</code>)</strong></summary>

* **Format / Topology:** Split / Checkpoint · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** T5-XXL (fp8 / fp16)
* **VAE / Latent:** Flux VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `flux`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1280x768, 768x1280, 1536x640 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.5 (1.0) · **Steps:** 20 – 35 (25)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.15 (`flux`) / 3.5 · **Denoise (Unmask/Mask):** 0.25 / 0.72 · **Face Detail:** 0.20 / 24px / 1.0
* **Routing:** **Copycat:** **G1: `ipadapter`** (`flux_ipadapter`, ViT-L / SigLIP) · **ControlNet:** **Union (InstantX)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>Flux.1 [Schnell] (<code>flux_schnell</code>)</strong></summary>

* **Format / Topology:** Split / Checkpoint · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** T5-XXL (fp8 / fp16)
* **VAE / Latent:** Flux VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `flux`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 1280x768, 768x1280 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 2 – 6 (4)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.0 (`flux`) / None · **Denoise (Unmask/Mask):** 0.20 / 0.60 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G1: `ipadapter`** (`flux_ipadapter`, ViT-L / SigLIP) · **ControlNet:** Passive repo link (`InstantX/FLUX.1-schnell-Controlnet-Union` HTTP 401 on HF)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Flux.1 Fast / Hyper-Dev (<code>flux_fast</code>)</strong></summary>

* **Format / Topology:** Split / Checkpoint · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** T5-XXL (fp8 / fp16)
* **VAE / Latent:** Flux VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `flux`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 1280x768, 768x1280 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.5 (1.0) · **Steps:** 6 – 10 (8)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.15 (`flux`) / 3.5 · **Denoise (Unmask/Mask):** 0.22 / 0.65 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G1: `ipadapter`** (`flux_ipadapter`, ViT-L / SigLIP) · **ControlNet:** **Union (InstantX)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>FLUX.1 Kontext Dev (<code>flux_kontext</code>)</strong></summary>

* **Format / Topology:** Split / Checkpoint · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** T5-XXL (fp8 / fp16)
* **VAE / Latent:** Flux VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `flux`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1280x768, 768x1280, 1536x640 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.5 (1.0) · **Steps:** 20 – 30 (20)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.15 (`flux`) / 2.5 · **Denoise (Unmask/Mask):** 0.25 / 0.72 · **Face Detail:** 0.20 / 24px / 1.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (Flux 16-ch VAE Ref Latents) · **ControlNet:** Unsupported (Native Edit Ref)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Flux.2 [Klein] 4B (<code>flux2_klein_4b</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM) · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-4B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `flux2_klein`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1408x1408, 1280x1600, 1600x1280 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 4 – 8 (4)
* **Patcher & Detail:** **Shift / Emb. Guid:** 2.02 (`None` native) / None · **Denoise (Unmask/Mask):** 0.22 / 0.68 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (VAE Ref Latents) · **ControlNet:** Unsupported (Native Multi-Ref)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Flux.2 [Klein] 9B (<code>flux2_klein_9b</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM) · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-8B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `flux2_klein`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1408x1408, 1280x1600, 1600x1280 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 4 – 8 (4)
* **Patcher & Detail:** **Shift / Emb. Guid:** 2.02 (`None` native) / None · **Denoise (Unmask/Mask):** 0.22 / 0.72 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (VAE Ref Latents) · **ControlNet:** Unsupported (Native Multi-Ref)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Flux.2 [Dev] (32B) (<code>flux2_dev</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM) · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Mistral 3 Small / 3.2 Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `flux2`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1408x1408, 1280x1600, 1600x1280 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 20 – 50 (28)
* **Patcher & Detail:** **Shift / Emb. Guid:** 2.02 (`None` native) / 4.0 · **Denoise (Unmask/Mask):** 0.25 / 0.72 · **Face Detail:** 0.20 / 24px / 1.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (FLUX.2 VAE Ref Latents) · **ControlNet:** Unsupported (Native Multi-Ref)

</details>

---

<details class=ssg-docs-details>
<summary><strong>FLUX.3 Image Klein (5.6B Base) (<code>flux3_klein</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM + VAE) · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-VL-4B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `flux3_klein`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1408x1408, 1280x1600, 1600x1280 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 3.0 – 4.5 (3.5) · **Steps:** 25 – 50 (50)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.94 (`None` native) / None · **Denoise (Unmask/Mask):** 0.25 / 0.72 · **Face Detail:** 0.20 / 24px / 3.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (Up to 10 Ref Latents) · **ControlNet:** Unsupported (Native 0–1000 Box Layout)

</details>

---

<details class=ssg-docs-details>
<summary><strong>FLUX.3 Image Klein (5.6B Distilled) (<code>flux3_klein_distilled</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM + VAE) · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-VL-4B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `flux3_klein`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1280x768, 768x1280, 1536x640 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 8 – 16 (16)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.94 (`None` native) / None · **Denoise (Unmask/Mask):** 0.22 / 0.68 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (Up to 10 Ref Latents) · **ControlNet:** Unsupported (Native Multi-Ref)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Chroma (8.9B) (<code>chroma</code>)</strong></summary>

* **Format / Topology:** Split · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** Flux VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `flux`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 1280x768, 768x1280 · **Sampler / Sched:** `euler` / `beta` · **CFG:** 3.0 – 5.0 (3.8) · **Steps:** 20 – 40 (26)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.24 / 0.68 · **Face Detail:** 0.20 / 24px / 3.2
* **Routing:** **Copycat:** **G1: `ipadapter`** (`flux_ipadapter`, ViT-L) · **ControlNet:** **Union (InstantX)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>Chroma Turbo / Flash (8.9B) (<code>chroma_turbo</code>)</strong></summary>

* **Format / Topology:** Split · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** Flux VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `flux`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 1280x768, 768x1280 · **Sampler / Sched:** `euler` / `beta` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 8 – 14 (10)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.22 / 0.58 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G1: `ipadapter`** (`flux_ipadapter`, ViT-L) · **ControlNet:** **Union (InstantX)** + Discrete

</details>

---

<details class=ssg-docs-details>
<summary><strong>Krea 2 (Raw) (<code>krea2_raw</code>)</strong></summary>

* **Format / Topology:** Split · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-VL-4B · **CLIP 2/3:** None
* **VAE / Latent:** Qwen-Image / Wan 2.1 VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `krea2`
* **Sampling Defaults:** **Resolutions:** 1408x1408, 1280x1600, 1600x1280, 1216x1664, 1664x1216, 1152x1728, 1728x1152, 1088x1920, 1856x1088, 1024x1024 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 3.0 – 5.0 (4.0) · **Steps:** 24 – 52 (28)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.15 (`None` native) / None · **Denoise (Unmask/Mask):** 0.25 / 0.65 · **Face Detail:** 0.20 / 24px / 3.2
* **Routing:** **Copycat:** **G3: `experimental_dit_ref`** (Style-Ref VAE Latents) · **ControlNet:** Unsupported (Native Ref)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Krea 2 (Turbo) (<code>krea2_turbo</code>)</strong></summary>

* **Format / Topology:** Split · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-VL-4B · **CLIP 2/3:** None
* **VAE / Latent:** Qwen-Image / Wan 2.1 VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `krea2`
* **Sampling Defaults:** **Resolutions:** 1408x1408, 1280x1600, 1600x1280, 1216x1664, 1664x1216, 1152x1728, 1728x1152, 1088x1920, 1856x1088, 1024x1024 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 6 – 12 (8)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.0 (`None` native) / None · **Denoise (Unmask/Mask):** 0.20 / 0.52 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G3: `experimental_dit_ref`** (Style-Ref VAE Latents) · **ControlNet:** Unsupported (Native Ref)

</details>

---

<details class=ssg-docs-details>
<summary><strong>SD 3.5 Large (8B) (<code>sd35_large</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Triple · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** OpenCLIP-bigG + T5-XXL
* **VAE / Latent:** SD3 VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `sd3`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 1216x832, 832x1216 · **Sampler / Sched:** `euler` / `sgm_uniform` · **CFG:** 4.0 – 5.5 (4.5) · **Steps:** 25 – 35 (28)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`sd3`) / None · **Denoise (Unmask/Mask):** 0.28 / 0.72 · **Face Detail:** 0.20 / 24px / 3.5
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Discrete (`Comfy-Org` SD 3.5 Large: Depth / Canny / Blur)

</details>

---

<details class=ssg-docs-details>
<summary><strong>SD 3.5 Large Turbo (<code>sd35_large_turbo</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Triple · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** OpenCLIP-bigG + T5-XXL
* **VAE / Latent:** SD3 VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `sd3`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 1216x832, 832x1216 · **Sampler / Sched:** `euler` / `sgm_uniform` · **CFG:** 1.0 – 1.5 (1.0) · **Steps:** 4 – 8 (6)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`sd3`) / None · **Denoise (Unmask/Mask):** 0.22 / 0.55 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Discrete (`Comfy-Org` SD 3.5 Large: Depth / Canny / Blur)

</details>

---

<details class=ssg-docs-details>
<summary><strong>SD 3.5 Medium (2.5B) (<code>sd35_medium</code>)</strong></summary>

* **Format / Topology:** Checkpoint / Split · **Encoders:** Triple · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** CLIP-L · **CLIP 2/3:** OpenCLIP-bigG + T5-XXL
* **VAE / Latent:** SD3 VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `sd3`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 1216x832, 832x1216 · **Sampler / Sched:** `euler` / `sgm_uniform` · **CFG:** 4.0 – 5.0 (4.5) · **Steps:** 24 – 32 (28)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`sd3`) / None · **Denoise (Unmask/Mask):** 0.28 / 0.70 · **Face Detail:** 0.20 / 24px / 3.5
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Discrete (Passive SD 3.0 links; no verified SD 3.5M repo)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Sana (0.6B / 1.6B) (<code>sana</code>)</strong></summary>

* **Format / Topology:** Split *(Wrapper Node Required — e.g., `SANA`)* · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Gemma-2-2B · **CLIP 2/3:** None
* **VAE / Latent:** Sana DC-AE (32-ch) · 32x / 32-ch · **Weighting:** No · **LoRA Key:** `sana`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 2048x2048 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 4.0 – 5.0 (4.5) · **Steps:** 14 – 25 (20)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`auraflow`) / None · **Denoise (Unmask/Mask):** 0.30 / 0.70 · **Face Detail:** 0.20 / 24px / 3.5
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Unsupported

</details>

---

<details class=ssg-docs-details>
<summary><strong>Lumina 2 (<code>lumina2</code>)</strong></summary>

* **Format / Topology:** Split / Checkpoint · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Gemma-2-2B · **CLIP 2/3:** None
* **VAE / Latent:** Lumina2 VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `lumina2`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1280x720 · **Sampler / Sched:** `res_multistep` / `simple` · **CFG:** 3.5 – 5.0 (4.0) · **Steps:** 25 – 30 (28)
* **Patcher & Detail:** **Shift / Emb. Guid:** 6.0 (`auraflow`) / None · **Denoise (Unmask/Mask):** 0.28 / 0.70 · **Face Detail:** 0.20 / 24px / 3.2
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Unsupported

</details>

---

<details class=ssg-docs-details>
<summary><strong>PixArt (Alpha / Sigma) (<code>pixart</code>)</strong></summary>

* **Format / Topology:** Split · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** SD 1.5 / SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** No · **LoRA Key:** `pixart`
* **Sampling Defaults:** **Resolutions:** 512x512, 1024x1024 · **Sampler / Sched:** `dpmpp_2m` / `karras` · **CFG:** 4.0 – 5.0 (4.5) · **Steps:** 20 – 28 (20)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.30 / 0.70 · **Face Detail:** 0.20 / 24px / 3.5
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Unsupported · **Regional:** **Bucket 7 (`dit_niche_soft`)** — global-first cohesion, soft cosine feathering, reduced regional strength, no hard vertical splits

</details>

---

<details class=ssg-docs-details>
<summary><strong>AuraFlow (<code>auraflow</code>)</strong></summary>

* **Format / Topology:** Split · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** No · **LoRA Key:** `auraflow`
* **Sampling Defaults:** **Resolutions:** 1024x1024 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 3.5 – 4.5 (4.0) · **Steps:** 25 – 32 (28)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.73 (`auraflow`) / None · **Denoise (Unmask/Mask):** 0.28 / 0.72 · **Face Detail:** 0.20 / 24px / 3.2
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Unsupported

</details>

---

<details class=ssg-docs-details>
<summary><strong>Kolors (<code>kolors</code>)</strong></summary>

* **Format / Topology:** Split *(Wrapper Node Required — e.g., `KwaiKolorsWrapper`)* · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** ChatGLM3-6B · **CLIP 2/3:** None
* **VAE / Latent:** SDXL VAE (4-ch) · 8x / 4-ch · **Weighting:** No · **LoRA Key:** `kolors`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 768x1024 · **Sampler / Sched:** `euler_ancestral` / `normal` · **CFG:** 5.0 – 5.0 (5.0) · **Steps:** 25 – 25 (25)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.30 / 0.70 · **Face Detail:** 0.22 / 24px / 3.8
* **Routing:** **Copycat:** **G1: `ipadapter`** (`kolors_ipadapter`, ViT-bigG) · **ControlNet:** Unsupported

</details>

---

<details class=ssg-docs-details>
<summary><strong>Z-Image Base (6B) (<code>z_image_base</code>)</strong></summary>

* **Format / Topology:** Split / Checkpoint · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-4B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.1 VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `z_image`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 720x1280, 1280x720, 1408x1408, 1280x1600, 1600x1280, 1088x1920, 1920x1088 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 3.0 – 5.0 (4.0) · **Steps:** 25 – 50 (30)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`auraflow`) / None · **Denoise (Unmask/Mask):** 0.25 / 0.70 · **Face Detail:** 0.18 / 24px / 3.2
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** **Union (`Z-Image-Fun-Union-2.1` Lite / Full)**

</details>

---

<details class=ssg-docs-details>
<summary><strong>Z-Image Turbo (6B Distilled) (<code>z_image_turbo</code>)</strong></summary>

* **Format / Topology:** Split / Checkpoint · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-4B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.1 VAE (16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `z_image`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 720x1280, 1280x720, 1408x1408, 1280x1600, 1600x1280, 1088x1920, 1920x1088 · **Sampler / Sched:** `res_multistep` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 6 – 9 (8)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`auraflow`) / None · **Denoise (Unmask/Mask):** 0.20 / 0.55 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** **Union (`Z-Image-Turbo-Fun-Union-2.1-lite`)**

</details>

---

<details class=ssg-docs-details>
<summary><strong>MOSS-Image Base / SFT (5B) (<code>moss_image_base</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM + VAE) · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3.5-9B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed, FP32) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `moss_image`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1280x768, 768x1280, 1536x640 · **Sampler / Sched:** `er_sde` / `simple` · **CFG:** 2.5 – 4.0 (3.0) · **Steps:** 25 – 50 (25)
* **Patcher & Detail:** **Shift / Emb. Guid:** 5.0 (`None` native) / None · **Denoise (Unmask/Mask):** 0.25 / 0.72 · **Face Detail:** 0.20 / 24px / 3.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (VAE Ref Latents) · **ControlNet:** Unsupported (MoGe-3 / Native Box) · **Regional:** **Bucket 7 (`dit_niche_soft`)** — global-first cohesion, soft cosine feathering, reduced regional strength, no hard vertical splits

</details>

---

<details class=ssg-docs-details>
<summary><strong>MOSS-Image Turbo (Distilled) (<code>moss_image_turbo</code>)</strong></summary>

* **Format / Topology:** Split / Checkpoint · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3.5-9B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed, FP32) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `moss_image`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1280x768, 768x1280, 1536x640 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 4 – 8 (8)
* **Patcher & Detail:** **Shift / Emb. Guid:** 5.0 (`None` native) / None · **Denoise (Unmask/Mask):** 0.20 / 0.50 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (VAE Ref Latents) · **ControlNet:** Unsupported · **Regional:** **Bucket 5 (`solo_duo_only`)** — distilled/turbo step cap (checked before Bucket 7)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Qwen-Image 2.1 (MMDiT) (<code>qwen_image_21</code>)</strong></summary>

* **Format / Topology:** Split · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-VL-8B · **CLIP 2/3:** None
* **VAE / Latent:** `qwen_image_2.1_vae` (64-ch / 16x) · 16x / 64-ch · **Weighting:** No · **LoRA Key:** `qwen_image`
* **Sampling Defaults:** **Resolutions:** 1328x1328, 1104x1472, 1472x1104, 1056x1584, 1584x1056, 928x1664, 1664x928, 1024x1024 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 3.0 – 4.5 (3.8) · **Steps:** 24 – 40 (28)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.1 (`auraflow`) / None · **Denoise (Unmask/Mask):** 0.28 / 0.70 · **Face Detail:** 0.20 / 24px / 1.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (VAE Ref Latents) · **ControlNet:** **Union (`Qwen-Image-2.1-Fun-Controlnet-Union`)**

</details>

---

<details class=ssg-docs-details>
<summary><strong>Qwen-Image 2.1 Turbo (<code>qwen_image_21_turbo</code>)</strong></summary>

* **Format / Topology:** Split · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-VL-8B · **CLIP 2/3:** None
* **VAE / Latent:** `qwen_image_2.1_vae` (64-ch / 16x) · 16x / 64-ch · **Weighting:** No · **LoRA Key:** `qwen_image`
* **Sampling Defaults:** **Resolutions:** 1328x1328, 1104x1472, 1472x1104, 1056x1584, 1584x1056, 928x1664, 1664x928, 1024x1024 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 5 – 10 (8)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`auraflow`) / None · **Denoise (Unmask/Mask):** 0.28 / 0.70 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (VAE Ref Latents) · **ControlNet:** **Union (`Qwen-Image-2.1-Fun-Controlnet-Union`)**

</details>

---

<details class=ssg-docs-details>
<summary><strong>Qwen-Image-Edit (Base / 2509 / 2511) (<code>qwen_image_edit</code>)</strong></summary>

* **Format / Topology:** Split · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen2.5-VL 7B (`qwen_2.5_vl_7b_fp8_scaled`) · **CLIP 2/3:** None
* **VAE / Latent:** Qwen-Image VAE (`qwen_image_vae`, 16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `qwen_image`
* **Sampling Defaults:** **Resolutions:** 1328x1328, 1104x1472, 1472x1104, 1056x1584, 1584x1056, 928x1664, 1664x928, 1024x1024 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 4.0 (2.5) · **Steps:** 4 – 40 (20)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`auraflow`) / None · **Denoise (Unmask/Mask):** 0.25 / 0.70 · **Face Detail:** 0.20 / 24px / 2.5
* **Routing:** **Copycat:** **G2: `native_dit_ref`** (16-ch VAE, `index_timestep_zero`) · **ControlNet:** Unsupported (Native Multi-Ref Edit)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Tencent HunyuanDiT (<code>hunyuan_dit</code>)</strong></summary>

* **Format / Topology:** Split / Checkpoint · **Encoders:** Dual · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** mT5-XXL · **CLIP 2/3:** CLIP-L
* **VAE / Latent:** Hunyuan 4-ch VAE · 8x / 4-ch · **Weighting:** No · **LoRA Key:** `hunyuan_dit`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 1280x768, 768x1280 · **Sampler / Sched:** `dpmpp_2m` / `karras` · **CFG:** 4.5 – 6.0 (5.0) · **Steps:** 20 – 35 (25)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) / None · **Denoise (Unmask/Mask):** 0.30 / 0.70 · **Face Detail:** 0.20 / 24px / 3.5
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Discrete (v1.2 Pose / Canny / Depth)

</details>

---

<details class=ssg-docs-details>
<summary><strong>ERNIE-Image (8B Base) (<code>ernie_image</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM + VAE) · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Ministral-3-3B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `ernie_image`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1280x768, 768x1280, 1536x640 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 2.5 – 5.5 (4.0) · **Steps:** 20 – 50 (30)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`None` native) / None · **Denoise (Unmask/Mask):** 0.25 / 0.72 · **Face Detail:** 0.20 / 24px / 3.2
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Unsupported · **Regional:** **Bucket 7 (`dit_niche_soft`)** — global-first cohesion, soft cosine feathering, reduced regional strength, no hard vertical splits

</details>

---

<details class=ssg-docs-details>
<summary><strong>ERNIE-Image Turbo (8B) (<code>ernie_image_turbo</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM + VAE) · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Ministral-3-3B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `ernie_image`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1280x768, 768x1280, 1536x640 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 6 – 10 (8)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`None` native) / None · **Denoise (Unmask/Mask):** 0.22 / 0.55 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Unsupported · **Regional:** **Bucket 5 (`solo_duo_only`)** — distilled/turbo step cap (checked before Bucket 7)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Anima (2B Base / Aesthetic) (<code>anima</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM + VAE) · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** `hybrid_tag_prose`
* **Text Encoders:** **CLIP 1:** Qwen-3 0.6B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** Qwen-Image VAE (`qwen_image_vae.safetensors`) · 8x / 16-ch (5D) · **Weighting:** No · **LoRA Key:** `anima`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1280x1280 · **Sampler / Sched:** `er_sde` / `simple` · **CFG:** 4.0 – 5.0 (4.0) · **Steps:** 30 – 50 (30)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`None` native) / None · **Denoise (Unmask/Mask):** 0.28 / 0.70 · **Face Detail:** 0.18 / 24px / 3.2
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Discrete (`Anima-LLLite`: Pose/Depth/LineArt/Scribble) · **Regional:** **Bucket 7 (`dit_niche_soft`)** — global-first cohesion, soft cosine feathering, reduced regional strength, no hard vertical splits

</details>

---

<details class=ssg-docs-details>
<summary><strong>Anima Turbo (2B) (<code>anima_turbo</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + LLM + VAE) · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `hybrid_tag_prose`
* **Text Encoders:** **CLIP 1:** Qwen-3 0.6B Text Encoder · **CLIP 2/3:** None
* **VAE / Latent:** Qwen-Image VAE (`qwen_image_vae.safetensors`) · 8x / 16-ch (5D) · **Weighting:** No · **LoRA Key:** `anima`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 8 – 12 (10)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`None` native) / None · **Denoise (Unmask/Mask):** 0.22 / 0.55 · **Face Detail:** 0.17 / 24px / 1.0
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Discrete (`Anima-LLLite`: Pose/Depth/LineArt/Scribble) · **Regional:** **Bucket 5 (`solo_duo_only`)** — distilled/turbo step cap (checked before Bucket 7)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Ideogram 4.0 (9.3B) (<code>ideogram4</code>)</strong></summary>

* **Format / Topology:** Split *(Unsupported in SSG — Dual-Model Loader: `DualModelGuider` + paired `unconditional` checkpoint)* · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-VL-8B · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `ideogram4`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 1376x768, 768x1376, 768x1344, 1344x768 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 – 1.5 (1.0) · **Steps:** 12 – 48 (20)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.0 (`None` native) / None · **Denoise (Unmask/Mask):** 0.25 / 0.70 · **Face Detail:** 0.20 / 24px / 1.0
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Unsupported (JSON Layout Prompts)

</details>

---

<details class=ssg-docs-details>
<summary><strong>Ideogram 4.6 DEV (9.3B) (<code>ideogram46</code>)</strong></summary>

* **Format / Topology:** Split *(Active / Supported — Single-Checkpoint CFG-Free)* · **Encoders:** Single · **Conditioning:** Single · **Dialect:** `natural_prose`
* **Text Encoders:** **CLIP 1:** Qwen3-VL-8B · **CLIP 2/3:** None
* **VAE / Latent:** FLUX.2 VAE (32-ch / 128-ch packed) · 16x / 128-ch · **Weighting:** No · **LoRA Key:** `ideogram4`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 1376x768, 768x1376, 768x1344, 1344x768 · **Sampler / Sched:** `euler` / `SSG Ideogram 4.6` · **CFG:** 1.0 – 1.0 (1.0) · **Steps:** 12 – 48 (12)
* **Patcher & Detail:** **Shift / Emb. Guid:** 1.0 (`None` native) / None · **Denoise (Unmask/Mask):** 0.25 / 0.70 · **Face Detail:** 0.20 / 24px / 1.0
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Unsupported (JSON Layout Prompts)

</details>

---

<details class=ssg-docs-details>
<summary><strong>NewBie-Image-Exp0.1 (3.5B) (<code>newbie_image</code>)</strong></summary>

* **Format / Topology:** Split (Diffusion + Dual LLM/CLIP + VAE) · **Encoders:** Dual · **Conditioning:** Dual · **Dialect:** `hybrid_tag_prose`
* **Text Encoders:** **CLIP 1:** Gemma3-4B-it · **CLIP 2/3:** Jina CLIP v2
* **VAE / Latent:** FLUX.1 VAE (`ae.safetensors`, 16-ch) · 8x / 16-ch · **Weighting:** No · **LoRA Key:** `newbie_image`
* **Sampling Defaults:** **Resolutions:** 1024x1024, 896x1152, 1152x896, 832x1216, 1216x832, 768x1344, 1344x768, 1024x1536, 1536x1024 · **Sampler / Sched:** `res_multistep` / `simple` · **CFG:** 4.0 – 5.5 (4.5) · **Steps:** 20 – 30 (28)
* **Patcher & Detail:** **Shift / Emb. Guid:** 6.0 (`auraflow`) / None · **Denoise (Unmask/Mask):** 0.28 / 0.70 · **Face Detail:** 0.18 / 24px / 3.5
* **Routing:** **Copycat:** **G4: `bypass`** (Auto-Bypass) · **ControlNet:** Unsupported (Native XML Layout Tags)

</details>

---

<details class=ssg-docs-details>
<summary><strong>NetaYume (<code>netayume</code>)</strong></summary>

* **Format / Topology:** Not in matrix *(regional classifier entry only)* · **Encoders:** Not in matrix · **Conditioning:** Not in matrix · **Dialect:** Not in matrix
* **Text Encoders:** **CLIP 1:** Not in matrix · **CLIP 2/3:** Not in matrix
* **VAE / Latent:** Not in matrix · **Weighting:** Not in matrix · **LoRA Key:** Not in matrix
* **Sampling Defaults:** **Resolutions:** Not in matrix · **Sampler / Sched:** Not in matrix · **CFG:** Not in matrix · **Steps:** Not in matrix
* **Patcher & Detail:** **Shift / Emb. Guid:** Not in matrix · **Denoise (Unmask/Mask):** Not in matrix · **Face Detail:** Not in matrix
* **Routing:** **Copycat:** Not in matrix · **ControlNet:** Not in matrix · **Regional:** **Bucket 7 (`dit_niche_soft`)** — global-first cohesion, soft cosine feathering, reduced regional strength, no hard vertical splits *(matched via `netayume`, `neta_yume`, `neta-yume`)*

</details>

---

## 2. Video Runtimes (19 Families)

This registry provides the Single Source of Truth for the **SSG Model Omnibus** and **SSG LoRA Toolbox**, enabling architecture-aware CLIP/VAE/Audio VAE loading, dynamic layer splitting (`VID`, `CLIP`, `V2A`, `AUD`, `A2V`, `OTH`), and bus telemetry dispatch.

<details class=ssg-docs-details>
<summary><strong>Wan 2.1 (T2V 1.3B / 14B) (<code>wan_21_t2v</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** UMT5-XXL (fp8_e4m3fn) · **CLIP 2/3:** None
* **VAE / Latent:** `wan_2.1_vae` (16-ch 3D VAE) · **Weighting:** N/A · **LoRA Key:** `wan`
* **Sampling Defaults:** **Resolutions:** 480x832, 832x480, 720x1280, 1280x720 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 5.0 (4.0–6.0) · **Steps:** 30 (25–40)
* **Patcher & Detail:** **Shift / Emb. Guid:** 8.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Character, Style, Lightx2v, Fun-Control / VACE

</details>

---

<details class=ssg-docs-details>
<summary><strong>Wan 2.1 (I2V 14B) (<code>wan_21_i2v</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** UMT5-XXL (fp8_e4m3fn) · **CLIP 2/3:** None
* **VAE / Latent:** `wan_2.1_vae` (16-ch 3D VAE) · **Weighting:** N/A · **LoRA Key:** `wan`
* **Sampling Defaults:** **Resolutions:** 480x832, 832x480, 720x1280, 1280x720 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 5.0 (4.0–6.0) · **Steps:** 30 (25–40)
* **Patcher & Detail:** **Shift / Emb. Guid:** 8.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** High Noise, Low Noise, Lightx2v, Fun-Control / VACE

</details>

---

<details class=ssg-docs-details>
<summary><strong>Wan 2.2 (14B Experts / Animate 2) (<code>wan_22</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** UMT5-XXL (fp8_e4m3fn) · **CLIP 2/3:** None
* **VAE / Latent:** `wan_2.1_vae` (16-ch 3D VAE) · **Weighting:** N/A · **LoRA Key:** `wan`
* **Sampling Defaults:** **Resolutions:** 480x832, 832x480, 720x1280, 1280x720 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 5.0 (4.0–6.0) · **Steps:** 30 (25–40)
* **Patcher & Detail:** **Shift / Emb. Guid:** 8.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** High/Low Experts, Animate 2, SkyReels V2–V3, Fun-A14B

</details>

---

<details class=ssg-docs-details>
<summary><strong>Wan 2.2 (TI2V-5B) (<code>wan_22_ti2v_5b</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** UMT5-XXL (fp8_e4m3fn) · **CLIP 2/3:** None
* **VAE / Latent:** `wan2.2_vae` (48-ch / 16x 3D VAE) · **Weighting:** N/A · **LoRA Key:** `wan`
* **Sampling Defaults:** **Resolutions:** 704x1280, 1280x704 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 5.0 (4.0–6.0) · **Steps:** 30 (25–40)
* **Patcher & Detail:** **Shift / Emb. Guid:** 8.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Unified 5B TI2V, Fun-5B-Control (Dedicated `wan2.2_vae`)

</details>

---

<details class=ssg-docs-details>
<summary><strong>HunyuanVideo 1.0 (13B) (<code>hunyuan_video</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** `CLIP-L` · **CLIP 2/3:** `LLaVA-LLaMA-3-8B`
* **VAE / Latent:** `hunyuan_video_vae` (16-ch 3D VAE) · **Weighting:** N/A · **LoRA Key:** `hunyuan_video`
* **Sampling Defaults:** **Resolutions:** 720x1280, 1280x720 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 6.0 (5.0–7.0) · **Steps:** 30 (25–40)
* **Patcher & Detail:** **Shift / Emb. Guid:** 7.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** SkyReels V1, FastVideo (8-step distill), Camera Motion, Style

</details>

---

<details class=ssg-docs-details>
<summary><strong>HunyuanVideo 1.5 (8.3B) (<code>hunyuan_video_15</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** `Qwen2.5-VL 7B` · **CLIP 2/3:** `ByT5`
* **VAE / Latent:** `hunyuan_video_1.5_vae` (16-ch 3D VAE) · **Weighting:** N/A · **LoRA Key:** `hunyuan_video`
* **Sampling Defaults:** **Resolutions:** 480x832, 720x1280, 1280x720 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 1.0 (1.0–6.0) · **Steps:** 20 (16–30)
* **Patcher & Detail:** **Shift / Emb. Guid:** 7.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** SSTA, Glyph-Aware Text, 1080p Super-Res

</details>

---

<details class=ssg-docs-details>
<summary><strong>LTX-Video 0.9.x (<code>ltx_video_1</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** `LTX VAE` (128-ch) · **Weighting:** N/A · **LoRA Key:** `ltxv`
* **Sampling Defaults:** **Resolutions:** 768x512, 512x768 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 3.0 (2.5–4.0) · **Steps:** 25 (20–35)
* **Patcher & Detail:** **Shift / Emb. Guid:** 2.05 (`None`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Stage LoRAs, Spatial Upscale, IC-LoRA

</details>

---

<details class=ssg-docs-details>
<summary><strong>LTX-Video 2.0 (<code>ltx_video_2</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** `LTX VAE` (128-ch) · **Weighting:** N/A · **LoRA Key:** `ltxv`
* **Sampling Defaults:** **Resolutions:** 768x512, 512x768 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 3.0 (2.5–4.0) · **Steps:** 25 (20–35)
* **Patcher & Detail:** **Shift / Emb. Guid:** 2.05 (`None`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Stage LoRAs, Spatial Upscale, IC-LoRA

</details>

---

<details class=ssg-docs-details>
<summary><strong>LTX-2.3 (22B Audio-Visual) (<code>ltx_video_23</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** `Gemma-3-12B` · **CLIP 2/3:** `LTX-2.3 Text Projection`
* **VAE / Latent:** `LTX-2.3 VAE` (128-ch / 32x) + `Audio VAE` · **Weighting:** N/A · **LoRA Key:** `ltxv`
* **Sampling Defaults:** **Resolutions:** 1280x720, 720x1280, 1280x704, 704x1280, 1056x608, 768x512 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 3.0 (2.5–4.0) · **Steps:** 25 (8–40)
* **Patcher & Detail:** **Shift / Emb. Guid:** 2.05 (`None`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Multi-Modal (`VID`/`CLIP`/`V2A`/`AUD`/`A2V`/`OTH`), IC-LoRA

</details>

---

<details class=ssg-docs-details>
<summary><strong>LTX-2.5 (Multishot / DFR Audio-Visual) (<code>ltx_video_25</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** `Gemma-4-12B` · **CLIP 2/3:** `LTX-2.5 Text Projection`
* **VAE / Latent:** `LTX-2.5 VAE` (128-ch / 32x) + `Audio VAE` · **Weighting:** N/A · **LoRA Key:** `ltxv`
* **Sampling Defaults:** **Resolutions:** 1280x720, 720x1280, 1280x704, 704x1280, 1056x608, 768x512 · **Sampler / Sched:** `euler` / `simple` · **CFG:** 3.0 (2.5–4.0) · **Steps:** 25 (8–40)
* **Patcher & Detail:** **Shift / Emb. Guid:** 2.05 (`None`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Multi-Modal (`VID`/`CLIP`/`V2A`/`AUD`/`A2V`/`OTH`), DFR, IC-LoRA

</details>

---

<details class=ssg-docs-details>
<summary><strong>CogVideoX (2B / 5B / 1.5) (<code>cogvideox</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** `CogVideo VAE` (16-ch 3D VAE) · **Weighting:** N/A · **LoRA Key:** `cogvideox`
* **Sampling Defaults:** **Resolutions:** 720x480, 480x720, 1280x720 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 6.0 (5.0–7.0) · **Steps:** 30 (25–40)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Motion, Character, Video-to-Video Transfer

</details>

---

<details class=ssg-docs-details>
<summary><strong>Mochi 1 (<code>mochi</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** `Mochi AsymmVAE` (12-ch) · **Weighting:** N/A · **LoRA Key:** `mochi`
* **Sampling Defaults:** **Resolutions:** 848x480, 480x848 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 4.5 (4.0–5.5) · **Steps:** 30 (25–40)
* **Patcher & Detail:** **Shift / Emb. Guid:** 3.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** High-Motion Dynamic LoRAs

</details>

---

<details class=ssg-docs-details>
<summary><strong>MiniMax H3 (33B Audio-Visual) (<code>minimax_h3</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** `Qwen3-VL` · **CLIP 2/3:** None
* **VAE / Latent:** `H3-VisualVAE` (16-ch) + `H3-AudioVAE` · **Weighting:** N/A · **LoRA Key:** `minimax_h3`
* **Sampling Defaults:** **Resolutions:** 1344x768, 768x1344, 1280x720, 720x1280 · **Sampler / Sched:** `res_multistep` / `simple` · **CFG:** 1.0 (1.0–5.0) · **Steps:** 20 (16–32)
* **Patcher & Detail:** **Shift / Emb. Guid:** 5.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Native Video + Stereo Audio LoRAs

</details>

---

<details class=ssg-docs-details>
<summary><strong>Kandinsky 5.0 Video (<code>kandinsky_5</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** `Qwen2.5-VL` · **CLIP 2/3:** `CLIP`
* **VAE / Latent:** `HunyuanVideo 3D VAE` (16-ch) · **Weighting:** N/A · **LoRA Key:** `kandinsky5`
* **Sampling Defaults:** **Resolutions:** 512x768, 768x512 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 1.0 (1.0–5.0) · **Steps:** 25 (16–35)
* **Patcher & Detail:** **Shift / Emb. Guid:** 5.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Video Lite (2B) / Pro

</details>

---

<details class=ssg-docs-details>
<summary><strong>Kandinsky 6.0 Video (Audio-Visual) (<code>kandinsky_6</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Dual · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** `Qwen2.5-VL` · **CLIP 2/3:** `CLIP`
* **VAE / Latent:** `HunyuanVideo 3D VAE` (16-ch) + `MMAudio VAE` · **Weighting:** N/A · **LoRA Key:** `kandinsky6`
* **Sampling Defaults:** **Resolutions:** 512x768, 768x512 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 1.0 (1.0–5.0) · **Steps:** 25 (10–35)
* **Patcher & Detail:** **Shift / Emb. Guid:** 5.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Synchronized 44.1 kHz Audio-Visual

</details>

---

<details class=ssg-docs-details>
<summary><strong>Cosmos Video (7B) (<code>cosmos_7b</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** `Cosmos VAE` (16-ch) · **Weighting:** N/A · **LoRA Key:** `cosmos`
* **Sampling Defaults:** **Resolutions:** 1280x704, 704x1280 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 5.0 (4.0–6.0) · **Steps:** 35 (30–45)
* **Patcher & Detail:** **Shift / Emb. Guid:** 5.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Camera Control, Transfer LoRAs

</details>

---

<details class=ssg-docs-details>
<summary><strong>Cosmos Video (14B) (<code>cosmos_14b</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Single · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** T5-XXL · **CLIP 2/3:** None
* **VAE / Latent:** `Cosmos VAE` (16-ch) · **Weighting:** N/A · **LoRA Key:** `cosmos`
* **Sampling Defaults:** **Resolutions:** 1280x704, 704x1280 · **Sampler / Sched:** `euler` / `normal` · **CFG:** 5.0 (4.0–6.0) · **Steps:** 35 (30–45)
* **Patcher & Detail:** **Shift / Emb. Guid:** 5.0 (`sd3`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G4: `bypass` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Flagship Camera Control, Transfer LoRAs

</details>

---

<details class=ssg-docs-details>
<summary><strong>AnimateDiff (SD 1.5) (<code>animatediff_sd15</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Single · **Conditioning:** Dual · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** CLIP-L (ViT-L/14) · **CLIP 2/3:** None
* **VAE / Latent:** SD 1.5 VAE (4-ch) · **Weighting:** N/A · **LoRA Key:** `animatediff`
* **Sampling Defaults:** **Resolutions:** 512x512 · **Sampler / Sched:** `euler_ancestral` / `normal` · **CFG:** 7.0 (6.0–7.5) · **Steps:** 25 (20–30)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G1: `ipadapter` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Motion Modules (v1, v2, v3), Camera Motion LoRAs (Dual Cond, G1 IP-Adapter)

</details>

---

<details class=ssg-docs-details>
<summary><strong>AnimateDiff (SDXL) (<code>animatediff_sdxl</code>)</strong></summary>

* **Format / Topology:** Video Runtime · **Encoders:** Dual · **Conditioning:** Dual · **Dialect:** N/A
* **Text Encoders:** **CLIP 1:** `CLIP-L` · **CLIP 2/3:** `OpenCLIP ViT-bigG`
* **VAE / Latent:** SDXL VAE (4-ch) · **Weighting:** N/A · **LoRA Key:** `animatediff`
* **Sampling Defaults:** **Resolutions:** 1024x1024 · **Sampler / Sched:** `euler_ancestral` / `normal` · **CFG:** 6.5 (5.0–7.5) · **Steps:** 25 (20–30)
* **Patcher & Detail:** **Shift / Emb. Guid:** None (`None`) · **Denoise (Unmask/Mask):** N/A · **Face Detail:** N/A
* **Routing:** **Copycat:** G1: `ipadapter` · **ControlNet:** N/A · **LoRA Categories & Hooks:** Motion Modules (Hotshot/XL), Camera Motion LoRAs (Dual Cond, G1 IP-Adapter)

</details>

---

## 3. Automation Slot & Pipeline Rules

### Model Loader Deck (Dynamic Slot Binding)

1. **Slot 1: Diffusion Model / UNet Weights**
   - Active across all monolithic checkpoints, split diffusion backbones, and GGUF models (`UnetLoaderGGUF`).
   - `.safetensors` headers (`__metadata__` and tensor key signatures) are sniffed first before falling back to filename/path matching.
   - **Non-Native ComfyUI Families (`native_comfy_supported = False`):** **Sana (0.6B / 1.6B)** (`sana`) and **Kolors** (`kolors`) are not supported by vanilla ComfyUI's native core loaders and require dedicated third-party wrapper custom nodes (e.g., `SANA` / `KwaiKolorsWrapper`). SSG Model Omnibus flags both with a **`REQUIRES WRAPPER NODE`** warning badge and skips native CLIP/VAE auto-pairing while keeping their specs in the matrix for SSG LoRA Toolbox and reference documentation.

2. **Slot 2: Primary Text Encoder (CLIP 1)**
   - Active on all split models. Loads CLIP-L, OpenCLIP ViT-H, T5-XXL, UMT5-XXL, mT5-XXL, Qwen2.5-VL, Qwen3-0.6B/4B/8B, Qwen3.5-9B (MOSS-Image), Qwen3-VL / Qwen3-VL-4B (FLUX.3 Klein / Krea 2), Qwen3-VL-8B (Qwen-Image 2.1 / Ideogram 4.0), Mistral 3 Small / Ministral-3-3B, Gemma-2/3/4, or ChatGLM3.
   - **FLUX.3 Klein Encoder Note:** Uses `Qwen3-VL-4B Text Encoder` as the primary CLIP/text encoder (`CLIPType.FLUX3`); `Qwen3.5-9B` is only an optional external prompt upsampler LLM.
   - **Ideogram 4.0 / 4.6 Encoder & Workflow Support Note:** Both use a single `Qwen3-VL-8B` text encoder (`CLIPType.IDEOGRAM4`) with canonical JSON prompt formatting and native ComfyUI `Ideogram4` schedule (`sampling_patcher = None`). **Ideogram 4.0 (`ideogram4`) is unsupported in the SSG workflow** (`ssg_workflow_supported = False`, badged **`REQUIRES DUAL LOADER`**) because it requires `DualModelGuider` + a paired `unconditional` checkpoint (~18.6 GB+ VRAM before CLIP/VAE overhead); it remains selectable in Model Omnibus **standalone mode** with its dual-loader badge clearly shown. Use **Ideogram 4.6 DEV (`ideogram46`)** (active/supported) for single-checkpoint CFG-free generation (12 steps, CFG 1.0, `euler`, built-in zero-dependency `SSG Ideogram 4.6` scheduler with `mu=1.25`, `sigma=2.25`, `alpha=0.25`).

3. **Slot 3: Auxiliary Text Encoder (CLIP 2)**
   - **Active when `encoder_topology` is `dual` or `triple`** (23 families: `sdxl_base`, `sdxl_turbo`, `sdxl_lightning`, `pony_v6`, `illustrious`, `illustrious_finetune`, `illustrious_pie`, `flux_dev`, `flux_schnell`, `flux_fast`, `flux_kontext`, `sd35_large`, `sd35_large_turbo`, `sd35_medium`, `hunyuan_dit`, `newbie_image`, `hunyuan_video`, `hunyuan_video_15`, `ltx_video_23`, `ltx_video_25`, `kandinsky_5`, `kandinsky_6`, `animatediff_sdxl`).
   - **Auto-disabled, unlinked, and dimmed in the UI** when `encoder_topology` is `single` (41 families, including `ideogram4`, `ideogram46`, `flux2_*`, `flux3_*`, `chroma*`, `krea2_*`, `z_image_*`, `moss_image_*`, `qwen_image_21*`, `qwen_image_edit`, `ernie_image*`, `anima*`).

4. **Slot 4: Tertiary Text Encoder (CLIP 3)**
   - **Active strictly when `encoder_topology` is `triple`** (3 families: `sd35_large`, `sd35_large_turbo`, `sd35_medium` — `CLIP-L` + `OpenCLIP-bigG` + `T5-XXL`).

5. **Slot 5: Spatial / Video VAE Manifold**
   - Active for all split models. Automatically auto-selects required 4-channel, 12-channel, 16-channel, 32-channel, 48-channel, 64-channel, or 128-channel manifolds.
   - **FLUX.2 / FLUX.3 / MOSS-Image / ERNIE-Image / Ideogram 4.0 Rule:** Uses `FLUX.2 VAE` (`32-ch / 128-ch packed`, FP32 recommended for MOSS-Image) with 2x2 patchified 128-channel / 16x spatial compression latents.
   - **Krea 2 Rule:** Uses `Qwen-Image / Wan 2.1 VAE (16-ch)` (`8x` compression) with native ComfyUI `Krea2` schedule (`shift = 1.15`, `sampling_patcher = None`).
   - **Qwen-Image 2.1 / Turbo Rule:** Auto-mounts `qwen_image_2.1_vae` (`64-ch / 16x`) with `ModelSamplingAuraFlow` (`sampling_patcher = "auraflow"`, shift `3.1` on base and `3.0` on turbo).
   - **Qwen-Image-Edit (Base / 2509 / 2511) Rule:** Auto-mounts `qwen_image_vae` (`16-ch / 8x`) and `Qwen2.5-VL 7B` (`qwen_2.5_vl_7b_fp8_scaled`) with `ModelSamplingAuraFlow` (`sampling_patcher = "auraflow"`, shift `3.0`)—strictly isolated from `qwen_image_2.1_vae` (`64-ch`) and `Qwen3-VL-8B`.
   - **Anima 5D Latent & Native Schedule Rule:** `anima` and `anima_turbo` allocate 5D Cosmos-style image latents (`latent_ndim = 5`, `[B, 16, 1, H/8, W/8]`) and use `sampling_patcher = None` (`shift = 3.0`, native ComfyUI Anima schedule — never patched with `ModelSamplingSD3` or `ModelSamplingAuraFlow`).
   - Monolithic checkpoints automatically bypass external VAE loaders unless explicitly toggled on by user override.

6. **Slot 6: Audio VAE / Vocoder (`AUDIO`)**
   - Active strictly for audio-visual architectures (`ltx_video_23`, `ltx_video_25`, `minimax_h3`, `kandinsky_6`). Routes LTX audio VAEs through `LTXVAudioVAELoader` and outputs `audio_vae` on pin 4.

<details class=ssg-docs-details>
<summary><strong>FlowMatch Shift Patcher Tiers (<code>sampling_patcher</code>)</strong></summary>

1. **`"auraflow"` (`1.0x` timestep multiplier — 9 families):** `sana`, `lumina2`, `auraflow`, `z_image_base`, `z_image_turbo`, `qwen_image_21`, `qwen_image_21_turbo`, `qwen_image_edit`, `newbie_image`.
2. **`"sd3"` (`1000.0x` timestep multiplier — 16 families):** `sd35_large`, `sd35_large_turbo`, `sd35_medium`, `wan_21_t2v`, `wan_21_i2v`, `wan_22`, `wan_22_ti2v_5b`, `hunyuan_video`, `hunyuan_video_15`, `cogvideox`, `mochi`, `minimax_h3`, `kandinsky_5`, `kandinsky_6`, `cosmos_7b`, `cosmos_14b`.
3. **`"flux"` (resolution-dependent Flux shift — 4 families):** `flux_dev`, `flux_schnell`, `flux_fast`, `flux_kontext`.
4. **`None` (native ComfyUI model schedule or non-FlowMatch — 35 families):** `sd15`, `sd2`, `sdxl_base`, `sdxl_turbo`, `sdxl_lightning`, `pony_v6`, `illustrious`, `illustrious_finetune`, `illustrious_pie`, `flux2_klein_4b`, `flux2_klein_9b`, `flux2_dev`, `flux3_klein`, `flux3_klein_distilled`, `chroma`, `chroma_turbo`, `krea2_raw`, `krea2_turbo`, `pixart`, `kolors`, `moss_image_base`, `moss_image_turbo`, `hunyuan_dit`, `ernie_image`, `ernie_image_turbo`, `anima`, `anima_turbo`, `ideogram4`, `ideogram46`, `ltx_video_1`, `ltx_video_2`, `ltx_video_23`, `ltx_video_25`, `animatediff_sd15`, `animatediff_sdxl`.

</details>

### Downstream Conditioning Bus (Lip Service Engine)

1. **Dual Conditioning (`conditioning_mode == "dual"` — 27 families):**
   - Active for: `sd15`, `sd2`, `sdxl_base`, `pony_v6`, `illustrious`, `illustrious_finetune`, `illustrious_pie`, `flux3_klein`, `chroma`, `krea2_raw`, `sd35_large`, `sd35_medium`, `sana`, `lumina2`, `pixart`, `auraflow`, `kolors`, `z_image_base`, `moss_image_base`, `qwen_image_21`, `qwen_image_edit`, `hunyuan_dit`, `ernie_image`, `anima`, `newbie_image`, `animatediff_sd15`, `animatediff_sdxl`.
   - Lip Service exposes and serializes both Positive and Negative conditioning blocks to the execution pipeline.

2. **Single Conditioning (`conditioning_mode == "single"` — 37 families):**
   - Active for: `sdxl_turbo`, `sdxl_lightning`, `flux_dev`, `flux_schnell`, `flux_fast`, `flux_kontext`, `flux2_klein_4b`, `flux2_klein_9b`, `flux2_dev`, `flux3_klein_distilled`, `chroma_turbo`, `krea2_turbo`, `sd35_large_turbo`, `z_image_turbo`, `moss_image_turbo`, `qwen_image_21_turbo`, `ernie_image_turbo`, `anima_turbo`, `ideogram4`, `ideogram46`, `wan_21_t2v`, `wan_21_i2v`, `wan_22`, `wan_22_ti2v_5b`, `hunyuan_video`, `hunyuan_video_15`, `ltx_video_1`, `ltx_video_2`, `ltx_video_23`, `ltx_video_25`, `cogvideox`, `mochi`, `minimax_h3`, `kandinsky_5`, `kandinsky_6`, `cosmos_7b`, `cosmos_14b`.
   - Lip Service automatically collapses the negative input slot, hides negative prompt widgets in the UI (unless Hold My Beer activates NAG on that bus lane), and routes positive conditioning directly to the sampler.

### Copycat 4-Category Routing & ControlNet-Union Priority

1. **Copycat Routing (`copycat_group` / `copycat_mode`):**
   - **Category 1 (`G1: ipadapter` — 17 families):** `sd15`, `sd2`, `sdxl_base`, `sdxl_turbo`, `sdxl_lightning`, `pony_v6`, `illustrious`, `illustrious_finetune`, `illustrious_pie`, `flux_dev`, `flux_schnell`, `flux_fast`, `chroma`, `chroma_turbo`, `kolors`, `animatediff_sd15`, `animatediff_sdxl` — patches `MODEL` cross-attention layers using CLIP-Vision + IP-Adapter weights (`ComfyUI_IPAdapter_plus`).
   - **Category 2 (`G2: native_dit_ref` — 11 families):** `flux2_klein_4b`, `flux2_klein_9b`, `flux2_dev`, `flux3_klein`, `flux3_klein_distilled`, `flux_kontext`, `qwen_image_21`, `qwen_image_21_turbo`, `qwen_image_edit`, `moss_image_base`, `moss_image_turbo` — encodes reference images via the linked `VAE` and attaches native `ReferenceLatent` conditioning to `positive` for full subject/scene editing (`reference_latents_method = "index_timestep_zero"` stamped on `qwen_image_edit` and multi-reference edit conditioning).
   - **Category 3 (`G3: experimental_dit_ref` — 2 families):** `krea2_raw`, `krea2_turbo` — Experimental / Style-Ref DiT routing through the VAE `ReferenceLatent` path via Krea 2's `Qwen3-VL-4B` vision-language encoder for best-effort lighting, color palette, and style transfer (preserves Mode A `BOX 1–6` regional scoping; not trained for 1:1 subject/face extraction).
   - **Category 4 (`G4: bypass` — 34 families):** `z_image_base`, `z_image_turbo`, `sd35_large`, `sd35_large_turbo`, `sd35_medium`, `sana`, `lumina2`, `pixart`, `auraflow`, `hunyuan_dit`, `ernie_image`, `ernie_image_turbo`, `anima`, `anima_turbo`, `ideogram4`, `ideogram46`, `newbie_image`, and all non-AnimateDiff video models — Auto-Bypass passing `MODEL` and `positive` through untouched so text-only and incompatible architectures never error or degrade.

2. **ControlNet-Union Priority (`controlnet_spec`):**
   - Whenever a ControlNet-Union checkpoint exists for the active architecture (`sdxl_base`, `sdxl_lightning`, `pony_v6`, `illustrious`, `illustrious_finetune`, `illustrious_pie`, `flux_dev`, `flux_fast`, `chroma`, `chroma_turbo`, `z_image_base`, `z_image_turbo`, `qwen_image_21`, `qwen_image_21_turbo`), **Puppeteer** prioritizes and recommends the Union checkpoint over separate discrete Pose/Canny/Depth/Tile files.
   - `flux_schnell` retains a passive repo link only because `InstantX/FLUX.1-schnell-Controlnet-Union` returned HTTP 401 on Hugging Face.

3. **Verified ControlNet Auto-Download Registry (`recommended_downloads` — Puppeteer `POST /ssg/puppeteer/download_controlnet`):**
   - All direct `.safetensors` URLs and sizes below were verified via Hugging Face API / HTTP `HEAD` (`200 OK`) and are allowlisted by `download_id` inside `data/core/ssg_model_matrix.py`:
   - **SD 1.5 (`sd15`)** — **ID:** `sd15_openpose` / `sd15_depth` / `sd15_canny` / `sd15_lineart` / `sd15_tile` · **File:** `control_v11*_sd15_*_fp16.safetensors` · **Kind:** Discrete · **Size:** ~723 MB ea. · **Repo:** `comfyanonymous/ControlNet-v1-1_fp16_safetensors`
   - **SD 2.0 / 2.1 (`sd2`)** — **ID:** `sd21_openpose` / `sd21_depth` / `sd21_canny` · **File:** `control_v11p_sd21_{openposev2,depth,canny}.safetensors` · **Kind:** Discrete · **Size:** ~728 MB ea. · **Repo:** `thibaud/controlnet-sd21`
   - **SDXL / Pony / Illustrious (`sdxl_base`, `sdxl_lightning`, `pony_v6`, `illustrious*`)** — **ID:** `sdxl_union_promax` · **File:** `controlnet-union-sdxl-1.0-promax.safetensors` · **Kind:** Union · **Size:** ~2.51 GB · **Repo:** `xinsir/controlnet-union-sdxl-1.0`
   - **SDXL Discrete (incl. `sdxl_turbo`)** — **ID:** `sdxl_openpose` / `sdxl_depth_fp16` / `sdxl_canny_fp16` · **File:** `OpenPoseXL2.safetensors` (~5.00 GB), `controlnet-{depth,canny}-sdxl-1.0-fp16.safetensors` · **Kind:** Discrete · **Size:** ~2.50–5.00 GB · **Repo:** `thibaud/controlnet-openpose-sdxl-1.0`, `diffusers/controlnet-{depth,canny}-sdxl-1.0`
   - **Flux.1 / Chroma (`flux_dev`, `flux_fast`, `chroma`, `chroma_turbo`)** — **ID:** `flux1_union_instantx` / `flux1_union_pro2` · **File:** `flux-dev-controlnet-union.safetensors` (~6.60 GB), `flux-dev-controlnet-union-pro-2.0.safetensors` (~4.28 GB) · **Kind:** Union · **Size:** ~4.28–6.60 GB · **Repo:** `InstantX/FLUX.1-dev-Controlnet-Union`, `Shakker-Labs/FLUX.1-dev-ControlNet-Union-Pro-2.0`
   - **Flux.1 / Chroma Discrete** — **ID:** `flux1_depth_v3` / `flux1_canny_v3` · **File:** `flux-{depth,canny}-controlnet-v3.safetensors` · **Kind:** Discrete · **Size:** ~1.49 GB ea. · **Repo:** `XLabs-AI/flux-controlnet-{depth,canny}-v3`
   - **SD 3.5 Large / Turbo (`sd35_large`, `sd35_large_turbo`)** — **ID:** `sd35_large_depth` / `sd35_large_canny` / `sd35_large_blur` · **File:** `sd3.5_large_controlnet_{depth,canny,blur}.safetensors` · **Kind:** Discrete · **Size:** ~8.65 GB ea. · **Repo:** `Comfy-Org/stable-diffusion-3.5-controlnets`
   - **Qwen-Image 2.1 / Turbo (`qwen_image_21`, `qwen_image_21_turbo`)** — **ID:** `qwen21_union_fun` · **File:** `Qwen-Image-2.1-Fun-Controlnet-Union.safetensors` · **Kind:** Union · **Size:** ~7.55 GB · **Repo:** `alibaba-pai/Qwen-Image-2.1-Fun-Controlnet-Union`
   - **Z-Image Base (`z_image_base`)** — **ID:** `z_image_union_21_lite` / `z_image_union_21` · **File:** `Z-Image-Fun-Controlnet-Union-2.1{-lite,}.safetensors` · **Kind:** Union · **Size:** ~2.02 / ~6.71 GB · **Repo:** `alibaba-pai/Z-Image-Fun-Controlnet-Union-2.1`
   - **Z-Image Turbo (`z_image_turbo`)** — **ID:** `z_image_turbo_union_21_lite` · **File:** `Z-Image-Turbo-Fun-Controlnet-Union-2.1-lite-2602-8steps.safetensors` · **Kind:** Union · **Size:** ~2.02 GB · **Repo:** `alibaba-pai/Z-Image-Turbo-Fun-Controlnet-Union-2.1`
   - **HunyuanDiT (`hunyuan_dit`)** — **ID:** `hydit_pose` / `hydit_canny` / `hydit_depth` · **File:** `hunyuan-dit-v1.2-controlnet-{pose,canny,depth}.safetensors` · **Kind:** Discrete · **Size:** ~2.98 GB ea. · **Repo:** `Tencent-Hunyuan/HunyuanDiT-v1.2-ControlNet-Diffusers-{Pose,Canny,Depth}`
   - **Anima / Turbo (`anima`, `anima_turbo`)** — **ID:** `anima_lllite_pose` / `anima_lllite_depth` / `anima_lllite_lineart` / `anima_lllite_scribble` · **File:** `anima-lllite-{pose,depth,lineart,scribble}-1.safetensors` · **Kind:** Discrete · **Size:** ~7.8–23 MB · **Repo:** `kohya-ss/Anima-LLLite`
   - **Passive / Unverified (no download button):** `flux_schnell` (`InstantX/FLUX.1-schnell-Controlnet-Union` returned HTTP 401), `sd35_medium` (InstantX SD3 repos target SD 3.0 Medium; no verified SD 3.5 Medium ControlNet on HF), and legacy HTTP 401 repos (`Alibaba-Qwen/Qwen-Image-*`, `Alibaba-Tongyi/Z-Image-*`, `Tencent-Hunyuan/HunyuanDiT-ControlNet-*`, `XLabs-AI/flux-controlnet-depth`).

### SSG LoRA Toolbox Arbitration Rules

1. **Cross-Architecture Isolation:**
   - Enforce strict blocking when a LoRA target family tag (`target_lora_key`) mismatches the active checkpoint family.
   - `flux2_klein`, `flux2`, and `flux3_klein` LoRAs are isolated from `flux` (Flux.1 / Chroma) pipelines.
   - `z_image`, `moss_image`, `ernie_image`, `anima`, `ideogram4`, `newbie_image`, and `qwen_image` LoRAs are strictly isolated from standard SDXL/Flux loader paths.

2. **Video Model Motion vs. Appearance Decoupling:**
   - Detect video model profiles via `target_lora_key` (`wan`, `hunyuan_video`, `ltxv`, `cogvideox`, `mochi`, `cosmos`, `minimax_h3`, `kandinsky5`, `kandinsky6`, `animatediff`).
   - LTX models (`ltxv`) expose 6-column multi-modal layer sliders (`VID`, `CLIP`, `V2A`, `AUD`, `A2V`, `OTH`) by default, with a `force_single_strength` toggle in the modal to collapse back to `STR` + `CLIP`.

---

<p align="center"><span style="color:#DC2626">?░% ░i? %e░ ?░%t░% ░%s %?░e!</span></p>
