# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/brb_engines/sweep_review_video.py
# Status: Optional Matrix Sweep Review MP4 Generator (Pillow + system ffmpeg, gated by big_red_button_state.json).
# ==========================================================================

import os
import shutil
import subprocess
import tempfile

def _parse_optional_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        clean = value.strip().lower()
        if clean in ("1", "true", "yes", "on", "y"):
            return True
        if clean in ("0", "false", "no", "off", "n", ""):
            return False
    return bool(value)


SWEEP_REVIEW_FILENAME = "_sweep_review.mp4"
CANVAS_W = 1280
CANVAS_H = 720
BAR_HEIGHT = 44
BAR_DIVIDER_HEIGHT = 2
FRAME_PADDING = 6
FRAME_HOLD_SECONDS = 1.5
VIDEO_FPS = 10
FFMPEG_TIMEOUT_SECONDS = 300

BG_COLOR = (16, 18, 22)
BAR_COLOR = (10, 12, 16)
BAR_DIVIDER_COLOR = (0, 225, 255)
TEXT_COLOR = (238, 242, 248)

_FONT_CANDIDATES = (
    r"C:\Windows\Fonts\consolab.ttf",
    r"C:\Windows\Fonts\consola.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    "DejaVuSans-Bold.ttf",
    "DejaVuSans.ttf",
)


def is_sweep_review_video_enabled(state) -> bool:
    """Return True only when matrix_sweep_review_video is explicitly enabled in state."""
    if not isinstance(state, dict):
        return False
    raw_val = state.get("matrix_sweep_review_video", False)
    if raw_val is None:
        return False
    return _parse_optional_bool(raw_val)


def _load_label_font(image_font_mod, size: int):
    for candidate in _FONT_CANDIDATES:
        try:
            return image_font_mod.truetype(candidate, size)
        except Exception:
            continue
    return image_font_mod.load_default()


def _fit_label_font(draw, image_font_mod, text: str, max_width: int):
    for size in (20, 18, 16, 14, 12):
        font = _load_label_font(image_font_mod, size)
        try:
            bbox = draw.textbbox((0, 0), text, font=font)
            text_w = bbox[2] - bbox[0]
        except Exception:
            text_w = len(text) * (size * 0.6)
        if text_w <= max_width:
            return font
    return _load_label_font(image_font_mod, 12)


