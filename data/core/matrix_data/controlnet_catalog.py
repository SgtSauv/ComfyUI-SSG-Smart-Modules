# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: data/core/matrix_data/controlnet_catalog.py
# Status: Verified ControlNet Download Catalog Constants for SSG Model Matrix.
# ==========================================================================

from typing import Dict, Any, Tuple


# Verified direct Hugging Face .safetensors ControlNet downloads (HTTP 200 & Content-Length checked)
_CN_DL_SD15: Tuple[Dict[str, Any], ...] = (
    {
        "id": "sd15_openpose",
        "label": "OpenPose",
        "filename": "control_v11p_sd15_openpose_fp16.safetensors",
        "url": "https://huggingface.co/comfyanonymous/ControlNet-v1-1_fp16_safetensors/resolve/main/control_v11p_sd15_openpose_fp16.safetensors",
        "size_label": "~723 MB",
        "kind": "discrete",
        "note": "ControlNet v1.1 OpenPose (FP16 safetensors repackage for ComfyUI).",
    },
    {
        "id": "sd15_depth",
        "label": "Depth",
        "filename": "control_v11f1p_sd15_depth_fp16.safetensors",
        "url": "https://huggingface.co/comfyanonymous/ControlNet-v1-1_fp16_safetensors/resolve/main/control_v11f1p_sd15_depth_fp16.safetensors",
        "size_label": "~723 MB",
        "kind": "discrete",
        "note": "ControlNet v1.1 Depth (FP16 safetensors repackage for ComfyUI).",
    },
    {
        "id": "sd15_canny",
        "label": "Canny",
        "filename": "control_v11p_sd15_canny_fp16.safetensors",
        "url": "https://huggingface.co/comfyanonymous/ControlNet-v1-1_fp16_safetensors/resolve/main/control_v11p_sd15_canny_fp16.safetensors",
        "size_label": "~723 MB",
        "kind": "discrete",
        "note": "ControlNet v1.1 Canny (FP16 safetensors repackage for ComfyUI).",
    },
    {
        "id": "sd15_lineart",
        "label": "LineArt",
        "filename": "control_v11p_sd15_lineart_fp16.safetensors",
        "url": "https://huggingface.co/comfyanonymous/ControlNet-v1-1_fp16_safetensors/resolve/main/control_v11p_sd15_lineart_fp16.safetensors",
        "size_label": "~723 MB",
        "kind": "discrete",
        "note": "ControlNet v1.1 LineArt (FP16 safetensors repackage for ComfyUI).",
    },
    {
        "id": "sd15_tile",
        "label": "Tile",
        "filename": "control_v11f1e_sd15_tile_fp16.safetensors",
        "url": "https://huggingface.co/comfyanonymous/ControlNet-v1-1_fp16_safetensors/resolve/main/control_v11f1e_sd15_tile_fp16.safetensors",
        "size_label": "~723 MB",
        "kind": "discrete",
        "note": "ControlNet v1.1 Tile (FP16 safetensors repackage for ComfyUI).",
    },
)

_CN_DL_SD21: Tuple[Dict[str, Any], ...] = (
    {
        "id": "sd21_openpose",
        "label": "OpenPose v2",
        "filename": "control_v11p_sd21_openposev2.safetensors",
        "url": "https://huggingface.co/thibaud/controlnet-sd21/resolve/main/control_v11p_sd21_openposev2.safetensors",
        "size_label": "~728 MB",
        "kind": "discrete",
        "note": "SD 2.1 OpenPose v2 ControlNet.",
    },
    {
        "id": "sd21_depth",
        "label": "Depth",
        "filename": "control_v11p_sd21_depth.safetensors",
        "url": "https://huggingface.co/thibaud/controlnet-sd21/resolve/main/control_v11p_sd21_depth.safetensors",
        "size_label": "~728 MB",
        "kind": "discrete",
        "note": "SD 2.1 Depth ControlNet.",
    },
    {
        "id": "sd21_canny",
        "label": "Canny",
        "filename": "control_v11p_sd21_canny.safetensors",
        "url": "https://huggingface.co/thibaud/controlnet-sd21/resolve/main/control_v11p_sd21_canny.safetensors",
        "size_label": "~728 MB",
        "kind": "discrete",
        "note": "SD 2.1 Canny ControlNet.",
    },
)

