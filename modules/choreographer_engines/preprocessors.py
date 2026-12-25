# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/choreographer_engines/preprocessors.py
# Status: DWPose/YOLO-Pose, Depth Anything V2, Canny, LineArt, Face Mask/Video & Person Mask Preprocessors.
# ==========================================================================

import os
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch

from .detectors import ensure_detector_weight
from .state_and_grid import (
    YOLO,
    _flush_vram,
    cv2,
    ort,
    rank_yolo_weights,
)


# ==============================================================================
# 1. ZERO-DEPENDENCY CONTROLNET PREPROCESSOR ENGINES
# ==============================================================================

def _make_ort_session(onnx_path: str):
    if ort is None or not onnx_path or not os.path.isfile(onnx_path):
        return None
    avail = ort.get_available_providers()
    providers = []
    if "CUDAExecutionProvider" in avail and torch.cuda.is_available():
        providers.append("CUDAExecutionProvider")
    providers.append("CPUExecutionProvider")
    opts = ort.SessionOptions()
    opts.log_severity_level = 3
    return ort.InferenceSession(onnx_path, sess_options=opts, providers=providers)


def extract_canny_frames(
    frames_rgb: List[np.ndarray],
    low_threshold: int = 80,
    high_threshold: int = 180,
) -> List[np.ndarray]:
    low = max(1, min(254, int(low_threshold)))
    high = max(low + 1, min(255, int(high_threshold)))
    out: List[np.ndarray] = []
    for rgb in frames_rgb:
        if cv2 is not None:
            gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
            blurred = cv2.GaussianBlur(gray, (3, 3), 0)
            edges = cv2.Canny(blurred, low, high)
            out.append(np.stack([edges, edges, edges], axis=-1))
        else:
            gray = rgb.mean(axis=-1)
            gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
            gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
            mag = np.clip((gx + gy) * 3.0, 0, 255).astype(np.uint8)
            edges = np.where(mag > low, 255, 0).astype(np.uint8)
            out.append(np.stack([edges, edges, edges], axis=-1))
    return out


def extract_lineart_frames(
    frames_rgb: List[np.ndarray],
    weights: Dict[str, Any],
    invert_white_on_black: bool = True,
) -> List[np.ndarray]:
    """
    Runs ONNX LineArt if installed, otherwise uses multi-scale XDoG + Sobel
    structural contour extraction (zero external dependencies).
    """
    lineart_onnx = weights.get("lineart_onnx")
    if lineart_onnx and ort is not None:
        sess = None
        try:
            sess = _make_ort_session(lineart_onnx)
            if sess is not None:
                in_name = sess.get_inputs()[0].name
                out: List[np.ndarray] = []
                for rgb in frames_rgb:
                    h, w = rgb.shape[:2]
                    inp = cv2.resize(rgb, (512, 512), interpolation=cv2.INTER_AREA) if cv2 is not None else rgb
                    x = np.transpose(inp.astype(np.float32) / 255.0, (2, 0, 1))[np.newaxis, ...]
                    pred = np.squeeze(sess.run(None, {in_name: x})[0])
                    if pred.ndim == 3:
                        pred = pred[0] if pred.shape[0] in (1, 3) else pred[..., 0]
                    pred = np.clip(pred * 255.0, 0, 255).astype(np.uint8)
                    if not invert_white_on_black:
                        pred = 255 - pred
                    if cv2 is not None and (pred.shape[0] != h or pred.shape[1] != w):
                        pred = cv2.resize(pred, (w, h), interpolation=cv2.INTER_LINEAR)
                    out.append(np.stack([pred, pred, pred], axis=-1))
                return out
        except Exception as e:
            print(f"[SSG Choreographer Warning] ONNX LineArt fallback: {e}")
        finally:
            if sess is not None:
                del sess
            _flush_vram()

    out_frames: List[np.ndarray] = []
    for rgb in frames_rgb:
        if cv2 is not None:
            gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
            g1 = cv2.GaussianBlur(gray, (0, 0), sigmaX=0.8)
            g2 = cv2.GaussianBlur(gray, (0, 0), sigmaX=1.8)
            dog = g1 - 0.96 * g2
            ink = np.where(dog >= 0.0, 1.0, 1.0 + np.tanh(18.0 * dog))
            gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
            grad = np.clip(np.sqrt(gx * gx + gy * gy) * 1.4, 0.0, 1.0)
            lines = np.clip((1.0 - ink) * 0.7 + grad * 0.6, 0.0, 1.0)
            lines_u8 = (lines * 255.0).astype(np.uint8)
            if not invert_white_on_black:
                lines_u8 = 255 - lines_u8
            out_frames.append(np.stack([lines_u8, lines_u8, lines_u8], axis=-1))
        else:
            edges = extract_canny_frames([rgb])[0]
            out_frames.append(edges if invert_white_on_black else (255 - edges))
    return out_frames