def _compose_review_frame(img_path: str, index: int, total: int):
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    with Image.open(img_path) as raw_im:
        upright = ImageOps.exif_transpose(raw_im)
        if upright.mode in ("RGBA", "LA") or (upright.mode == "P" and "transparency" in upright.info):
            rgba = upright.convert("RGBA")
            rgb_src = Image.new("RGB", rgba.size, BG_COLOR)
            rgb_src.paste(rgba, mask=rgba.split()[-1])
        else:
            rgb_src = upright.convert("RGB")
        orig_w, orig_h = rgb_src.size

    canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), BG_COLOR)
    draw = ImageDraw.Draw(canvas)

    # Sharp top label bar
    draw.rectangle([0, 0, CANVAS_W, BAR_HEIGHT], fill=BAR_COLOR)
    draw.rectangle(
        [0, BAR_HEIGHT - BAR_DIVIDER_HEIGHT, CANVAS_W, BAR_HEIGHT],
        fill=BAR_DIVIDER_COLOR,
    )

    filename = os.path.basename(img_path)
    total_width = max(2, len(str(total)))
    label = f"[{index:0{total_width}d}/{total:0{total_width}d}] {filename} \u2014 {orig_w}x{orig_h}"
    font = _fit_label_font(draw, ImageFont, label, CANVAS_W - 24)
    try:
        bbox = draw.textbbox((0, 0), label, font=font)
        text_h = bbox[3] - bbox[1]
        text_y = max(2, (BAR_HEIGHT - BAR_DIVIDER_HEIGHT - text_h) // 2 - bbox[1])
    except Exception:
        text_y = 11
    draw.text((12, text_y), label, fill=TEXT_COLOR, font=font)

    # Uncropped letterbox/pillarbox placement in remaining canvas area
    avail_x0 = FRAME_PADDING
    avail_y0 = BAR_HEIGHT + FRAME_PADDING
    avail_w = CANVAS_W - (FRAME_PADDING * 2)
    avail_h = CANVAS_H - BAR_HEIGHT - (FRAME_PADDING * 2)
    if orig_w > 0 and orig_h > 0 and avail_w > 0 and avail_h > 0:
        scale = min(avail_w / float(orig_w), avail_h / float(orig_h))
        fit_w = max(1, min(avail_w, int(round(orig_w * scale))))
        fit_h = max(1, min(avail_h, int(round(orig_h * scale))))
        resampling = getattr(Image, "Resampling", Image).LANCZOS
        resized = rgb_src.resize((fit_w, fit_h), resampling)
        paste_x = avail_x0 + (avail_w - fit_w) // 2
        paste_y = avail_y0 + (avail_h - fit_h) // 2
        canvas.paste(resized, (paste_x, paste_y))

    return canvas


def _list_sweep_pngs(sweep_dir: str) -> list[str]:
    entries = []
    for name in sorted(os.listdir(sweep_dir)):
        if not name.lower().endswith(".png"):
            continue
        full_path = os.path.join(sweep_dir, name)
        if os.path.isfile(full_path):
            entries.append(full_path)
    return entries


def _escape_concat_path(path: str) -> str:
    return path.replace("\\", "/").replace("'", "'\\''")


def build_sweep_review_video(
    sweep_dir: str,
    hold_seconds: float = FRAME_HOLD_SECONDS,
    output_filename: str = SWEEP_REVIEW_FILENAME,
):
    """
    Build _sweep_review.mp4 inside sweep_dir from all generated .png files.
    Never raises and never modifies or copies files outside sweep_dir.
    Returns the output MP4 path on success, or None if skipped/failed.
    """
    if not sweep_dir or not os.path.isdir(sweep_dir):
        print(f"[The Big Red Button] Sweep review video skipped: invalid directory '{sweep_dir}'.")
        return None

    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        print("[The Big Red Button] Sweep review video skipped: ffmpeg not found on PATH.")
        return None

    try:
        png_paths = _list_sweep_pngs(sweep_dir)
    except Exception as e:
        print(f"[The Big Red Button] Sweep review video skipped: failed scanning '{sweep_dir}' ({e}).")
        return None

    if not png_paths:
        print(f"[The Big Red Button] Sweep review video skipped: no .png files found in '{sweep_dir}'.")
        return None

    try:
        import PIL  # noqa: F401
    except Exception as e:
        print(f"[The Big Red Button] Sweep review video skipped: Pillow unavailable ({e}).")
        return None

    safe_hold = max(0.25, float(hold_seconds or FRAME_HOLD_SECONDS))
    out_mp4_path = os.path.join(sweep_dir, output_filename)
    tmp_mp4_path = f"{out_mp4_path}.tmp"

    try:
        with tempfile.TemporaryDirectory(prefix="ssg_sweep_review_") as tmp_dir:
            frame_paths = []
            total = len(png_paths)
            for idx, img_path in enumerate(png_paths, start=1):
                frame = _compose_review_frame(img_path, idx, total)
                frame_path = os.path.join(tmp_dir, f"frame_{idx:04d}.png")
                frame.save(frame_path, format="PNG", optimize=False)
                frame_paths.append(frame_path)

            concat_path = os.path.join(tmp_dir, "concat.txt")
            concat_lines = []
            for fp in frame_paths:
                concat_lines.append(f"file '{_escape_concat_path(fp)}'")
                concat_lines.append(f"duration {safe_hold:.3f}")
            # Concat demuxer requires repeating the final file entry so it holds its duration.
            concat_lines.append(f"file '{_escape_concat_path(frame_paths[-1])}'")
            with open(concat_path, "w", encoding="utf-8") as f:
                f.write("\n".join(concat_lines) + "\n")

            cmd = [
                ffmpeg_bin,
                "-y",
                "-hide_banner",
                "-loglevel", "error",
                "-f", "concat",
                "-safe", "0",
                "-i", concat_path,
                "-vf", f"fps={VIDEO_FPS}",
                "-t", f"{total * safe_hold:.3f}",
                "-c:v", "libx264",
                "-tune", "stillimage",
                "-pix_fmt", "yuv420p",
                "-crf", "24",
                "-movflags", "+faststart",
                "-f", "mp4",
                tmp_mp4_path,
            ]
            run_kwargs = {
                "capture_output": True,
                "text": True,
                "timeout": FFMPEG_TIMEOUT_SECONDS,
            }
            if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW"):
                run_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

            proc = subprocess.run(cmd, **run_kwargs)
            if proc.returncode != 0:
                stderr_msg = " ".join((proc.stderr or "").split())[:400]
                print(
                    f"[The Big Red Button] Sweep review video failed (ffmpeg exit {proc.returncode}): "
                    f"{stderr_msg or 'unknown error'}"
                )
                return None

            if not os.path.isfile(tmp_mp4_path) or os.path.getsize(tmp_mp4_path) <= 0:
                print("[The Big Red Button] Sweep review video failed: ffmpeg produced an empty file.")
                return None

            os.replace(tmp_mp4_path, out_mp4_path)
            size_kb = os.path.getsize(out_mp4_path) / 1024.0
            print(
                f"[The Big Red Button] Sweep review video created: {out_mp4_path} "
                f"({total} images, {size_kb:.1f} KB)"
            )
            return out_mp4_path
    except subprocess.TimeoutExpired:
        print(
            f"[The Big Red Button] Sweep review video failed: ffmpeg timed out after "
            f"{FFMPEG_TIMEOUT_SECONDS}s."
        )
        return None
    except Exception as e:
        print(f"[The Big Red Button] Sweep review video failed: {e}")
        return None
    finally:
        if os.path.exists(tmp_mp4_path):
            try:
                os.remove(tmp_mp4_path)
            except Exception:
                pass