_CN_DL_SDXL_DISCRETE: Tuple[Dict[str, Any], ...] = (
    {
        "id": "sdxl_openpose",
        "label": "OpenPose",
        "filename": "OpenPoseXL2.safetensors",
        "url": "https://huggingface.co/thibaud/controlnet-openpose-sdxl-1.0/resolve/main/OpenPoseXL2.safetensors",
        "size_label": "~5.00 GB",
        "kind": "discrete",
        "note": "Full SDXL OpenPoseXL2 checkpoint (discrete).",
    },
    {
        "id": "sdxl_depth_fp16",
        "label": "Depth (FP16)",
        "filename": "controlnet-depth-sdxl-1.0-fp16.safetensors",
        "url": "https://huggingface.co/diffusers/controlnet-depth-sdxl-1.0/resolve/main/diffusion_pytorch_model.fp16.safetensors",
        "size_label": "~2.50 GB",
        "kind": "discrete",
        "note": "Official Diffusers SDXL Depth ControlNet (FP16).",
    },
    {
        "id": "sdxl_canny_fp16",
        "label": "Canny (FP16)",
        "filename": "controlnet-canny-sdxl-1.0-fp16.safetensors",
        "url": "https://huggingface.co/diffusers/controlnet-canny-sdxl-1.0/resolve/main/diffusion_pytorch_model.fp16.safetensors",
        "size_label": "~2.50 GB",
        "kind": "discrete",
        "note": "Official Diffusers SDXL Canny ControlNet (FP16).",
    },
)

_CN_DL_SDXL_UNION: Tuple[Dict[str, Any], ...] = (
    {
        "id": "sdxl_union_promax",
        "label": "Union ProMax",
        "filename": "controlnet-union-sdxl-1.0-promax.safetensors",
        "url": "https://huggingface.co/xinsir/controlnet-union-sdxl-1.0/resolve/main/diffusion_pytorch_model_promax.safetensors",
        "size_label": "~2.51 GB",
        "kind": "union",
        "note": "Xinsir ControlNet-Union SDXL ProMax (Pose, Canny, Depth, LineArt, SoftEdge, Tile).",
    },
) + _CN_DL_SDXL_DISCRETE

_CN_DL_FLUX1: Tuple[Dict[str, Any], ...] = (
    {
        "id": "flux1_union_instantx",
        "label": "Union (InstantX)",
        "filename": "flux-dev-controlnet-union.safetensors",
        "url": "https://huggingface.co/InstantX/FLUX.1-dev-Controlnet-Union/resolve/main/diffusion_pytorch_model.safetensors",
        "size_label": "~6.60 GB",
        "kind": "union",
        "note": "InstantX FLUX.1-dev ControlNet-Union (Pose, Canny, Depth, Tile).",
    },
    {
        "id": "flux1_union_pro2",
        "label": "Union Pro 2.0",
        "filename": "flux-dev-controlnet-union-pro-2.0.safetensors",
        "url": "https://huggingface.co/Shakker-Labs/FLUX.1-dev-ControlNet-Union-Pro-2.0/resolve/main/diffusion_pytorch_model.safetensors",
        "size_label": "~4.28 GB",
        "kind": "union",
        "note": "Shakker-Labs FLUX.1-dev ControlNet-Union Pro 2.0 (smaller & newer).",
    },
    {
        "id": "flux1_depth_v3",
        "label": "Depth v3",
        "filename": "flux-depth-controlnet-v3.safetensors",
        "url": "https://huggingface.co/XLabs-AI/flux-controlnet-depth-v3/resolve/main/flux-depth-controlnet-v3.safetensors",
        "size_label": "~1.49 GB",
        "kind": "discrete",
        "note": "XLabs-AI FLUX.1-dev Depth ControlNet v3.",
    },
    {
        "id": "flux1_canny_v3",
        "label": "Canny v3",
        "filename": "flux-canny-controlnet-v3.safetensors",
        "url": "https://huggingface.co/XLabs-AI/flux-controlnet-canny-v3/resolve/main/flux-canny-controlnet-v3.safetensors",
        "size_label": "~1.49 GB",
        "kind": "discrete",
        "note": "XLabs-AI FLUX.1-dev Canny ControlNet v3.",
    },
)