def extract_depth_frames(
    frames_rgb: List[np.ndarray],
    weights: Dict[str, Any],
    auto_fetch: bool = False,
) -> List[np.ndarray]:
    """
    Extracts temporally-stabilized Depth Anything V2 maps via ONNX Runtime
    (with optional auto-fetch) and pure-OpenCV relative depth fallback.
    """
    depth_onnx = weights.get("depth_onnx")
    if not depth_onnx and auto_fetch:
        depth_onnx = ensure_detector_weight("depth_anything_v2")
        if depth_onnx:
            weights["depth_onnx"] = depth_onnx

    raw_depths: List[np.ndarray] = []
    if depth_onnx and ort is not None:
        sess = None
        try:
            sess = _make_ort_session(depth_onnx)
            if sess is not None:
                in_name = sess.get_inputs()[0].name
                mean = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
                std = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)
                for rgb in frames_rgb:
                    h, w = rgb.shape[:2]
                    resized = cv2.resize(rgb, (518, 518), interpolation=cv2.INTER_CUBIC) if cv2 is not None else rgb
                    x = np.transpose(resized.astype(np.float32) / 255.0, (2, 0, 1))[np.newaxis, ...]
                    x = (x - mean) / std
                    d = np.squeeze(sess.run(None, {in_name: x})[0]).astype(np.float32)
                    if d.ndim == 3:
                        d = d[0]
                    if cv2 is not None and (d.shape[0] != h or d.shape[1] != w):
                        d = cv2.resize(d, (w, h), interpolation=cv2.INTER_LINEAR)
                    raw_depths.append(d)
        except Exception as e:
            print(f"[SSG Choreographer Warning] Depth Anything V2 ONNX fallback: {e}")
            raw_depths = []
        finally:
            if sess is not None:
                del sess
            _flush_vram()

    if not raw_depths:
        for rgb in frames_rgb:
            h, w = rgb.shape[:2]
            if cv2 is not None:
                gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
                lap = np.abs(cv2.Laplacian(gray, cv2.CV_32F, ksize=3))
                focus = cv2.GaussianBlur(lap, (21, 21), 0)
                vert_prior = np.linspace(0.20, 0.85, h, dtype=np.float32)[:, np.newaxis]
                d = 0.55 * vert_prior + 0.30 * cv2.GaussianBlur(gray, (15, 15), 0) + 0.15 * np.clip(focus * 4.0, 0.0, 1.0)
                d = cv2.bilateralFilter(d.astype(np.float32), 7, 0.15, 15)
            else:
                gray = rgb.mean(axis=-1).astype(np.float32) / 255.0
                vert_prior = np.linspace(0.20, 0.85, h, dtype=np.float32)[:, np.newaxis]
                d = 0.6 * vert_prior + 0.4 * gray
            raw_depths.append(d)

    lo_vals = [float(np.percentile(d, 2)) for d in raw_depths]
    hi_vals = [float(np.percentile(d, 98)) for d in raw_depths]
    d_lo = float(np.median(lo_vals))
    d_hi = float(np.median(hi_vals))
    denom = max(1e-5, d_hi - d_lo)

    out_frames: List[np.ndarray] = []
    for d in raw_depths:
        u8 = (np.clip((d - d_lo) / denom, 0.0, 1.0) * 255.0).round().astype(np.uint8)
        out_frames.append(np.stack([u8, u8, u8], axis=-1))
    return out_frames


# ── DWPose (Body + Hands + Face) & OpenPose Skeleton Renderer ──

