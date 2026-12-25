# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/choreographer_engines/media_io.py
# Status: PyAV FPS Resampler, Two-Pass Smart Chunker, Synced WAV Audio Slicer, MP4 Cache Encoder/Decoder & Lossless Stitcher.
# ==========================================================================

import math
import os
import shutil
import subprocess
import tempfile
import wave
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch

from .state_and_grid import (
    av,
    cv2,
    snap_video_frame_count,
    torchaudio,
)


# ==============================================================================
# 1. PYAV FPS RESAMPLING, MOTION/CUT SCAN, SMART CHUNKER, AUDIO & MP4 I/O
# ==============================================================================

def _iter_resampled_video_frames(
    video_path: str,
    target_fps: float,
):
    """
    Zero-FFmpeg-CLI frame generator using PyAV (with cv2.VideoCapture fallback).
    Resamples input frames to target_fps in real-time wall-clock seconds so motion
    speed matches the target model's native FPS (e.g. 16 fps Wan, 24/25 fps LTX).
    Yields tuples: (out_index, timestamp_sec, rgb_uint8_hwc, meta_dict_on_first_frame).
    """
    fps_out = max(1.0, float(target_fps))
    step_sec = 1.0 / fps_out

    def _emit_resampled(raw_iter, meta: Dict[str, Any]):
        prev_t: Optional[float] = None
        prev_rgb: Optional[np.ndarray] = None
        out_idx = 0
        next_t = 0.0
        sent_meta = False

        for curr_t, curr_rgb in raw_iter:
            if prev_rgb is None:
                prev_t = curr_t
                prev_rgb = curr_rgb
                while next_t <= curr_t + 1e-6:
                    yield out_idx, next_t, curr_rgb, (meta if not sent_meta else None)
                    sent_meta = True
                    out_idx += 1
                    next_t = out_idx * step_sec
                continue

            while next_t <= curr_t + 1e-6:
                chosen = prev_rgb if abs(next_t - prev_t) <= abs(curr_t - next_t) else curr_rgb
                yield out_idx, next_t, chosen, (meta if not sent_meta else None)
                sent_meta = True
                out_idx += 1
                next_t = out_idx * step_sec

            prev_t = curr_t
            prev_rgb = curr_rgb

        if prev_rgb is not None and out_idx == 0:
            yield 0, 0.0, prev_rgb, (meta if not sent_meta else None)

    if av is not None:
        container = av.open(video_path)
        try:
            if not container.streams.video:
                raise RuntimeError(f"No video stream found in '{video_path}'")
            vstream = container.streams.video[0]
            try:
                vstream.thread_type = "AUTO"
            except Exception:
                pass
            src_fps = float(vstream.average_rate or vstream.guessed_rate or 30.0)
            if src_fps <= 0.0 or math.isnan(src_fps):
                src_fps = 30.0
            tb = float(vstream.time_base) if vstream.time_base else (1.0 / src_fps)
            meta = {
                "src_w": int(vstream.width or 0),
                "src_h": int(vstream.height or 0),
                "src_fps": src_fps,
                "has_audio": len(container.streams.audio) > 0,
                "decoder": "pyav",
            }

            def _pyav_raw():
                first_pts_sec: Optional[float] = None
                idx = 0
                for frame in container.decode(vstream):
                    rgb = frame.to_ndarray(format="rgb24")
                    if meta["src_w"] == 0 or meta["src_h"] == 0:
                        meta["src_h"], meta["src_w"] = rgb.shape[:2]
                    t_sec = float(frame.pts) * tb if frame.pts is not None else (idx / src_fps)
                    if first_pts_sec is None:
                        first_pts_sec = t_sec
                    rel_t = max(0.0, t_sec - first_pts_sec)
                    idx += 1
                    yield rel_t, rgb

            yield from _emit_resampled(_pyav_raw(), meta)
        finally:
            container.close()
        return

    if cv2 is None:
        raise RuntimeError("Neither PyAV (av) nor OpenCV (cv2) is available to decode video.")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video file '{video_path}'")
    try:
        src_fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if src_fps <= 0.0 or math.isnan(src_fps):
            src_fps = 30.0
        meta = {
            "src_w": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0),
            "src_h": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0),
            "src_fps": src_fps,
            "has_audio": False,
            "decoder": "opencv",
        }

        def _cv2_raw():
            idx = 0
            while True:
                ok, bgr = cap.read()
                if not ok or bgr is None:
                    break
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                if meta["src_w"] == 0 or meta["src_h"] == 0:
                    meta["src_h"], meta["src_w"] = rgb.shape[:2]
                yield idx / src_fps, rgb
                idx += 1

        yield from _emit_resampled(_cv2_raw(), meta)
    finally:
        cap.release()


