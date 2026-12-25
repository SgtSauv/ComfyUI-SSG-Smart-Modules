# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/model_audition_engines/batch_runner.py
# Status: Medium-Grouped Thread-Safe Batch Runner, Session Archive & Singleton Accessor.
# ==========================================================================

from __future__ import annotations

import json
import os
import random
import threading
import traceback
import urllib.parse
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from .constants import (
    AW_BLUE,
    AW_RESET,
    CURATED_SEED_BANK,
    DEFAULT_MEDIA_KEYS,
    DEFAULT_SFW_PRESET_ID,
    _SAFE_SESSION_RE,
    _is_quarantined_rel_path,
    _normalize_rel_path,
    _sanitize_model_slug,
    get_audition_output_root,
    purge_vram_and_ram,
    server,
)
from .discovery import _resolve_checkpoint_root_and_path
from .lora_parser import parse_lora_audition_profile
from .pipeline import execute_five_module_audition_render
from .presets_and_prompts import resolve_preset_id, resolve_selected_media


class AuditionBatchManager:
    """
    Thread-safe controller executing medium-grouped audition passes:
      Pass 1 (01_photo): Photorealism across all selected models
      Pass 2 (02_3d):    3D CGI across all selected models
      Pass 3 (03_anime): Anime across all selected models
    Purges VRAM & System RAM between checkpoints and streams live progress.
    """

    def __init__(
        self,
        render_fn: Optional[Callable[..., Dict[str, Any]]] = None,
        purge_fn: Optional[Callable[[], Dict[str, bool]]] = None,
    ):
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None
        self._render_fn = render_fn or execute_five_module_audition_render
        self._purge_fn = purge_fn or purge_vram_and_ram
        self._state: Dict[str, Any] = {
            "running": False,
            "stopping": False,
            "status": "idle",
            "session_id": "",
            "session_dir": "",
            "completed": 0,
            "total": 0,
            "current_medium": "",
            "current_medium_label": "",
            "current_model": "",
            "seed": CURATED_SEED_BANK[0],
            "seed_locked": True,
            "nsfw_enabled": False,
            "preset_id": DEFAULT_SFW_PRESET_ID,
            "media": list(DEFAULT_MEDIA_KEYS),
            "lora_name": "None",
            "lora_strength": 1.0,
            "lora_triggers": [],
            "positive_prompt": "",
            "negative_prompt": "",
            "models": [],
            "results": [],
            "errors": [],
            "started_at": None,
            "finished_at": None,
        }

    def _broadcast_progress(self, event_type: str = "progress", extra: Optional[Dict[str, Any]] = None) -> None:
        if server is None or getattr(server, "PromptServer", None) is None:
            return
        inst = getattr(server.PromptServer, "instance", None)
        if inst is None or not hasattr(inst, "send_sync"):
            return
        payload = self.get_status(include_sessions=False)
        payload["event"] = event_type
        if isinstance(extra, dict):
            payload.update(extra)
        try:
            inst.send_sync("ssg_audition_progress", payload)
        except Exception:
            pass

    def _persist_session_manifest(self) -> None:
        with self._lock:
            session_dir = str(self._state.get("session_dir") or "")
            if not session_dir:
                return
            manifest = {
                "session_id": self._state.get("session_id"),
                "status": self._state.get("status"),
                "seed": self._state.get("seed"),
                "seed_locked": bool(self._state.get("seed_locked", True)),
                "nsfw_enabled": bool(self._state.get("nsfw_enabled", False)),
                "preset_id": self._state.get("preset_id", DEFAULT_SFW_PRESET_ID),
                "media": list(self._state.get("media") or DEFAULT_MEDIA_KEYS),
                "lora_name": self._state.get("lora_name"),
                "lora_strength": self._state.get("lora_strength"),
                "lora_triggers": list(self._state.get("lora_triggers") or []),
                "positive_prompt": self._state.get("positive_prompt"),
                "negative_prompt": self._state.get("negative_prompt"),
                "models": list(self._state.get("models") or []),
                "completed": int(self._state.get("completed", 0)),
                "total": int(self._state.get("total", 0)),
                "results": list(self._state.get("results") or []),
                "errors": list(self._state.get("errors") or []),
                "started_at": self._state.get("started_at"),
                "finished_at": self._state.get("finished_at"),
            }
        try:
            os.makedirs(session_dir, exist_ok=True)
            manifest_path = os.path.join(session_dir, "session_manifest.json")
            tmp_path = f"{manifest_path}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=2, ensure_ascii=False)
            os.replace(tmp_path, manifest_path)
        except Exception as exc:
            print(f"{AW_BLUE}[SSG Model Audition]{AW_RESET} Could not save session manifest: {exc}")

    def list_sessions(self) -> List[Dict[str, Any]]:
        root = get_audition_output_root(create=False)
        if not os.path.isdir(root):
            return []
        sessions: List[Dict[str, Any]] = []
        for entry in sorted(os.listdir(root), reverse=True):
            s_dir = os.path.join(root, entry)
            if not os.path.isdir(s_dir) or not _SAFE_SESSION_RE.match(entry):
                continue
            m_path = os.path.join(s_dir, "session_manifest.json")
            if os.path.isfile(m_path):
                try:
                    with open(m_path, "r", encoding="utf-8", errors="ignore") as f:
                        mdata = json.load(f)
                    if isinstance(mdata, dict):
                        sessions.append({
                            "session_id": entry,
                            "status": mdata.get("status", "completed"),
                            "seed": mdata.get("seed", 0),
                            "lora_name": mdata.get("lora_name", "None"),
                            "model_count": len(mdata.get("models") or []),
                            "result_count": len(mdata.get("results") or []),
                            "started_at": mdata.get("started_at"),
                        })
                        continue
                except Exception:
                    pass
            pngs = [f for f in os.listdir(s_dir) if f.lower().endswith(".png")]
            sessions.append({
                "session_id": entry,
                "status": "saved",
                "seed": 0,
                "lora_name": "None",
                "model_count": 0,
                "result_count": len(pngs),
                "started_at": entry,
            })
        return sessions[:30]

    def load_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        clean_sid = str(session_id or "").strip()
        if not clean_sid or not _SAFE_SESSION_RE.match(clean_sid):
            return None
        s_dir = os.path.join(get_audition_output_root(create=False), clean_sid)
        if not os.path.isdir(s_dir):
            return None
        m_path = os.path.join(s_dir, "session_manifest.json")
        if os.path.isfile(m_path):
            try:
                with open(m_path, "r", encoding="utf-8", errors="ignore") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return None

    def get_status(self, include_sessions: bool = True) -> Dict[str, Any]:
        with self._lock:
            snap = dict(self._state)
            snap["models"] = list(self._state.get("models") or [])
            snap["results"] = list(self._state.get("results") or [])
            snap["errors"] = list(self._state.get("errors") or [])
            snap["lora_triggers"] = list(self._state.get("lora_triggers") or [])
        if include_sessions:
            snap["sessions"] = self.list_sessions()
        return snap

    def mark_quarantined(self, rel_paths: List[str]) -> None:
        qset = {_normalize_rel_path(p).lower() for p in (rel_paths or []) if p}
        if not qset:
            return
        with self._lock:
            self._state["results"] = [
                r for r in (self._state.get("results") or [])
                if _normalize_rel_path(r.get("rel_path", "")).lower() not in qset
            ]
            self._state["models"] = [
                m for m in (self._state.get("models") or [])
                if _normalize_rel_path(m).lower() not in qset
            ]
        self._persist_session_manifest()
        self._broadcast_progress("quarantined", {"quarantined_models": list(rel_paths)})

    def start_run(
        self,
        models: List[str],
        lora_name: str = "None",
        lora_strength: Optional[float] = None,
        seed: Optional[int] = None,
        seed_locked: bool = True,
        nsfw_enabled: bool = False,
        preset_id: Optional[str] = None,
        media: Optional[List[str]] = None,
        positive_prompt: str = "",
        negative_prompt: str = "",
        width: Optional[int] = None,
        height: Optional[int] = None,
        blocking: bool = False,
    ) -> Dict[str, Any]:
        clean_models: List[str] = []
        seen = set()
        for m in (models or []):
            rel = _normalize_rel_path(m)
            if rel and rel != "None" and not _is_quarantined_rel_path(rel) and rel.lower() not in seen:
                seen.add(rel.lower())
                clean_models.append(rel)

        if not clean_models:
            return {"ok": False, "error": "Select at least one checkpoint to audition."}

        selected_media = resolve_selected_media(media)
        eff_preset_id = resolve_preset_id(preset_id, nsfw_enabled=bool(nsfw_enabled))
        if bool(seed_locked) and seed is not None:
            eff_seed = max(0, int(seed))
        elif not bool(seed_locked):
            eff_seed = random.randint(1, 2147483647)
        else:
            eff_seed = CURATED_SEED_BANK[0]

        with self._lock:
            if self._state.get("running"):
                return {"ok": False, "error": "An audition batch is already running."}

            session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
            session_dir = os.path.join(get_audition_output_root(create=True), session_id)
            os.makedirs(session_dir, exist_ok=True)

            clean_lora = _normalize_rel_path(lora_name) or "None"
            lora_meta = parse_lora_audition_profile(clean_lora, nsfw_enabled=bool(nsfw_enabled)) if clean_lora != "None" else {
                "triggers": [], "recommended_strength": 1.0,
            }
            lora_triggers = list(lora_meta.get("triggers") or [])
            eff_lora_str = float(lora_meta.get("recommended_strength", 1.0)) if lora_strength is None else float(lora_strength)

            self._stop_event.clear()
            self._state.update({
                "running": True,
                "stopping": False,
                "status": "running",
                "session_id": session_id,
                "session_dir": session_dir,
                "completed": 0,
                "total": len(clean_models) * len(selected_media),
                "current_medium": selected_media[0]["key"],
                "current_medium_label": selected_media[0]["label"],
                "current_model": clean_models[0],
                "seed": eff_seed,
                "seed_locked": bool(seed_locked),
                "nsfw_enabled": bool(nsfw_enabled),
                "preset_id": eff_preset_id,
                "media": [m["key"] for m in selected_media],
                "lora_name": clean_lora,
                "lora_strength": eff_lora_str,
                "lora_triggers": lora_triggers,
                "positive_prompt": str(positive_prompt or ""),
                "negative_prompt": str(negative_prompt or ""),
                "models": list(clean_models),
                "results": [],
                "errors": [],
                "started_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "finished_at": None,
            })

        self._persist_session_manifest()
        self._broadcast_progress("started")

        run_kwargs = {
            "models": clean_models,
            "selected_media": selected_media,
            "session_id": session_id,
            "session_dir": session_dir,
            "lora_name": clean_lora,
            "lora_strength": eff_lora_str,
            "lora_triggers": lora_triggers,
            "seed": eff_seed,
            "nsfw_enabled": bool(nsfw_enabled),
            "preset_id": eff_preset_id,
            "positive_prompt": str(positive_prompt or ""),
            "negative_prompt": str(negative_prompt or ""),
            "width": width,
            "height": height,
        }

        if blocking:
            self._run_worker(**run_kwargs)
            return {"ok": True, "session_id": session_id, "status": self.get_status(include_sessions=False)}

        worker = threading.Thread(target=self._run_worker, kwargs=run_kwargs, name="SSGModelAuditionWorker", daemon=True)
        self._worker = worker
        worker.start()
        return {"ok": True, "session_id": session_id, "status": self.get_status(include_sessions=False)}

    def stop_run(self) -> Dict[str, Any]:
        with self._lock:
            if not self._state.get("running"):
                return {"ok": True, "status": "idle", "message": "No audition batch currently running."}
            self._stop_event.set()
            self._state["stopping"] = True
            self._state["status"] = "stopping"
        self._broadcast_progress("stopping")
        return {"ok": True, "status": "stopping"}

    def _run_worker(
        self,
        models: List[str],
        selected_media: List[Dict[str, str]],
        session_id: str,
        session_dir: str,
        lora_name: str,
        lora_strength: float,
        lora_triggers: List[str],
        seed: int,
        nsfw_enabled: bool,
        preset_id: str,
        positive_prompt: str,
        negative_prompt: str,
        width: Optional[int],
        height: Optional[int],
    ) -> None:
        stopped_early = False
        try:
            # Medium-Grouped Execution Order across selected subset of [Raw, Photo, 3D CGI, Anime]
            for medium_spec in selected_media:
                if self._stop_event.is_set():
                    stopped_early = True
                    break

                for idx, model_rel in enumerate(models, start=1):
                    if self._stop_event.is_set():
                        stopped_early = True
                        break

                    clean_slug = _sanitize_model_slug(model_rel)
                    clean_name = os.path.splitext(os.path.basename(model_rel))[0]
                    folder = os.path.dirname(model_rel) or "(Root)"
                    filename = f"{medium_spec['prefix']}__{idx:02d}__{clean_slug}.png"
                    dest_path = os.path.join(session_dir, filename)

                    _root, abs_ckpt = _resolve_checkpoint_root_and_path(model_rel)
                    size_bytes = 0
                    if abs_ckpt and os.path.isfile(abs_ckpt):
                        try:
                            size_bytes = int(os.path.getsize(abs_ckpt))
                        except OSError:
                            size_bytes = 0

                    with self._lock:
                        self._state["current_medium"] = medium_spec["key"]
                        self._state["current_medium_label"] = medium_spec["label"]
                        self._state["current_model"] = model_rel
                    self._broadcast_progress("rendering")

                    try:
                        render_info = self._render_fn(
                            model_rel_path=model_rel,
                            medium_spec=medium_spec,
                            seed=int(seed),
                            positive_prompt=positive_prompt,
                            negative_prompt=negative_prompt,
                            dest_path=dest_path,
                            lora_name=lora_name,
                            lora_strength=lora_strength,
                            lora_triggers=lora_triggers,
                            width_override=width,
                            height_override=height,
                            preset_id=preset_id,
                            nsfw_enabled=bool(nsfw_enabled),
                        )
                        result_card = {
                            "session_id": session_id,
                            "medium": medium_spec["key"],
                            "medium_prefix": medium_spec["prefix"],
                            "medium_label": medium_spec["label"],
                            "index": idx,
                            "rel_path": model_rel,
                            "folder": folder,
                            "clean_name": clean_name,
                            "size_bytes": size_bytes,
                            "size_gb": round(size_bytes / float(1024 ** 3), 2),
                            "seed": int(seed),
                            "preset_id": preset_id,
                            "nsfw_enabled": bool(nsfw_enabled),
                            "filename": filename,
                            "image_url": (
                                f"/ssg/audition/image?session={urllib.parse.quote(session_id)}"
                                f"&file={urllib.parse.quote(filename)}"
                            ),
                            "family_key": render_info.get("family_key", ""),
                            "settings_source": render_info.get("settings_source", "matrix"),
                            "width": render_info.get("width", width or 0),
                            "height": render_info.get("height", height or 0),
                            "steps": render_info.get("steps", 0),
                            "cfg": render_info.get("cfg", 0.0),
                            "sampler": render_info.get("sampler", ""),
                            "scheduler": render_info.get("scheduler", ""),
                            "render_seconds": render_info.get("render_seconds", 0.0),
                        }
                        with self._lock:
                            self._state["results"].append(result_card)
                            self._state["completed"] = int(self._state.get("completed", 0)) + 1
                    except Exception as exc:
                        err_msg = f"[{medium_spec['label']} | {clean_name}] {exc}"
                        print(f"{AW_BLUE}[SSG Model Audition Error]{AW_RESET} {err_msg}\n{traceback.format_exc()}")
                        with self._lock:
                            self._state["errors"].append(err_msg)
                            self._state["completed"] = int(self._state.get("completed", 0)) + 1
                    finally:
                        # Explicit VRAM & System RAM purge between every checkpoint switch
                        self._purge_fn()

                    self._persist_session_manifest()
                    self._broadcast_progress("rendered")
        finally:
            self._purge_fn()
            with self._lock:
                self._state["running"] = False
                self._state["stopping"] = False
                self._state["status"] = "stopped" if stopped_early else "completed"
                self._state["finished_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._persist_session_manifest()
            self._broadcast_progress("finished")


_AUDITION_MANAGER: Optional[AuditionBatchManager] = None
_AUDITION_MANAGER_LOCK = threading.Lock()


def get_audition_manager() -> AuditionBatchManager:
    global _AUDITION_MANAGER
    if _AUDITION_MANAGER is None:
        with _AUDITION_MANAGER_LOCK:
            if _AUDITION_MANAGER is None:
                _AUDITION_MANAGER = AuditionBatchManager()
    return _AUDITION_MANAGER