_CN_DL_SD35_LARGE: Tuple[Dict[str, Any], ...] = (
    {
        "id": "sd35_large_depth",
        "label": "Depth",
        "filename": "sd3.5_large_controlnet_depth.safetensors",
        "url": "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-controlnets/resolve/main/split_files/controlnet/sd3.5_large_controlnet_depth.safetensors",
        "size_label": "~8.65 GB",
        "kind": "discrete",
        "note": "Official Stability AI SD 3.5 Large Depth ControlNet (Comfy-Org repackage).",
    },
    {
        "id": "sd35_large_canny",
        "label": "Canny",
        "filename": "sd3.5_large_controlnet_canny.safetensors",
        "url": "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-controlnets/resolve/main/split_files/controlnet/sd3.5_large_controlnet_canny.safetensors",
        "size_label": "~8.65 GB",
        "kind": "discrete",
        "note": "Official Stability AI SD 3.5 Large Canny ControlNet (Comfy-Org repackage).",
    },
    {
        "id": "sd35_large_blur",
        "label": "Blur / Tile",
        "filename": "sd3.5_large_controlnet_blur.safetensors",
        "url": "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-controlnets/resolve/main/split_files/controlnet/sd3.5_large_controlnet_blur.safetensors",
        "size_label": "~8.65 GB",
        "kind": "discrete",
        "note": "Official Stability AI SD 3.5 Large Blur ControlNet (Comfy-Org repackage).",
    },
)

_CN_DL_QWEN_IMAGE_21: Tuple[Dict[str, Any], ...] = (
    {
        "id": "qwen21_union_fun",
        "label": "Union 2.1",
        "filename": "Qwen-Image-2.1-Fun-Controlnet-Union.safetensors",
        "url": "https://huggingface.co/alibaba-pai/Qwen-Image-2.1-Fun-Controlnet-Union/resolve/main/Qwen-Image-2.1-Fun-Controlnet-Union.safetensors",
        "size_label": "~7.55 GB",
        "kind": "union",
        "note": "Alibaba-PAI Qwen-Image 2.1 Fun ControlNet-Union (8 control types + inpaint).",
    },
)

_CN_DL_Z_IMAGE: Tuple[Dict[str, Any], ...] = (
    {
        "id": "z_image_union_21_lite",
        "label": "Union 2.1 Lite",
        "filename": "Z-Image-Fun-Controlnet-Union-2.1-lite.safetensors",
        "url": "https://huggingface.co/alibaba-pai/Z-Image-Fun-Controlnet-Union-2.1/resolve/main/Z-Image-Fun-Controlnet-Union-2.1-lite.safetensors",
        "size_label": "~2.02 GB",
        "kind": "union",
        "note": "Alibaba-PAI Z-Image Fun ControlNet-Union 2.1 Lite (Canny, Depth, Pose, MLSD, Scribble, HED, Gray).",
    },
    {
        "id": "z_image_union_21",
        "label": "Union 2.1 Full",
        "filename": "Z-Image-Fun-Controlnet-Union-2.1.safetensors",
        "url": "https://huggingface.co/alibaba-pai/Z-Image-Fun-Controlnet-Union-2.1/resolve/main/Z-Image-Fun-Controlnet-Union-2.1.safetensors",
        "size_label": "~6.71 GB",
        "kind": "union",
        "note": "Alibaba-PAI Z-Image Fun ControlNet-Union 2.1 Full (15 blocks + 2 refiner blocks).",
    },
)