_OPENPOSE_LIMBS = (
    (1, 2), (1, 5), (2, 3), (3, 4), (5, 6), (6, 7),
    (1, 8), (8, 9), (9, 10), (1, 11), (11, 12), (12, 13),
    (1, 0), (0, 14), (14, 16), (0, 15), (15, 17),
)
_OPENPOSE_COLORS = (
    (255, 0, 0), (255, 85, 0), (255, 170, 0), (255, 255, 0), (170, 255, 0), (85, 255, 0),
    (0, 255, 0), (0, 255, 85), (0, 255, 170), (0, 255, 255), (0, 170, 255), (0, 85, 255),
    (0, 0, 255), (85, 0, 255), (170, 0, 255), (255, 0, 255), (255, 0, 170), (255, 0, 85),
)
_HAND_EDGES = (
    (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
    (0, 9), (9, 10), (10, 11), (11, 12), (0, 13), (13, 14), (14, 15), (15, 16),
    (0, 17), (17, 18), (18, 19), (19, 20),
)
_COCO17_TO_OPENPOSE18 = (0, 17, 6, 8, 10, 5, 7, 9, 12, 14, 16, 11, 13, 15, 2, 1, 4, 3)


def _coco17_to_openpose18(kpts: np.ndarray, scores: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    neck_xy = 0.5 * (kpts[5] + kpts[6])
    neck_sc = float(min(scores[5], scores[6]))
    ext_xy = np.vstack([kpts[:17], neck_xy[np.newaxis, :]])
    ext_sc = np.concatenate([scores[:17], np.array([neck_sc], dtype=np.float32)])
    idx = np.array(_COCO17_TO_OPENPOSE18, dtype=np.int64)
    return ext_xy[idx], ext_sc[idx]


def _draw_openpose_skeleton(
    canvas: np.ndarray,
    body_pts: np.ndarray,
    body_scores: np.ndarray,
    hands: Optional[List[Tuple[np.ndarray, np.ndarray]]] = None,
    face_pts: Optional[Tuple[np.ndarray, np.ndarray]] = None,
    score_thr: float = 0.30,
) -> None:
    if cv2 is None:
        return
    h, w = canvas.shape[:2]
    stick_w = max(2, int(round(min(h, w) / 140.0)))
    joint_r = max(2, int(round(min(h, w) / 120.0)))

    for idx, (a, b) in enumerate(_OPENPOSE_LIMBS):
        if a < len(body_pts) and b < len(body_pts) and body_scores[a] > score_thr and body_scores[b] > score_thr:
            p1 = (int(round(body_pts[a, 0])), int(round(body_pts[a, 1])))
            p2 = (int(round(body_pts[b, 0])), int(round(body_pts[b, 1])))
            cv2.line(canvas, p1, p2, _OPENPOSE_COLORS[idx % len(_OPENPOSE_COLORS)], stick_w, cv2.LINE_AA)

    for i in range(min(18, len(body_pts))):
        if body_scores[i] > score_thr:
            pt = (int(round(body_pts[i, 0])), int(round(body_pts[i, 1])))
            cv2.circle(canvas, pt, joint_r, _OPENPOSE_COLORS[i % len(_OPENPOSE_COLORS)], -1, cv2.LINE_AA)

    for h_pts, h_sc in (hands or []):
        for e_i, (a, b) in enumerate(_HAND_EDGES):
            if a < len(h_pts) and b < len(h_pts) and h_sc[a] > score_thr and h_sc[b] > score_thr:
                p1 = (int(round(h_pts[a, 0])), int(round(h_pts[a, 1])))
                p2 = (int(round(h_pts[b, 0])), int(round(h_pts[b, 1])))
                cv2.line(canvas, p1, p2, _OPENPOSE_COLORS[e_i % len(_OPENPOSE_COLORS)], max(1, stick_w // 2), cv2.LINE_AA)
        for i in range(len(h_pts)):
            if h_sc[i] > score_thr:
                cv2.circle(canvas, (int(round(h_pts[i, 0])), int(round(h_pts[i, 1]))), max(1, joint_r // 2), (0, 0, 255), -1, cv2.LINE_AA)

    if face_pts is not None:
        f_xy, f_sc = face_pts
        for i in range(len(f_xy)):
            if f_sc[i] > score_thr:
                cv2.circle(canvas, (int(round(f_xy[i, 0])), int(round(f_xy[i, 1]))), max(1, joint_r // 2), (255, 255, 255), -1, cv2.LINE_AA)


def _yolox_detect_persons(sess, rgb: np.ndarray, score_thr: float = 0.35) -> List[Tuple[float, float, float, float]]:
    if sess is None or cv2 is None:
        return []
    h, w = rgb.shape[:2]
    in_size = 640
    ratio = min(in_size / float(h), in_size / float(w))
    nw, nh = int(w * ratio), int(h * ratio)
    padded = np.full((in_size, in_size, 3), 114, dtype=np.uint8)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    padded[:nh, :nw] = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
    inp = np.transpose(padded.astype(np.float32), (2, 0, 1))[np.newaxis, ...]
    out = sess.run(None, {sess.get_inputs()[0].name: inp})[0][0]

    grids, strides = [], []
    for stride in (8, 16, 32):
        gh, gw = in_size // stride, in_size // stride
        xv, yv = np.meshgrid(np.arange(gw), np.arange(gh))
        grid = np.stack((xv, yv), axis=2).reshape(1, -1, 2)
        grids.append(grid)
        strides.append(np.full((1, grid.shape[1], 1), stride, dtype=np.float32))
    grids_arr = np.concatenate(grids, axis=1)[0]
    strides_arr = np.concatenate(strides, axis=1)[0]

    if out.shape[0] != grids_arr.shape[0]:
        return [(0.0, 0.0, float(w), float(h))]

    xy = (out[:, :2] + grids_arr) * strides_arr
    wh = np.exp(out[:, 2:4]) * strides_arr
    person_scores = (out[:, 4:5] * out[:, 5:6]).flatten()
    keep = person_scores > score_thr
    if not np.any(keep):
        return []

    xy, wh, sc = xy[keep], wh[keep], person_scores[keep]
    x1 = np.clip((xy[:, 0] - wh[:, 0] * 0.5) / ratio, 0, w)
    y1 = np.clip((xy[:, 1] - wh[:, 1] * 0.5) / ratio, 0, h)
    x2 = np.clip((xy[:, 0] + wh[:, 0] * 0.5) / ratio, 0, w)
    y2 = np.clip((xy[:, 1] + wh[:, 1] * 0.5) / ratio, 0, h)

    order = np.argsort(-sc)
    boxes: List[Tuple[float, float, float, float]] = []
    while len(order) > 0:
        i = int(order[0])
        boxes.append((float(x1[i]), float(y1[i]), float(x2[i]), float(y2[i])))
        if len(order) == 1:
            break
        rest = order[1:]
        xx1, yy1 = np.maximum(x1[i], x1[rest]), np.maximum(y1[i], y1[rest])
        xx2, yy2 = np.minimum(x2[i], x2[rest]), np.minimum(y2[i], y2[rest])
        inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
        area_i = max(1.0, (x2[i] - x1[i]) * (y2[i] - y1[i]))
        area_r = np.maximum(1.0, (x2[rest] - x1[rest]) * (y2[rest] - y1[rest]))
        iou = inter / (area_i + area_r - inter + 1e-6)
        order = rest[iou < 0.45]
    return boxes[:8]


_DWPOSE_TS_SHAPE_ERR_RE = re.compile(r"shape\s+'\[(\d+),")


def _run_dwpose_ts_batch(
    ts_model,
    inp_np: np.ndarray,
    ts_device,
    fixed_batch: Optional[int] = None,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Runs TorchScript DWPose inference while transparently handling models traced
    with a fixed batch size (e.g. batch=5 raising "shape '[5, 133, -1]' is invalid").
    Pads the input batch up to the required size by repeating the first sample
    and slices the output tensors back to the original batch size.
    """
    orig_b = int(inp_np.shape[0])
    with torch.no_grad():
        t_in = torch.from_numpy(inp_np).to(ts_device)
        if fixed_batch is not None and orig_b < fixed_batch:
            pad_n = fixed_batch - orig_b
            t_run = torch.cat([t_in, t_in[:1].expand(pad_n, -1, -1, -1)], dim=0)
            sx, sy = ts_model(t_run)
            return sx[:orig_b].detach().cpu().numpy(), sy[:orig_b].detach().cpu().numpy()
        try:
            sx, sy = ts_model(t_in)
            return sx[:orig_b].detach().cpu().numpy(), sy[:orig_b].detach().cpu().numpy()
        except RuntimeError as e:
            m = _DWPOSE_TS_SHAPE_ERR_RE.search(str(e))
            if not m:
                raise
            req_b = int(m.group(1))
            if req_b <= orig_b or req_b > 32:
                raise
            pad_n = req_b - orig_b
            t_run = torch.cat([t_in, t_in[:1].expand(pad_n, -1, -1, -1)], dim=0)
            sx, sy = ts_model(t_run)
            return sx[:orig_b].detach().cpu().numpy(), sy[:orig_b].detach().cpu().numpy()


def _dwpose_infer_box(
    rgb: np.ndarray,
    box: Tuple[float, float, float, float],
    pose_sess=None,
    ts_model=None,
    ts_device=None,
) -> Optional[Tuple[np.ndarray, np.ndarray]]:
    """Runs DWPose 288x384 SimCC inference on one person bbox -> (kpts[133,2], scores[133])."""
    if cv2 is None:
        return None
    x1, y1, x2, y2 = box
    cx, cy = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    bw, bh = max(8.0, (x2 - x1) * 1.25), max(8.0, (y2 - y1) * 1.25)
    aspect = 288.0 / 384.0
    if bw > bh * aspect:
        bh = bw / aspect
    else:
        bw = bh * aspect

    src_pts = np.array([[cx, cy], [cx, cy - bh * 0.5], [cx + bw * 0.5, cy]], dtype=np.float32)
    dst_pts = np.array([[144.0, 192.0], [144.0, 0.0], [288.0, 192.0]], dtype=np.float32)
    M = cv2.getAffineTransform(src_pts, dst_pts)
    M_inv = cv2.getAffineTransform(dst_pts, src_pts)

    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    crop = cv2.warpAffine(bgr, M, (288, 384), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0))
    mean = np.array([123.675, 116.28, 103.53], dtype=np.float32)
    std = np.array([58.395, 57.12, 57.375], dtype=np.float32)
    inp = np.transpose((crop.astype(np.float32) - mean) / std, (2, 0, 1))[np.newaxis, ...]

    if pose_sess is not None:
        simcc_x, simcc_y = pose_sess.run(None, {pose_sess.get_inputs()[0].name: inp})
    elif ts_model is not None:
        simcc_x, simcc_y = _run_dwpose_ts_batch(ts_model, inp, ts_device)
    else:
        return None

    x_idx = np.argmax(simcc_x[0], axis=-1)
    y_idx = np.argmax(simcc_y[0], axis=-1)
    x_val = np.max(simcc_x[0], axis=-1)
    y_val = np.max(simcc_y[0], axis=-1)
    scores = np.minimum(x_val, y_val).astype(np.float32)
    locs = np.stack([x_idx / 2.0, y_idx / 2.0, np.ones_like(x_idx, dtype=np.float32)], axis=-1)
    world_xy = (locs @ M_inv.T).astype(np.float32)
    return world_xy, scores


def extract_pose_frames(
    frames_rgb: List[np.ndarray],
    weights: Dict[str, Any],
    auto_fetch: bool = False,
) -> Tuple[List[np.ndarray], List[List[Tuple[float, float, float, float]]]]:
    """Extracts DWPose (Body + Hands + Face) frames and per-frame face boxes."""
    det_path = weights.get("dwpose_det")
    pose_onnx = weights.get("dwpose_pose_onnx")
    pose_ts = weights.get("dwpose_pose_ts")
    yolo_pose_pt = weights.get("yolo_pose_pt")

    if auto_fetch and not (det_path and (pose_onnx or pose_ts)):
        if not det_path:
            det_path = ensure_detector_weight("dwpose_det")
            weights["dwpose_det"] = det_path
        if not pose_onnx and not pose_ts:
            pose_onnx = ensure_detector_weight("dwpose_pose")
            weights["dwpose_pose_onnx"] = pose_onnx

    face_boxes_per_frame: List[List[Tuple[float, float, float, float]]] = [[] for _ in frames_rgb]

    if det_path and ort is not None and (pose_onnx or pose_ts):
        det_sess = pose_sess = ts_model = None
        try:
            det_sess = _make_ort_session(det_path)
            ts_device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            if pose_onnx:
                pose_sess = _make_ort_session(pose_onnx)
            if pose_sess is None and pose_ts and os.path.isfile(pose_ts):
                ts_model = torch.jit.load(pose_ts, map_location=ts_device).eval()

            if det_sess is not None and (pose_sess is not None or ts_model is not None):
                out_frames: List[np.ndarray] = []
                for f_idx, rgb in enumerate(frames_rgb):
                    h, w = rgb.shape[:2]
                    canvas = np.zeros((h, w, 3), dtype=np.uint8)
                    for box in _yolox_detect_persons(det_sess, rgb):
                        res = _dwpose_infer_box(rgb, box, pose_sess=pose_sess, ts_model=ts_model, ts_device=ts_device)
                        if res is None:
                            continue
                        kpts, sc = res
                        body_xy, body_sc = _coco17_to_openpose18(kpts[:17], sc[:17])
                        hands, face_pair = [], None
                        if len(kpts) >= 133:
                            face_xy, face_sc = kpts[23:91], sc[23:91]
                            face_pair = (face_xy, face_sc)
                            hands = [(kpts[91:112], sc[91:112]), (kpts[112:133], sc[112:133])]
                            valid_f = face_xy[face_sc > 0.30]
                            if len(valid_f) >= 6:
                                fx1, fy1 = float(valid_f[:, 0].min()), float(valid_f[:, 1].min())
                                fx2, fy2 = float(valid_f[:, 0].max()), float(valid_f[:, 1].max())
                                px, py = (fx2 - fx1) * 0.25, (fy2 - fy1) * 0.35
                                face_boxes_per_frame[f_idx].append((
                                    max(0.0, fx1 - px), max(0.0, fy1 - py * 1.4),
                                    min(float(w), fx2 + px), min(float(h), fy2 + py * 0.8),
                                ))
                        _draw_openpose_skeleton(canvas, body_xy, body_sc, hands=hands, face_pts=face_pair)
                    out_frames.append(canvas)
                return out_frames, face_boxes_per_frame
        except Exception as e:
            print(f"[SSG Choreographer Warning] DWPose inference fallback: {e}")
        finally:
            for obj in (det_sess, pose_sess, ts_model):
                if obj is not None:
                    del obj
            _flush_vram()

    if yolo_pose_pt and YOLO is not None:
        pose_queue = [p for p in [yolo_pose_pt, *rank_yolo_weights(slot="pose", task="pose", require_task=True, extensions=(".pt",))] if p and os.path.isfile(p)]
        seen_pose = set()
        for cand_pose in pose_queue:
            pk = os.path.normcase(os.path.abspath(cand_pose))
            if pk in seen_pose:
                continue
            seen_pose.add(pk)
            model = None
            try:
                model = YOLO(cand_pose)
                out_frames = []
                for rgb in frames_rgb:
                    h, w = rgb.shape[:2]
                    canvas = np.zeros((h, w, 3), dtype=np.uint8)
                    results = model.predict(rgb, verbose=False, conf=0.30)
                    if results and results[0].keypoints is not None:
                        kp_xy = results[0].keypoints.xy.detach().cpu().numpy()
                        kp_cf = (
                            results[0].keypoints.conf.detach().cpu().numpy()
                            if results[0].keypoints.conf is not None
                            else np.ones(kp_xy.shape[:2], dtype=np.float32)
                        )
                        for p_i in range(len(kp_xy)):
                            if kp_xy[p_i].shape[0] >= 17:
                                body_xy, body_sc = _coco17_to_openpose18(kp_xy[p_i], kp_cf[p_i])
                                _draw_openpose_skeleton(canvas, body_xy, body_sc)
                    out_frames.append(canvas)
                return out_frames, face_boxes_per_frame
            except Exception as e:
                print(f"[SSG Choreographer Warning] YOLO-Pose fallback ({os.path.basename(cand_pose)}): {e}")
            finally:
                if model is not None:
                    del model
                _flush_vram()

    out_frames = []
    for rgb in frames_rgb:
        h, w = rgb.shape[:2]
        canvas = np.zeros((h, w, 3), dtype=np.uint8)
        if cv2 is not None:
            gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
            edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 60, 150)
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(canvas, contours, -1, (0, 225, 255), 2)
        out_frames.append(canvas)
    return out_frames, face_boxes_per_frame


def _track_face_boxes(
    frames_rgb: List[np.ndarray],
    weights: Dict[str, Any],
    pose_face_boxes: Optional[List[List[Tuple[float, float, float, float]]]] = None,
    auto_fetch: bool = False,
) -> List[List[Tuple[float, float, float, float]]]:
    """
    Detects per-frame face/head bounding boxes across a chunk.
    Priority: Ultralytics Face/Head YOLO -> DWPose 68-pt face boxes -> OpenCV Haar.
    """
    per_frame_boxes: List[List[Tuple[float, float, float, float]]] = [[] for _ in frames_rgb]
    face_yolo_path = weights.get("face_yolo")
    if not face_yolo_path and auto_fetch:
        face_yolo_path = ensure_detector_weight("face_yolo")
        weights["face_yolo"] = face_yolo_path

    used_yolo = False
    if face_yolo_path and YOLO is not None:
        face_queue = [p for p in [face_yolo_path, *rank_yolo_weights(slot="face", extensions=(".pt",))] if p and os.path.isfile(p)]
        seen_face = set()
        for cand_face in face_queue:
            fk = os.path.normcase(os.path.abspath(cand_face))
            if fk in seen_face:
                continue
            seen_face.add(fk)
            model = None
            try:
                model = YOLO(cand_face)
                for idx, rgb in enumerate(frames_rgb):
                    h, w = rgb.shape[:2]
                    results = model.predict(rgb, verbose=False, conf=0.32)
                    if results and results[0].boxes is not None and len(results[0].boxes) > 0:
                        xyxy = results[0].boxes.xyxy.detach().cpu().numpy()
                        for b in xyxy:
                            x1, y1, x2, y2 = float(b[0]), float(b[1]), float(b[2]), float(b[3])
                            px, py = (x2 - x1) * 0.18, (y2 - y1) * 0.22
                            per_frame_boxes[idx].append((
                                max(0.0, x1 - px), max(0.0, y1 - py * 1.2),
                                min(float(w), x2 + px), min(float(h), y2 + py * 0.8),
                            ))
                used_yolo = True
                break
            except Exception as e:
                print(f"[SSG Choreographer Warning] Face YOLO fallback ({os.path.basename(cand_face)}): {e}")
            finally:
                if model is not None:
                    del model
                _flush_vram()

    if not used_yolo and pose_face_boxes and any(len(b) > 0 for b in pose_face_boxes):
        per_frame_boxes = [list(b) for b in pose_face_boxes]
    elif not used_yolo and cv2 is not None:
        haar_path = os.path.join(getattr(cv2, "data", None).haarcascades, "haarcascade_frontalface_default.xml") if hasattr(cv2, "data") else ""
        cascade = cv2.CascadeClassifier(haar_path) if (haar_path and os.path.isfile(haar_path)) else None
        if cascade is not None and not cascade.empty():
            for idx, rgb in enumerate(frames_rgb):
                h, w = rgb.shape[:2]
                gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
                faces = cascade.detectMultiScale(gray, scaleFactor=1.12, minNeighbors=4, minSize=(24, 24))
                for (fx, fy, fw, fh) in faces:
                    px, py = fw * 0.20, fh * 0.25
                    per_frame_boxes[idx].append((
                        max(0.0, fx - px), max(0.0, fy - py * 1.2),
                        min(float(w), fx + fw + px), min(float(h), fy + fh + py * 0.8),
                    ))

    return per_frame_boxes


def extract_face_mask_frames(
    frames_rgb: List[np.ndarray],
    weights: Dict[str, Any],
    pose_face_boxes: Optional[List[List[Tuple[float, float, float, float]]]] = None,
    auto_fetch: bool = False,
    tracked_boxes: Optional[List[List[Tuple[float, float, float, float]]]] = None,
) -> List[np.ndarray]:
    """
    Tracks face/head bounding regions across a chunk and renders feathered grayscale
    RGB mask frames (for chunk_XX_face_mask.mp4 -> MASK tensor [F, H, W]).
    Priority: Ultralytics Face/Head YOLO -> DWPose 68-pt face boxes -> OpenCV Haar.
    """
    per_frame_boxes = (
        tracked_boxes
        if tracked_boxes is not None
        else _track_face_boxes(frames_rgb, weights, pose_face_boxes=pose_face_boxes, auto_fetch=auto_fetch)
    )

    # Temporal smoothing & brief occlusion persistence (up to 3 frames)
    out_frames: List[np.ndarray] = []
    last_boxes: List[Tuple[float, float, float, float]] = []
    hold_ttl = 0

    for idx, rgb in enumerate(frames_rgb):
        h, w = rgb.shape[:2]
        mask = np.zeros((h, w), dtype=np.uint8)
        boxes = per_frame_boxes[idx]
        if boxes:
            if last_boxes and len(boxes) == len(last_boxes):
                boxes = [
                    tuple(0.65 * b[k] + 0.35 * lb[k] for k in range(4))
                    for b, lb in zip(boxes, last_boxes)
                ]
            last_boxes = boxes
            hold_ttl = 3
        elif hold_ttl > 0 and last_boxes:
            boxes = last_boxes
            hold_ttl -= 1

        if cv2 is not None:
            for (x1, y1, x2, y2) in boxes:
                cx = int(round(0.5 * (x1 + x2)))
                cy = int(round(0.5 * (y1 + y2)))
                rx = max(4, int(round(0.5 * (x2 - x1))))
                ry = max(4, int(round(0.5 * (y2 - y1))))
                cv2.ellipse(mask, (cx, cy), (rx, ry), 0, 0, 360, 255, -1)
            if boxes:
                k = max(5, (min(h, w) // 48) | 1)
                mask = cv2.GaussianBlur(mask, (k, k), 0)
        else:
            for (x1, y1, x2, y2) in boxes:
                mask[int(y1):int(y2), int(x1):int(x2)] = 255

        out_frames.append(np.stack([mask, mask, mask], axis=-1))

    return out_frames


def extract_face_video_frames(
    frames_rgb: List[np.ndarray],
    weights: Dict[str, Any],
    pose_face_boxes: Optional[List[List[Tuple[float, float, float, float]]]] = None,
    auto_fetch: bool = False,
    tracked_boxes: Optional[List[List[Tuple[float, float, float, float]]]] = None,
    out_size: int = 512,
) -> List[np.ndarray]:
    """
    Renders a tightly cropped, centered 512x512 RGB face video for facial expression
    guidance (e.g. Wan 2.1 Animate). Holds the last valid smoothed bounding box
    indefinitely during brief spins/occlusions instead of resetting to black.
    """
    if not frames_rgb:
        return []

    per_frame_boxes = (
        tracked_boxes
        if tracked_boxes is not None
        else _track_face_boxes(frames_rgb, weights, pose_face_boxes=pose_face_boxes, auto_fetch=auto_fetch)
    )

    def _pick_primary(boxes: List[Tuple[float, float, float, float]]) -> Optional[Tuple[float, float, float, float]]:
        if not boxes:
            return None
        return max(boxes, key=lambda b: max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1]))

    # Pre-seed last_box with the first valid detection in the chunk (so frame 0 never snaps black)
    last_box: Optional[Tuple[float, float, float, float]] = None
    for b_list in per_frame_boxes:
        cand = _pick_primary(b_list)
        if cand is not None:
            last_box = cand
            break

    out_frames: List[np.ndarray] = []
    target = max(64, int(out_size))

    for idx, rgb in enumerate(frames_rgb):
        h, w = rgb.shape[:2]
        cand = _pick_primary(per_frame_boxes[idx])
        if cand is not None:
            if last_box is None:
                last_box = cand
            else:
                last_box = tuple(0.35 * cand[k] + 0.65 * last_box[k] for k in range(4))
        # On spin / occlusion (cand is None), intentionally HOLD last_box!

        if last_box is not None:
            x1, y1, x2, y2 = last_box
            cx = 0.5 * (x1 + x2)
            cy = 0.5 * (y1 + y2)
            side = max(16.0, max(x2 - x1, y2 - y1) * 1.35)
        else:
            cx = 0.5 * float(w)
            cy = 0.5 * float(h)
            side = float(min(h, w))

        half = 0.5 * side
        sx1 = int(round(cx - half))
        sy1 = int(round(cy - half))
        sx2 = int(round(cx + half))
        sy2 = int(round(cy + half))
        crop_s = max(1, sx2 - sx1)
        crop_h = max(1, sy2 - sy1)
        crop_canvas = np.zeros((crop_h, crop_s, 3), dtype=np.uint8)

        ix1 = max(0, sx1)
        iy1 = max(0, sy1)
        ix2 = min(w, sx2)
        iy2 = min(h, sy2)
        if ix2 > ix1 and iy2 > iy1:
            dx1 = ix1 - sx1
            dy1 = iy1 - sy1
            crop_canvas[dy1:dy1 + (iy2 - iy1), dx1:dx1 + (ix2 - ix1)] = rgb[iy1:iy2, ix1:ix2]

        if crop_h != target or crop_s != target:
            if cv2 is not None:
                interp = cv2.INTER_AREA if (target < crop_s or target < crop_h) else cv2.INTER_LANCZOS4
                resized = cv2.resize(crop_canvas, (target, target), interpolation=interp)
            else:
                t = torch.from_numpy(crop_canvas).permute(2, 0, 1).unsqueeze(0).float()
                t_res = torch.nn.functional.interpolate(
                    t, size=(target, target), mode="bilinear", align_corners=False, antialias=True
                )
                resized = t_res.squeeze(0).permute(1, 2, 0).clamp(0, 255).byte().numpy()
        else:
            resized = crop_canvas
        out_frames.append(resized)

    return out_frames


def extract_person_mask_frames(
    frames_rgb: List[np.ndarray],
    weights: Dict[str, Any],
) -> List[np.ndarray]:
    """
    Extracts a person/body silhouette mask per frame (for chunk_XX_person_mask.mp4 -> MASK [F, H, W]).
    Reuses an installed YOLO segmentation weight (e.g. person_yolov8m-seg.pt / yolo*-seg.pt).
    Falls back cleanly to YOLOX person bbox silhouette if no seg weight is installed.
    """
    if not frames_rgb:
        return []

    person_seg_pt = weights.get("person_seg_pt")
    if person_seg_pt and os.path.isfile(person_seg_pt) and YOLO is not None:
        model = None
        try:
            model = YOLO(person_seg_pt)
            out_frames: List[np.ndarray] = []
            for rgb in frames_rgb:
                h, w = rgb.shape[:2]
                mask = np.zeros((h, w), dtype=np.uint8)
                results = model.predict(rgb, verbose=False, conf=0.30, classes=[0])
                if results and getattr(results[0], "masks", None) is not None and results[0].masks.data is not None:
                    m_data = results[0].masks.data.detach().cpu().numpy()
                    if m_data.ndim == 3 and m_data.shape[0] > 0:
                        combined = np.max(m_data, axis=0)
                        if combined.shape[0] != h or combined.shape[1] != w:
                            if cv2 is not None:
                                combined = cv2.resize(combined.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
                            else:
                                t = torch.from_numpy(combined.astype(np.float32)).unsqueeze(0).unsqueeze(0)
                                combined = torch.nn.functional.interpolate(t, size=(h, w), mode="bilinear", align_corners=False)[0, 0].numpy()
                        mask = (np.clip(combined, 0.0, 1.0) * 255.0).astype(np.uint8)
                        if cv2 is not None:
                            mask = cv2.GaussianBlur(mask, (5, 5), 0)
                out_frames.append(np.stack([mask, mask, mask], axis=-1))
            return out_frames
        except Exception as e:
            print(f"[SSG Choreographer Warning] YOLO person-seg fallback ({os.path.basename(person_seg_pt)}): {e}")
        finally:
            if model is not None:
                del model
            _flush_vram()

    det_path = weights.get("dwpose_det")
    if det_path and ort is not None and cv2 is not None:
        print("[SSG Choreographer Warning] No YOLO *-seg.pt weight found for person_mask; using YOLOX person bbox silhouette fallback.")
        det_sess = None
        try:
            det_sess = _make_ort_session(det_path)
            if det_sess is not None:
                out_frames = []
                for rgb in frames_rgb:
                    h, w = rgb.shape[:2]
                    mask = np.zeros((h, w), dtype=np.uint8)
                    for (x1, y1, x2, y2) in _yolox_detect_persons(det_sess, rgb):
                        cv2.rectangle(mask, (int(x1), int(y1)), (int(x2), int(y2)), 255, -1)
                    if np.any(mask):
                        k = max(5, (min(h, w) // 48) | 1)
                        mask = cv2.GaussianBlur(mask, (k, k), 0)
                    out_frames.append(np.stack([mask, mask, mask], axis=-1))
                return out_frames
        except Exception as e:
            print(f"[SSG Choreographer Warning] YOLOX person bbox fallback failed: {e}")
        finally:
            if det_sess is not None:
                del det_sess
            _flush_vram()

    print("[SSG Choreographer Warning] No person segmentation or detection weight available for person_mask; outputting empty mask.")
    return [np.zeros((rgb.shape[0], rgb.shape[1], 3), dtype=np.uint8) for rgb in frames_rgb]