def scan_video_temporal_curves(
    video_path: str,
    target_fps: float,
) -> Dict[str, Any]:
    """
    Step 1 (Pass 1): Streams frames at target_fps with zero heavy AI models in VRAM
    and computes hard scene cuts (histogram + L1 spike) and motion energy curves.
    """
    motion_energies: List[float] = []
    cut_scores: List[float] = []
    meta: Dict[str, Any] = {
        "src_w": 0, "src_h": 0, "src_fps": float(target_fps),
        "has_audio": False, "decoder": "unknown",
    }

    prev_small: Optional[np.ndarray] = None
    prev_hist: Optional[np.ndarray] = None
    total_frames = 0

    for idx, _t_sec, rgb, first_meta in _iter_resampled_video_frames(video_path, target_fps):
        if first_meta is not None:
            meta = dict(first_meta)
        total_frames = idx + 1

        if cv2 is not None:
            small_rgb = cv2.resize(rgb, (160, 90), interpolation=cv2.INTER_AREA)
            small_gray = cv2.cvtColor(small_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
            hist = np.concatenate([
                cv2.calcHist([small_rgb], [ch], None, [32], [0, 256]).flatten()
                for ch in range(3)
            ]).astype(np.float32)
        else:
            small_rgb = rgb[::max(1, rgb.shape[0] // 90), ::max(1, rgb.shape[1] // 160)]
            small_gray = small_rgb.mean(axis=-1).astype(np.float32)
            hist = np.histogram(small_gray, bins=32, range=(0, 256))[0].astype(np.float32)

        hist_sum = float(hist.sum())
        if hist_sum > 0.0:
            hist /= hist_sum

        if prev_small is None:
            motion_energies.append(0.0)
            cut_scores.append(0.0)
        else:
            l1_diff = float(np.mean(np.abs(small_gray - prev_small))) / 255.0
            hist_diff = 0.5 * float(np.sum(np.abs(hist - prev_hist)))
            score = 0.55 * hist_diff + 0.45 * l1_diff
            motion_energies.append(l1_diff)
            cut_scores.append(score)

        prev_small = small_gray
        prev_hist = hist

    hard_cut_indices: List[int] = []
    if len(cut_scores) > 2:
        arr = np.array(cut_scores[1:], dtype=np.float32)
        med = float(np.median(arr))
        mad = float(np.median(np.abs(arr - med))) + 1e-5
        adaptive_thresh = max(0.32, med + 5.0 * mad)
        for i in range(1, len(cut_scores)):
            if cut_scores[i] >= adaptive_thresh and motion_energies[i] >= 0.14:
                hard_cut_indices.append(i)

    return {
        "total_frames": total_frames,
        "target_fps": float(target_fps),
        "duration_sec": round(total_frames / max(1.0, float(target_fps)), 4),
        "src_w": int(meta["src_w"]),
        "src_h": int(meta["src_h"]),
        "src_fps": float(meta["src_fps"]),
        "has_audio": bool(meta["has_audio"]),
        "decoder": meta.get("decoder", "pyav"),
        "motion_energies": motion_energies,
        "cut_scores": cut_scores,
        "hard_cut_indices": hard_cut_indices,
    }


def solve_smart_chunks(
    total_frames: int,
    max_frames: int,
    frame_modulo_step: int = 4,
    frame_modulo_offset: int = 1,
    hard_cut_indices: Optional[List[int]] = None,
    motion_energies: Optional[List[float]] = None,
    split_mode: str = "smart",
    target_fps: float = 16.0,
) -> List[Dict[str, Any]]:
    """
    Step 2: Two-Pass Smart Split Solver.
    - Snaps max_frames to model modulo (4n+1 / 8n+1).
    - Splits at a hard scene cut before max_frames (snapped cleanly to valid modulo).
    - Otherwise inspects the last ~15-20% lookback window and splits on the
      lowest-motion pause frame (snapped to valid modulo) for blur-free anchors.
    """
    if total_frames <= 0:
        return []

    step = max(1, int(frame_modulo_step))
    off = max(0, int(frame_modulo_offset))
    snapped_max = snap_video_frame_count(max_frames, step, off)
    cuts = sorted(set(int(c) for c in (hard_cut_indices or []) if 0 < int(c) < total_frames))
    energies = list(motion_energies or [0.0] * total_frames)
    if len(energies) < total_frames:
        energies.extend([0.0] * (total_frames - len(energies)))

    mode = str(split_mode or "smart").strip().lower()
    min_chunk = min(snapped_max, snap_video_frame_count(max(off + step, int(round(snapped_max * 0.25))), step, off))

    chunks: List[Dict[str, Any]] = []
    cursor = 0
    chunk_idx = 1
    fps = max(1.0, float(target_fps))

    while cursor < total_frames:
        remaining = total_frames - cursor
        if remaining <= snapped_max:
            padded = 0
            out_frames = remaining
            if step > 1 and remaining >= 1 and ((remaining - off) % step != 0):
                next_valid = ((remaining - off) // step + 1) * step + off
                if next_valid <= snapped_max:
                    padded = next_valid - remaining
                    out_frames = next_valid
                else:
                    out_frames = snap_video_frame_count(remaining, step, off)
                    remaining = out_frames
            chunks.append({
                "index": chunk_idx,
                "src_start_frame": cursor,
                "src_end_frame": cursor + remaining,
                "frame_count": out_frames,
                "padded_frames": padded,
                "start_sec": round(cursor / fps, 4),
                "end_sec": round((cursor + out_frames) / fps, 4),
                "split_reason": "eof",
            })
            break

        reason = "fixed_modulo"
        chosen_len = snapped_max

        if mode != "fixed":
            cut_hit = next((c for c in cuts if cursor + min_chunk <= c <= cursor + snapped_max), None)
            if cut_hit is not None:
                chosen_len = min(snapped_max, snap_video_frame_count(cut_hit - cursor, step, off))
                reason = "hard_cut"
            else:
                win_start = max(min_chunk, int(round(snapped_max * 0.80)))
                if step <= 1:
                    candidates = list(range(win_start, snapped_max + 1))
                else:
                    k_lo = max(1, math.ceil((win_start - off) / float(step)))
                    k_hi = max(k_lo, (snapped_max - off) // step)
                    candidates = [k * step + off for k in range(k_lo, k_hi + 1) if (k * step + off) <= snapped_max]
                if not candidates:
                    candidates = [snapped_max]

                best_len = candidates[-1]
                best_score = float("inf")
                for cand in candidates:
                    b = cursor + cand
                    e_next = energies[b] if b < total_frames else 0.0
                    e_prev = energies[b - 1] if (b - 1) >= 0 else e_next
                    score = 0.65 * e_next + 0.35 * e_prev
                    if score < best_score:
                        best_score = score
                        best_len = cand
                chosen_len = best_len
                reason = "low_motion_pause"

        chosen_len = max(1, min(remaining, chosen_len))
        chunks.append({
            "index": chunk_idx,
            "src_start_frame": cursor,
            "src_end_frame": cursor + chosen_len,
            "frame_count": chosen_len,
            "padded_frames": 0,
            "start_sec": round(cursor / fps, 4),
            "end_sec": round((cursor + chosen_len) / fps, 4),
            "split_reason": reason,
        })
        cursor += chosen_len
        chunk_idx += 1

    return chunks


# ── Synced Audio Slicing (PyAV / torchaudio + Built-in wave) ──

def extract_source_audio_pcm(video_path: str) -> Tuple[Optional[np.ndarray], int]:
    """
    Extracts source audio into float32 numpy array shaped (C, S) in [-1.0, 1.0]
    and integer sample_rate using PyAV (or torchaudio fallback). Zero ffmpeg CLI.
    """
    if av is not None:
        container = None
        try:
            container = av.open(video_path)
            if container.streams.audio:
                astream = container.streams.audio[0]
                sr = int(astream.rate or 44100)
                layout = "mono" if int(getattr(astream, "channels", 2) or 2) == 1 else "stereo"
                resampler = av.AudioResampler(format="fltp", layout=layout, rate=sr)
                chunks: List[np.ndarray] = []
                for frame in container.decode(astream):
                    resampled = resampler.resample(frame)
                    if not isinstance(resampled, list):
                        resampled = [resampled] if resampled is not None else []
                    for rf in resampled:
                        arr = rf.to_ndarray()
                        if arr.ndim == 1:
                            arr = arr[np.newaxis, :]
                        chunks.append(arr.astype(np.float32, copy=False))
                if chunks:
                    pcm = np.concatenate(chunks, axis=1)
                    return np.clip(pcm, -1.0, 1.0), sr
        except Exception as e:
            print(f"[SSG Choreographer Warning] PyAV audio decode fallback: {e}")
        finally:
            if container is not None:
                try:
                    container.close()
                except Exception:
                    pass

    if torchaudio is not None:
        try:
            wf, sr = torchaudio.load(video_path)
            if wf is not None and wf.numel() > 0:
                arr = wf.detach().cpu().float().numpy()
                if arr.ndim == 1:
                    arr = arr[np.newaxis, :]
                return np.clip(arr, -1.0, 1.0), int(sr)
        except Exception:
            pass

    return None, 0


def write_chunk_wav(
    pcm_cs: np.ndarray,
    sample_rate: int,
    start_sec: float,
    end_sec: float,
    out_wav_path: str,
) -> bool:
    """Writes sample-accurate [start_sec, end_sec] PCM slice via built-in wave module."""
    if pcm_cs is None or sample_rate <= 0:
        return False
    c_count, total_s = pcm_cs.shape
    s0 = max(0, int(round(start_sec * sample_rate)))
    s1 = max(s0 + 1, int(round(end_sec * sample_rate)))
    target_len = s1 - s0

    if s0 < total_s:
        seg = pcm_cs[:, s0:min(s1, total_s)]
    else:
        seg = np.zeros((c_count, 0), dtype=np.float32)

    if seg.shape[1] < target_len:
        pad = np.zeros((c_count, target_len - seg.shape[1]), dtype=np.float32)
        seg = np.concatenate([seg, pad], axis=1)

    interleaved = np.clip(seg.T, -1.0, 1.0)
    pcm_i16 = (interleaved * 32767.0).round().astype("<i2")

    os.makedirs(os.path.dirname(out_wav_path), exist_ok=True)
    tmp_wav = f"{out_wav_path}.tmp"
    with wave.open(tmp_wav, "wb") as wf:
        wf.setnchannels(int(c_count))
        wf.setsampwidth(2)
        wf.setframerate(int(sample_rate))
        wf.writeframes(pcm_i16.tobytes())
    os.replace(tmp_wav, out_wav_path)
    return True


def load_wav_as_comfy_audio(wav_path: str) -> Optional[Dict[str, Any]]:
    """Loads cached .wav into ComfyUI AUDIO {'waveform': [1, C, S], 'sample_rate': int}."""
    if not wav_path or not os.path.isfile(wav_path):
        return None
    try:
        with wave.open(wav_path, "rb") as wf:
            n_ch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            n_frames = wf.getnframes()
            raw = wf.readframes(n_frames)

        if sw == 2:
            arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        elif sw == 4:
            arr = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
        elif sw == 1:
            arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
        else:
            raise ValueError(f"Unsupported WAV sample width: {sw}")

        arr = arr.reshape(-1, n_ch).T.copy()
        tensor = torch.from_numpy(arr).unsqueeze(0).float().clamp(-1.0, 1.0)
        return {"waveform": tensor, "sample_rate": int(sr)}
    except Exception as e:
        if torchaudio is not None:
            try:
                wf_t, sr = torchaudio.load(wav_path)
                if wf_t.ndim == 2:
                    wf_t = wf_t.unsqueeze(0)
                return {"waveform": wf_t.float(), "sample_rate": int(sr)}
            except Exception:
                pass
        print(f"[SSG Choreographer Warning] Failed loading WAV '{wav_path}': {e}")
        return None


# ── Zero-FFmpeg-CLI MP4 Cache Encoder & Tensor Decoder ──

_WORKING_CV2_FOURCC: Optional[str] = None


def write_mp4_from_frames(
    frames_rgb: List[np.ndarray],
    fps: float,
    out_mp4_path: str,
) -> bool:
    """
    Encodes a list of uint8 RGB (H, W, 3) frames into a browser-streamable H.264
    .mp4 (yuv420p, faststart) using PyAV, falling back to OpenCV VideoWriter.
    """
    if not frames_rgb:
        return False
    h, w = frames_rgb[0].shape[:2]
    fps_int = max(1, int(round(float(fps))))
    os.makedirs(os.path.dirname(out_mp4_path), exist_ok=True)
    tmp_mp4 = f"{out_mp4_path}.tmp.mp4"

    if av is not None:
        container = None
        try:
            container = av.open(tmp_mp4, mode="w", options={"movflags": "faststart"})
            stream = None
            for codec_name in ("libx264", "h264"):
                try:
                    stream = container.add_stream(codec_name, rate=fps_int)
                    break
                except Exception:
                    stream = None
            if stream is None:
                raise RuntimeError("No PyAV H.264 video codec available")

            stream.width = w
            stream.height = h
            stream.pix_fmt = "yuv420p"
            stream.options = {"crf": "18", "preset": "fast"}

            for frame_arr in frames_rgb:
                arr = frame_arr
                if arr.ndim == 2:
                    arr = np.stack([arr, arr, arr], axis=-1)
                if arr.dtype != np.uint8:
                    arr = np.clip(arr, 0, 255).astype(np.uint8)
                vf = av.VideoFrame.from_ndarray(np.ascontiguousarray(arr), format="rgb24")
                for packet in stream.encode(vf):
                    container.mux(packet)
            for packet in stream.encode():
                container.mux(packet)
            container.close()
            container = None
            os.replace(tmp_mp4, out_mp4_path)
            return True
        except Exception as e:
            print(f"[SSG Choreographer Warning] PyAV H.264 MP4 encode fallback: {e}")
            if container is not None:
                try:
                    container.close()
                except Exception:
                    pass
            if os.path.exists(tmp_mp4):
                try:
                    os.remove(tmp_mp4)
                except Exception:
                    pass

    ffmpeg_exe = _find_ffmpeg_exe()
    if ffmpeg_exe:
        try:
            cmd = [
                ffmpeg_exe, "-y", "-loglevel", "error",
                "-f", "rawvideo", "-vcodec", "rawvideo",
                "-s", f"{w}x{h}", "-pix_fmt", "rgb24",
                "-r", str(fps_int), "-i", "-",
                "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-tag:v", "avc1", "-preset", "fast", "-crf", "18",
                "-movflags", "+faststart", tmp_mp4,
            ]
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            assert proc.stdin is not None
            for frame_arr in frames_rgb:
                arr = frame_arr
                if arr.ndim == 2:
                    arr = np.stack([arr, arr, arr], axis=-1)
                if arr.dtype != np.uint8:
                    arr = np.clip(arr, 0, 255).astype(np.uint8)
                proc.stdin.write(np.ascontiguousarray(arr).tobytes())
            proc.stdin.close()
            stderr_out = proc.stderr.read() if proc.stderr is not None else b""
            proc.wait(timeout=300)
            if proc.returncode == 0 and os.path.isfile(tmp_mp4):
                os.replace(tmp_mp4, out_mp4_path)
                return True
            print(f"[SSG Choreographer Warning] FFmpeg CLI H.264 encode fallback: {stderr_out.decode(errors='replace').strip()}")
        except Exception as e:
            print(f"[SSG Choreographer Warning] FFmpeg CLI H.264 encode exception: {e}")
        if os.path.exists(tmp_mp4):
            try:
                os.remove(tmp_mp4)
            except Exception:
                pass

    if cv2 is None:
        raise RuntimeError("Neither PyAV (av) nor OpenCV (cv2) is available to encode MP4 cache.")

    global _WORKING_CV2_FOURCC
    writer = None
    candidates = (_WORKING_CV2_FOURCC,) if _WORKING_CV2_FOURCC else ("avc1", "H264", "mp4v")
    for fourcc_str in candidates:
        fourcc = cv2.VideoWriter_fourcc(*fourcc_str)
        cand = cv2.VideoWriter(tmp_mp4, fourcc, float(fps), (w, h))
        if cand.isOpened():
            writer = cand
            _WORKING_CV2_FOURCC = fourcc_str
            break
        cand.release()
    if writer is None:
        raise RuntimeError(f"OpenCV VideoWriter failed to open '{tmp_mp4}'")

    try:
        for frame_arr in frames_rgb:
            arr = frame_arr
            if arr.ndim == 2:
                arr = np.stack([arr, arr, arr], axis=-1)
            if arr.dtype != np.uint8:
                arr = np.clip(arr, 0, 255).astype(np.uint8)
            writer.write(cv2.cvtColor(arr, cv2.COLOR_RGB2BGR))
    finally:
        writer.release()

    os.replace(tmp_mp4, out_mp4_path)
    return True


def load_mp4_as_tensor(mp4_path: str, as_mask: bool = False) -> Optional[torch.Tensor]:
    """
    Loads a cached .mp4 file into a ComfyUI tensor:
      - IMAGE (as_mask=False): float32 tensor shaped (F, H, W, 3) in [0.0, 1.0]
      - MASK  (as_mask=True):  float32 tensor shaped (F, H, W) in [0.0, 1.0]
    """
    if not mp4_path or not os.path.isfile(mp4_path):
        return None

    frames: List[np.ndarray] = []
    if av is not None:
        container = None
        try:
            container = av.open(mp4_path)
            if container.streams.video:
                vstream = container.streams.video[0]
                for frame in container.decode(vstream):
                    frames.append(frame.to_ndarray(format="rgb24"))
        except Exception as e:
            print(f"[SSG Choreographer Warning] PyAV MP4 decode fallback: {e}")
            frames = []
        finally:
            if container is not None:
                try:
                    container.close()
                except Exception:
                    pass

    if not frames and cv2 is not None:
        cap = cv2.VideoCapture(mp4_path)
        if cap.isOpened():
            try:
                while True:
                    ok, bgr = cap.read()
                    if not ok or bgr is None:
                        break
                    frames.append(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
            finally:
                cap.release()

    if not frames:
        return None

    stacked = np.stack(frames, axis=0).astype(np.float32) / 255.0
    tensor = torch.from_numpy(stacked).clamp(0.0, 1.0)
    if as_mask:
        # Luma projection -> (F, H, W)
        return (0.299 * tensor[..., 0] + 0.587 * tensor[..., 1] + 0.114 * tensor[..., 2]).clamp(0.0, 1.0)
    return tensor


# ── FFmpeg Lossless Concat & Full-Source Stitching ──

def _find_ffmpeg_exe() -> Optional[str]:
    return shutil.which("ffmpeg")


def _ffmpeg_concat_mp4s(
    input_paths: List[str],
    out_mp4_path: str,
    audio_wav_path: Optional[str] = None,
    ffmpeg_exe: Optional[str] = None,
) -> bool:
    """
    Concatenates MP4 chunks losslessly via FFmpeg concat demuxer (-c copy).
    Keeps output strictly silent (-an) unless audio_wav_path is provided, in which
    case the standalone WAV is muxed in as AAC with faststart.
    """
    valid_inputs = [p for p in input_paths if p and os.path.isfile(p)]
    if not valid_inputs:
        return False

    exe = ffmpeg_exe or _find_ffmpeg_exe()
    os.makedirs(os.path.dirname(out_mp4_path), exist_ok=True)
    tmp_out = f"{out_mp4_path}.tmp.mp4"

    if not exe:
        if len(valid_inputs) == 1 and not audio_wav_path:
            try:
                shutil.copy2(valid_inputs[0], tmp_out)
                os.replace(tmp_out, out_mp4_path)
                return True
            except Exception as e:
                print(f"[SSG Choreographer Warning] Single-chunk copy fallback failed: {e}")
        print("[SSG Choreographer Warning] ffmpeg not found on PATH; skipping full-file concat.")
        return False

    concat_list_path = ""
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", encoding="utf-8", delete=False
        ) as lf:
            concat_list_path = lf.name
            for p in valid_inputs:
                norm_p = os.path.abspath(p).replace("\\", "/").replace("'", "'\\''")
                lf.write(f"file '{norm_p}'\n")

        cmd: List[str] = [
            exe, "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", concat_list_path,
        ]
        if audio_wav_path and os.path.isfile(audio_wav_path):
            cmd.extend([
                "-i", audio_wav_path,
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest",
            ])
        else:
            cmd.extend(["-c:v", "copy", "-an"])
        cmd.extend(["-movflags", "+faststart", tmp_out])

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if proc.returncode != 0 or not os.path.isfile(tmp_out):
            err_msg = (proc.stderr or proc.stdout or "").strip()
            print(f"[SSG Choreographer Warning] FFmpeg concat failed for '{os.path.basename(out_mp4_path)}': {err_msg}")
            if os.path.exists(tmp_out):
                try:
                    os.remove(tmp_out)
                except Exception:
                    pass
            return False

        os.replace(tmp_out, out_mp4_path)
        return True
    except Exception as e:
        print(f"[SSG Choreographer Warning] FFmpeg concat exception for '{os.path.basename(out_mp4_path)}': {e}")
        if os.path.exists(tmp_out):
            try:
                os.remove(tmp_out)
            except Exception:
                pass
        return False
    finally:
        if concat_list_path and os.path.exists(concat_list_path):
            try:
                os.remove(concat_list_path)
            except Exception:
                pass


def _stitch_clip_full_files(
    clip_dir: str,
    chunks: List[Dict[str, Any]],
    enabled_passes: Dict[str, bool],
    target_fps: float,
    audio_sync: bool,
    pcm_audio: Optional[np.ndarray],
    audio_sr: int,
    temp_source_chunks: Optional[List[str]] = None,
) -> Dict[str, str]:
    """
    Stitches aligned clean RGB chunk_XX_source.mp4 chunks into a SINGLE full-length
    reference video (full_source.mp4) inside clip_dir, muxed with source audio via
    a temporary WAV file when source audio is present (else silent).
    Does NOT export standalone full_audio.wav or per-pass full_<pass>.mp4 files;
    all ControlNet passes stay chunks-only.
    """
    stitched: Dict[str, str] = {}
    if not chunks:
        return stitched

    source_chunks = list(temp_source_chunks) if temp_source_chunks else [
        os.path.join(clip_dir, f"chunk_{int(ch['index']):02d}_source.mp4")
        for ch in chunks
    ]
    source_chunks = [p for p in source_chunks if p and os.path.isfile(p)]
    if not source_chunks:
        return stitched

    exe = _find_ffmpeg_exe()
    source_has_audio = pcm_audio is not None and audio_sr > 0
    out_source = os.path.join(clip_dir, "full_source.mp4")

    if source_has_audio:
        total_extracted_frames = sum(int(ch.get("frame_count", 0)) for ch in chunks)
        if total_extracted_frames <= 0:
            end_sec = max(float(ch.get("end_sec", 0.0)) for ch in chunks)
        else:
            end_sec = total_extracted_frames / max(1e-6, float(target_fps))
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_wav: Optional[str] = None
            if end_sec > 0:
                cand_wav = os.path.join(tmp_dir, "mux_audio.wav")
                if write_chunk_wav(pcm_audio, audio_sr, 0.0, end_sec, cand_wav):
                    tmp_wav = cand_wav
            if _ffmpeg_concat_mp4s(
                source_chunks,
                out_source,
                audio_wav_path=tmp_wav,
                ffmpeg_exe=exe,
            ):
                stitched["source"] = out_source
    else:
        if _ffmpeg_concat_mp4s(
            source_chunks,
            out_source,
            audio_wav_path=None,
            ffmpeg_exe=exe,
        ):
            stitched["source"] = out_source

    return stitched