_CN_DL_Z_IMAGE_TURBO: Tuple[Dict[str, Any], ...] = (
    {
        "id": "z_image_turbo_union_21_lite",
        "label": "Union 2.1 Lite",
        "filename": "Z-Image-Turbo-Fun-Controlnet-Union-2.1-lite-2602-8steps.safetensors",
        "url": "https://huggingface.co/alibaba-pai/Z-Image-Turbo-Fun-Controlnet-Union-2.1/resolve/main/Z-Image-Turbo-Fun-Controlnet-Union-2.1-lite-2602-8steps.safetensors",
        "size_label": "~2.02 GB",
        "kind": "union",
        "note": "Alibaba-PAI Z-Image Turbo Fun ControlNet-Union 2.1 Lite (8-step distilled).",
    },
)

_CN_DL_HUNYUAN_DIT: Tuple[Dict[str, Any], ...] = (
    {
        "id": "hydit_pose",
        "label": "OpenPose",
        "filename": "hunyuan-dit-v1.2-controlnet-pose.safetensors",
        "url": "https://huggingface.co/Tencent-Hunyuan/HunyuanDiT-v1.2-ControlNet-Diffusers-Pose/resolve/main/diffusion_pytorch_model.safetensors",
        "size_label": "~2.98 GB",
        "kind": "discrete",
        "note": "Tencent HunyuanDiT v1.2 Pose ControlNet.",
    },
    {
        "id": "hydit_canny",
        "label": "Canny",
        "filename": "hunyuan-dit-v1.2-controlnet-canny.safetensors",
        "url": "https://huggingface.co/Tencent-Hunyuan/HunyuanDiT-v1.2-ControlNet-Diffusers-Canny/resolve/main/diffusion_pytorch_model.safetensors",
        "size_label": "~2.98 GB",
        "kind": "discrete",
        "note": "Tencent HunyuanDiT v1.2 Canny ControlNet.",
    },
    {
        "id": "hydit_depth",
        "label": "Depth",
        "filename": "hunyuan-dit-v1.2-controlnet-depth.safetensors",
        "url": "https://huggingface.co/Tencent-Hunyuan/HunyuanDiT-v1.2-ControlNet-Diffusers-Depth/resolve/main/diffusion_pytorch_model.safetensors",
        "size_label": "~2.98 GB",
        "kind": "discrete",
        "note": "Tencent HunyuanDiT v1.2 Depth ControlNet.",
    },
)

_CN_DL_ANIMA_LLLITE: Tuple[Dict[str, Any], ...] = (
    {
        "id": "anima_lllite_pose",
        "label": "Pose LLLite",
        "filename": "anima-lllite-pose-1.safetensors",
        "url": "https://huggingface.co/kohya-ss/Anima-LLLite/resolve/main/anima-lllite-pose-1.safetensors",
        "size_label": "~23 MB",
        "kind": "discrete",
        "note": "kohya-ss Anima ControlNet-LLLite Pose adapter (end_percent ~0.45).",
    },
    {
        "id": "anima_lllite_depth",
        "label": "Depth LLLite",
        "filename": "anima-lllite-depth-1.safetensors",
        "url": "https://huggingface.co/kohya-ss/Anima-LLLite/resolve/main/anima-lllite-depth-1.safetensors",
        "size_label": "~7.9 MB",
        "kind": "discrete",
        "note": "kohya-ss Anima ControlNet-LLLite Depth adapter (end_percent ~0.45).",
    },
    {
        "id": "anima_lllite_lineart",
        "label": "LineArt LLLite",
        "filename": "anima-lllite-lineart-1.safetensors",
        "url": "https://huggingface.co/kohya-ss/Anima-LLLite/resolve/main/anima-lllite-lineart-1.safetensors",
        "size_label": "~7.8 MB",
        "kind": "discrete",
        "note": "kohya-ss Anima ControlNet-LLLite LineArt adapter (end_percent ~0.45).",
    },
    {
        "id": "anima_lllite_scribble",
        "label": "Scribble LLLite",
        "filename": "anima-lllite-scribble-1.safetensors",
        "url": "https://huggingface.co/kohya-ss/Anima-LLLite/resolve/main/anima-lllite-scribble-1.safetensors",
        "size_label": "~7.9 MB",
        "kind": "discrete",
        "note": "kohya-ss Anima ControlNet-LLLite Scribble adapter (end_percent ~0.45).",
    },
)
