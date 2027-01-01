# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: __init__.py
# Status: Zero-Touch Dynamic Module Autoloader, Multi-Deck Taxonomy Server, Persistent Stack API Provider & Runtime Model Matrix SSOT Server
# ==========================================================================

import os
import re
import sys
import glob
import hashlib
import hmac
import importlib
import json
import shutil
import torch
from aiohttp import web
try:
    import server
except ImportError:
    server = None

try:
    import folder_paths
except ImportError:
    folder_paths = None

current_dir = os.path.dirname(os.path.abspath(__file__))
core_dir = os.path.join(current_dir, "data", "core")

if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
if core_dir not in sys.path:
    sys.path.insert(0, core_dir)

from .data.core.ssg_safe_stdio import install_safe_stdio_guard

install_safe_stdio_guard()

def _bind_canonical_prompt_core():
    """Register one canonical ssg_prompt_core module instance across all Pack 2 import paths."""
    expected_path = os.path.realpath(os.path.join(core_dir, "ssg_prompt_core.py"))
    aliases = ["ssg_prompt_core", "data.core.ssg_prompt_core"]
    if __package__:
        aliases.insert(0, f"{__package__}.data.core.ssg_prompt_core")

    canonical = None
    for name in aliases:
        existing = sys.modules.get(name)
        existing_file = getattr(existing, "__file__", None)
        if existing is not None and isinstance(existing_file, str) and os.path.realpath(existing_file) == expected_path:
            canonical = existing
            break

    if canonical is None:
        canonical = importlib.import_module("ssg_prompt_core")

    for name in aliases:
        sys.modules[name] = canonical

    for name, mod_obj in list(sys.modules.items()):
        mod_file = getattr(mod_obj, "__file__", None)
        if isinstance(mod_file, str) and os.path.realpath(mod_file) == expected_path and mod_obj is not canonical:
            sys.modules[name] = canonical

    if __package__:
        core_pkg = sys.modules.get(f"{__package__}.data.core")
        if core_pkg is not None:
            setattr(core_pkg, "ssg_prompt_core", canonical)

    return canonical


_ssg_prompt_core = _bind_canonical_prompt_core()
SSG_MODULE_REGISTRY = _ssg_prompt_core.SSG_MODULE_REGISTRY
get_user_ssg_dir = _ssg_prompt_core.get_user_ssg_dir

from .data.core.ssg_model_matrix import get_all_specs_dict

# Guarantee dynamic API route discovery for Copycat
try:
    from .data.core import ssg_copycat_routes
except ImportError:
    try:
        import ssg_copycat_routes
    except ImportError:
        pass

# Guarantee dynamic API route discovery for Mobile Companion (/ssg/mobile) & Standalone BRB (/ssg/brb)
try:
    from .data.core import ssg_mobile_routes
except ImportError:
    try:
        import ssg_mobile_routes
    except ImportError:
        pass

# Guarantee dynamic API route discovery for Desktop Studio Control Deck (/ssg/studio)
try:
    from .data.core import ssg_studio_routes
except ImportError:
    try:
        import ssg_studio_routes
    except ImportError:
        pass

NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

AW_BLUE = "\033[38;2;0;225;255m"
AW_RESET = "\033[0m"
AW_BOLD = "\033[1m"

modules_dir = os.path.join(current_dir, "modules")
manuals_dir = os.path.join(current_dir, "data", "manuals")
assets_dir = os.path.join(current_dir, "data", "assets")

# ── Consolidated SSG Suite Provisioning (ComfyUI/user/ssg_suite/) ──
# Centralized single-root hierarchy for all SSG user data
ssg_suite_root = get_user_ssg_dir()
user_example_root = os.path.join(ssg_suite_root, "example")
user_stacks_root = os.path.join(ssg_suite_root, "stacks")
user_telemetry_root = os.path.join(ssg_suite_root, "telemetry")
user_dna_chars_root = os.path.join(ssg_suite_root, "dna_chars")

# Dedicated Persistent Storage for Copycat, Puppeteer & Choreographer Assets/Stacks
user_copycat_stacks = os.path.join(user_stacks_root, "copycat")
builtin_poses_dir = os.path.join(assets_dir, "poses")
user_poses_root = os.path.join(ssg_suite_root, "poses")
user_puppeteer_stacks = os.path.join(user_stacks_root, "puppeteer")
user_choreographer_cache = os.path.join(ssg_suite_root, "choreographer_cache")
user_puppeteer_thumbs = os.path.join(ssg_suite_root, "puppeteer_thumbs")

SSG_SUITE_PARENT_DIRS = (
    "telemetry",
    "stacks",
    "poses",
    "luts",
    "dna_chars",
    "choreographer_cache",
    "lora_audition",
    "puppeteer_thumbs",
    "example",
)

EXAMPLE_INSTRUCTIONS_TEXT = (
    "Spit Shine Custom Preview Image Instructions\n"
    "============================================\n"
    "\n"
    "To customize the preview image shown in Spit Shine, place a 1024x1024 or\n"
    "2048x2048 PNG named example.png in this folder.\n"
    "\n"
    "Leave this folder empty (or delete example.png) to fall back to the\n"
    "built-in default preview.\n"
)


def provision_ssg_suite_dirs(suite_root=None):
    """
    Eagerly creates core parent folders inside ComfyUI/user/ssg_suite/ on startup
    and seeds example/instructions.txt non-destructively if missing.
    Also triggers safe one-time migrations for assistant_config.json and puppeteer_thumbs/.
    """
    root = suite_root or get_user_ssg_dir()
    try:
        os.makedirs(root, exist_ok=True)
        for subdir in SSG_SUITE_PARENT_DIRS:
            os.makedirs(os.path.join(root, subdir), exist_ok=True)

        instructions_path = os.path.join(root, "example", "instructions.txt")
        if not os.path.exists(instructions_path):
            with open(instructions_path, "w", encoding="utf-8") as fh:
                fh.write(EXAMPLE_INSTRUCTIONS_TEXT)
    except Exception as e:
        print(f"{AW_BLUE}[SSG Smart Modules Warning]{AW_RESET} Could not provision user/ssg_suite folders: {e}")

    try:
        from .modules.assistant_engines.assistant_helpers import migrate_assistant_config_if_needed
        migrate_assistant_config_if_needed(suite_root=root)
    except Exception:
        pass

    try:
        from .data.core.ssg_puppeteer_memory import migrate_puppeteer_thumbs_if_needed
        migrate_puppeteer_thumbs_if_needed(suite_root=root)
    except Exception:
        pass


provision_ssg_suite_dirs(ssg_suite_root)

# Register native ComfyUI scheduler 'SSG Ideogram 4.6' before module sweep
try:
    from .modules.hmb_engines.ideogram_scheduler import register_ideogram46_scheduler
    register_ideogram46_scheduler()
except Exception as _ideogram_reg_err:
    print(f"{AW_BLUE}[SSG Smart Modules Warning]{AW_RESET} Could not register SSG Ideogram 4.6 scheduler: {_ideogram_reg_err}")


def resolve_stack_dir(stack_type, create: bool = False):
    """
    Dynamically resolves ComfyUI/user/ssg_suite/stacks/{stack_type}/ on demand,
    creating the directory lazily only when `create=True` (write operations).
    Sanitizes the module type slug to prevent directory traversal vulnerabilities.
    """
    clean_type = (stack_type or "general").lower().strip()
    safe_slug = "".join(c for c in clean_type if c.isalnum() or c in ("-", "_"))
    if not safe_slug:
        safe_slug = "general"

    target = os.path.join(get_user_ssg_dir(), "stacks", safe_slug)
    if create:
        os.makedirs(target, exist_ok=True)
    return target


def _resolve_jailed_json_file(root_dir: str, raw_name):
    """
    Validates a single JSON filename (rejecting null bytes, path separators,
    and '..' traversal tokens) and enforces realpath + commonpath containment
    inside root_dir before disk read/delete.
    Returns (real_file_path, None) on success or (None, error_message) on failure.
    """
    if not isinstance(raw_name, str):
        return None, "Invalid file name"
    clean = raw_name.strip()
    if not clean or "\x00" in clean or "/" in clean or "\\" in clean or ".." in clean:
        return None, "Invalid file name"
    base = os.path.basename(clean)
    if not base or base != clean or base in (".", ".."):
        return None, "Invalid file name"
    file_name = base if base.lower().endswith(".json") else f"{base}.json"
    real_root = os.path.realpath(root_dir)
    real_file = os.path.realpath(os.path.join(real_root, file_name))
    try:
        norm_root = os.path.normcase(real_root)
        norm_file = os.path.normcase(real_file)
        if os.path.commonpath([norm_root, norm_file]) != norm_root or norm_file == norm_root:
            return None, "Invalid file path"
        if os.path.normcase(os.path.dirname(real_file)) != norm_root:
            return None, "Invalid file path"
    except ValueError:
        return None, "Invalid file path"
    return real_file, None

loaded_modules_count = 0

# ==========================================================================
# 1. DYNAMIC DIRECTORY SWEEP & MODULE IMPORTATION
# ==========================================================================

if os.path.exists(modules_dir):
    module_files = glob.glob(os.path.join(modules_dir, "*.py"))
    for file_path in module_files:
        module_name = os.path.splitext(os.path.basename(file_path))[0]
        if module_name.startswith("__"):
            continue

        try:
            rel_import = f".modules.{module_name}"
            mod = importlib.import_module(rel_import, package=__name__)

            if hasattr(mod, "NODE_CLASS_MAPPINGS"):
                NODE_CLASS_MAPPINGS.update(mod.NODE_CLASS_MAPPINGS)

            if hasattr(mod, "NODE_DISPLAY_NAME_MAPPINGS"):
                NODE_DISPLAY_NAME_MAPPINGS.update(mod.NODE_DISPLAY_NAME_MAPPINGS)

            if hasattr(mod, "SSG_BUS_SCHEMA"):
                schema = getattr(mod, "SSG_BUS_SCHEMA")
                if isinstance(schema, dict) and "module_id" in schema:
                    SSG_MODULE_REGISTRY[schema["module_id"]] = schema

            loaded_modules_count += 1
        except Exception as e:
            print(f"{AW_BLUE}[SSG Modules Error]{AW_RESET} Failed to load module '{module_name}': {e}")

# ==========================================================================
# 2. BACKEND API ROUTE PROVISIONING
# ==========================================================================

def read_file_safely(path):
    if os.path.exists(path) and os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception as e:
            print(f"{AW_BLUE}[SSG Docs Warning]{AW_RESET} Could not read {path}: {e}")
    return None

_MANUAL_DISPLAY_TITLES = {
    "model_omnibus": "Model Omnibus",
    "lora_toolbox": "LoRA Toolbox",
    "lip_service": "Lip Service",
    "build_a_bae": "Build-a-Bae",
    "copycat": "Copycat",
    "puppeteer": "Puppeteer",
    "hold_my_beer": "Hold My Beer",
    "catfishin": "Catfishin'",
    "spit_shine": "Spit Shine",
    "mug_shot": "Mugshot",
    "money_shot": "Money Shot",
    "choreographer": "Choreographer",
    "mobile": "Mobile Companion",
    "mobile_companion": "Mobile Companion",
    "casting_couch": "Casting Couch",
    "smart_assistant": "Smart Assistant",
    "model_audition": "Model Audition",
    "lora_audition": "LoRA Audition",
}

SSG_MANUAL_TITLES = _MANUAL_DISPLAY_TITLES

_BRB_LOCKED_TITLE = "▓#%§$g @&d ¥%#tØn [CORRUPT]"
_BRB_UNLOCKED_TITLE = "The Big Red Button"
_CASTING_COUCH_LOCKED_TITLE = "¤@$%#n§▓%Ø@# [CORRUPT]"
_CASTING_COUCH_UNLOCKED_TITLE = "Casting Couch"

_MANUAL_UNLOCK_HASHES = {
    "brb": "538bac30e7c848c144a47affcdcccab64b722079f5b60747eb90fdb8b0c2482e",
    "casting_couch": "2be14ed45f981166a5df2a198d8680cf5af7d33f264fcd44d0cb1551b2e115b0",
}
_MANUAL_UNLOCK_FLAGS = {
    "brb": "brb_manual_unlocked",
    "casting_couch": "casting_couch_manual_unlocked",
}


def _read_brb_state_dict() -> dict:
    """Read big_red_button_state.json forgiving trailing commas; returns {} on missing/error."""
    state_path = os.path.join(get_user_ssg_dir(), "telemetry", "big_red_button_state.json")
    if not os.path.isfile(state_path):
        return {}
    try:
        with open(state_path, "r", encoding="utf-8", errors="ignore") as f:
            raw_text = f.read()
        sanitized = re.sub(r",\s*([\]}])", r"\1", raw_text)
        data = json.loads(sanitized)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _set_brb_state_flag(flag_key: str, value: bool) -> None:
    """Atomically set a boolean flag in big_red_button_state.json while preserving existing keys."""
    telemetry_dir = os.path.join(get_user_ssg_dir(), "telemetry")
    state_path = os.path.join(telemetry_dir, "big_red_button_state.json")
    os.makedirs(telemetry_dir, exist_ok=True)
    data = _read_brb_state_dict()
    data[flag_key] = bool(value)
    tmp_path = f"{state_path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp_path, state_path)


def is_brb_manual_unlocked() -> bool:
    """Read-only check of the BRB manual/easter-egg unlock flag in user/ssg_suite/telemetry/."""
    return _read_brb_state_dict().get("brb_manual_unlocked") is True


def is_casting_couch_manual_unlocked() -> bool:
    """Read-only check of the Casting Couch manual unlock flag in user/ssg_suite/telemetry/."""
    return _read_brb_state_dict().get("casting_couch_manual_unlocked") is True


def build_docs_payload() -> dict:
    brb_unlocked = is_brb_manual_unlocked()
    casting_couch_unlocked = is_casting_couch_manual_unlocked()
    payload = {
        "modules_readme": None,
        "modules_manual": None,
        "matrix_doc": None,
        "build_log": None,
        "brb_unlocked": brb_unlocked,
        "casting_couch_unlocked": casting_couch_unlocked,
        "modules": []
    }

    modules_readme_path = os.path.join(current_dir, "README.md")
    modules_manual_path = os.path.join(manuals_dir, "manual.md")
    matrix_doc_path = os.path.join(manuals_dir, "nethub_matrix.md")
    build_log_path = os.path.join(current_dir, "SSG_V4_COMPLETE_BUILD_LOG.md")

    payload["modules_readme"] = read_file_safely(modules_readme_path)
    payload["modules_manual"] = read_file_safely(modules_manual_path)
    payload["matrix_doc"] = read_file_safely(matrix_doc_path)
    payload["build_log"] = read_file_safely(build_log_path)

    if os.path.exists(manuals_dir) and os.path.isdir(manuals_dir):
        for entry in sorted(os.listdir(manuals_dir)):
            entry_path = os.path.join(manuals_dir, entry)

            # Subdirectory format: ./data/manuals/<module_name>/manual.md
            if os.path.isdir(entry_path):
                if entry == "brb":
                    decrypted_path = os.path.join(entry_path, "decrypted.md")
                    locked_path = os.path.join(entry_path, "manual.md")
                    if brb_unlocked:
                        manual_text = read_file_safely(decrypted_path) or read_file_safely(locked_path)
                        clean_title = _BRB_UNLOCKED_TITLE
                    else:
                        manual_text = read_file_safely(locked_path)
                        clean_title = _BRB_LOCKED_TITLE
                    payload["modules"].append({
                        "id": "brb",
                        "title": clean_title,
                        "manual": manual_text or "No manual provided.",
                        "locked": not brb_unlocked,
                    })
                    continue

                if entry == "casting_couch":
                    decrypted_path = os.path.join(entry_path, "decrypted.md")
                    locked_path = os.path.join(entry_path, "manual.md")
                    if casting_couch_unlocked:
                        manual_text = read_file_safely(decrypted_path) or read_file_safely(locked_path)
                        clean_title = _CASTING_COUCH_UNLOCKED_TITLE
                    else:
                        manual_text = read_file_safely(locked_path)
                        clean_title = _CASTING_COUCH_LOCKED_TITLE
                    payload["modules"].append({
                        "id": "casting_couch",
                        "title": clean_title,
                        "manual": manual_text or "No manual provided.",
                        "locked": not casting_couch_unlocked,
                    })
                    continue

                mod_manual_path = os.path.join(entry_path, "manual.md")
                manual_text = read_file_safely(mod_manual_path)

                if not manual_text:
                    legacy_readme_path = os.path.join(entry_path, "README.md")
                    manual_text = read_file_safely(legacy_readme_path)

                clean_title = _MANUAL_DISPLAY_TITLES.get(entry, entry.replace("_", " ").title())

                payload["modules"].append({
                    "id": entry,
                    "title": clean_title,
                    "manual": manual_text or "No manual provided."
                })
            # Flat format: ./data/manuals/<module_name>.md
            elif os.path.isfile(entry_path) and entry.lower().endswith(".md"):
                stem = os.path.splitext(entry)[0]
                if stem in ("manual", "nethub_matrix", "README"):
                    continue

                manual_text = read_file_safely(entry_path)
                clean_title = _MANUAL_DISPLAY_TITLES.get(stem, stem.replace("_", " ").title())

                payload["modules"].append({
                    "id": stem,
                    "title": clean_title,
                    "manual": manual_text or "No manual provided."
                })

    return payload


try:
    routes = server.PromptServer.instance.app.router

    # ── Core Manifest & Document Handlers ──

    async def handle_get_modules(request):
        return web.json_response(SSG_MODULE_REGISTRY)

    async def handle_get_capabilities(request):
        return web.json_response({
            "installed": True,
            "pack": "ComfyUI-SSG-Smart-Modules",
            "smart_assistant": "SSGSmartAssistant" in NODE_CLASS_MAPPINGS,
            "model_audition": "SSGModelAudition" in NODE_CLASS_MAPPINGS,
            "lora_audition": "SSGLoraAudition" in NODE_CLASS_MAPPINGS,
            "assistant_commands": "SSGSmartAssistant" in NODE_CLASS_MAPPINGS,
            "assistant_voice_url": "/ssg/assistant/voice",
            "modules": sorted(NODE_CLASS_MAPPINGS.keys()),
        })

    _MANUAL_ID_RE = re.compile(r"^[a-z0-9_]+$")

    async def handle_get_module_manual(request):
        manual_id = (request.match_info.get("manual_id") or "").strip().lower()
        if not _MANUAL_ID_RE.match(manual_id):
            return web.json_response({"error": "Invalid manual id"}, status=400)

        manuals_root = os.path.realpath(manuals_dir)
        entry_dir = os.path.realpath(os.path.join(manuals_root, manual_id))
        try:
            in_root = os.path.commonpath([manuals_root, entry_dir]) == manuals_root
        except ValueError:
            in_root = False

        if not in_root or os.path.dirname(entry_dir) != manuals_root or not os.path.isdir(entry_dir):
            return web.json_response({"error": f"Manual '{manual_id}' not found"}, status=404)

        locked = False
        if manual_id in ("brb", "casting_couch"):
            is_unlocked = (
                is_brb_manual_unlocked()
                if manual_id == "brb"
                else is_casting_couch_manual_unlocked()
            )
            locked = not is_unlocked
            if is_unlocked:
                target_path = os.path.realpath(os.path.join(entry_dir, "decrypted.md"))
                if not os.path.isfile(target_path):
                    target_path = os.path.realpath(os.path.join(entry_dir, "manual.md"))
                title = _BRB_UNLOCKED_TITLE if manual_id == "brb" else _CASTING_COUCH_UNLOCKED_TITLE
            else:
                target_path = os.path.realpath(os.path.join(entry_dir, "manual.md"))
                title = _BRB_LOCKED_TITLE if manual_id == "brb" else _CASTING_COUCH_LOCKED_TITLE
        else:
            target_path = os.path.realpath(os.path.join(entry_dir, "manual.md"))
            title = _MANUAL_DISPLAY_TITLES.get(manual_id, manual_id.replace("_", " ").title())

        try:
            target_in_root = (
                os.path.commonpath([manuals_root, target_path]) == manuals_root
                and os.path.commonpath([entry_dir, target_path]) == entry_dir
            )
        except ValueError:
            target_in_root = False

        if not target_in_root or not os.path.isfile(target_path):
            return web.json_response({"error": f"Manual '{manual_id}' not found"}, status=404)

        text = read_file_safely(target_path)
        if text is None:
            return web.json_response({"error": f"Manual '{manual_id}' not found"}, status=404)

        return web.json_response(
            {
                "id": manual_id,
                "title": title,
                "manual": text,
                "content": text,
                "locked": locked,
            },
            headers={"Cache-Control": "no-store"},
        )

    async def handle_unlock_manual(request):
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON payload."}, status=400)
        if not isinstance(body, dict):
            return web.json_response({"ok": False, "error": "Invalid JSON payload."}, status=400)

        manual_id = str(body.get("manual_id") or "").strip().lower()
        if manual_id not in _MANUAL_UNLOCK_HASHES:
            return web.json_response({"ok": False, "error": "Unknown manual id."}, status=400)

        raw_code = str(body.get("code") or "")
        normalized = re.sub(r"\s+", "", raw_code).upper()
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        expected = _MANUAL_UNLOCK_HASHES[manual_id]
        if not hmac.compare_digest(digest, expected):
            return web.json_response({"ok": False, "error": "Invalid decryption key."}, status=403)

        flag_key = _MANUAL_UNLOCK_FLAGS[manual_id]
        try:
            _set_brb_state_flag(flag_key, True)
        except Exception as e:
            print(f"{AW_BLUE}[SSG Modules Error]{AW_RESET} Failed to persist manual unlock state: {e}")
            return web.json_response({"ok": False, "error": "Failed to persist unlock state."}, status=500)

        entry_dir = os.path.join(manuals_dir, manual_id)
        decrypted_path = os.path.join(entry_dir, "decrypted.md")
        locked_path = os.path.join(entry_dir, "manual.md")
        manual_text = read_file_safely(decrypted_path) or read_file_safely(locked_path) or "No manual provided."
        title = _BRB_UNLOCKED_TITLE if manual_id == "brb" else _CASTING_COUCH_UNLOCKED_TITLE

        return web.json_response(
            {
                "ok": True,
                "manual_id": manual_id,
                "unlocked": True,
                "title": title,
                "manual": manual_text,
            },
            headers={"Cache-Control": "no-store"},
        )

    async def handle_get_docs_data(request):
        return web.json_response(build_docs_payload())

    async def handle_get_docs(request):
        fmt = str(request.query.get("format") or "").strip().lower()
        accept_hdr = str(request.headers.get("Accept") or "").lower()
        wants_html = (fmt != "json") and ("text/html" in accept_hdr)
        if wants_html:
            docs_html_path = os.path.join(current_dir, "data", "web_apps", "mobile", "docs.html")
            if os.path.isfile(docs_html_path):
                return web.FileResponse(docs_html_path, headers={"Cache-Control": "no-store"})
        return web.json_response(build_docs_payload())

    _BUILD_LOG_GROUP_RE = re.compile(r"^[a-z0-9_]+$")

    async def handle_get_build_log_group(request):
        group = (request.match_info.get("group") or "").strip()
        if not _BUILD_LOG_GROUP_RE.match(group):
            return web.json_response({"error": "Invalid build log group"}, status=400)

        logs_dir_cfg = os.path.join(get_user_ssg_dir(), "logs")
        if not os.path.isdir(logs_dir_cfg):
            return web.json_response({"error": f"Build log group '{group}' not found"}, status=404)

        logs_root = os.path.realpath(logs_dir_cfg)
        target_path = os.path.realpath(os.path.join(logs_root, f"{group}.md"))
        try:
            in_root = os.path.commonpath([logs_root, target_path]) == logs_root
        except ValueError:
            in_root = False

        if not in_root or os.path.dirname(target_path) != logs_root or not os.path.isfile(target_path):
            return web.json_response({"error": f"Build log group '{group}' not found"}, status=404)

        text = read_file_safely(target_path)
        if text is None:
            return web.json_response({"error": f"Build log group '{group}' not found"}, status=404)

        return web.json_response({"group": group, "content": text})

    async def handle_get_model_matrix(request):
        matrix_data = get_all_specs_dict()
        return web.json_response(matrix_data)

    # ── Example Image Handler (Spit Shine Calibration) ──

    async def handle_get_example_image(request):
        custom_img = os.path.join(get_user_ssg_dir(), "example", "example.png")
        if os.path.exists(custom_img) and os.path.isfile(custom_img):
            return web.FileResponse(custom_img)

        factory_img = os.path.join(assets_dir, "SSG_example.png")
        if os.path.exists(factory_img) and os.path.isfile(factory_img):
            return web.FileResponse(factory_img)

        return web.Response(status=404)

    # ── Master Stack API Handlers ──

    async def handle_get_stacks(request):
        stack_type = request.query.get("type", "general")
        target_dir = resolve_stack_dir(stack_type)

        files = []
        if os.path.exists(target_dir):
            for f in os.listdir(target_dir):
                if f.lower().endswith(".json"):
                    files.append(f)

        return web.json_response({"files": sorted(files)})

    async def handle_save_stack(request):
        try:
            data = await request.json()
            stack_type = data.get("type", "general")
            name = data.get("name")
            payload = data.get("data")
            allow_overwrite = data.get("overwrite", True)

            if not name or payload is None:
                return web.json_response({"error": "Missing stack name or payload"}, status=400)

            safe_name = "".join(c for c in name if c.isalnum() or c in (" ", "-", "_")).strip()
            if not safe_name:
                safe_name = "unnamed_stack"

            target_dir = resolve_stack_dir(stack_type, create=True)
            file_name = f"{safe_name}.json"
            file_path = os.path.join(target_dir, file_name)

            if os.path.exists(file_path) and not allow_overwrite:
                return web.json_response({
                    "error": f"File '{file_name}' already exists in {stack_type} stack.",
                    "exists": True
                }, status=409)

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=4)

            return web.json_response({"status": "success", "file": file_name})
        except Exception as e:
            print(f"{AW_BLUE}[SSG Modules Error]{AW_RESET} Failed to save stack: {e}")
            return web.json_response({"error": "Failed to save stack."}, status=500)

    async def handle_load_stack(request):
        stack_type = request.query.get("type", "general")
        name = request.query.get("name")

        if not name:
            return web.json_response({"error": "Missing stack name"}, status=400)

        target_dir = resolve_stack_dir(stack_type)
        file_path, err = _resolve_jailed_json_file(target_dir, name)
        if err:
            return web.json_response({"error": err}, status=400)

        if not os.path.isfile(file_path):
            return web.json_response({"error": "Stack file not found on disk"}, status=404)

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return web.json_response({"data": data})
        except Exception as e:
            print(f"{AW_BLUE}[SSG Modules Error]{AW_RESET} Failed to read stack file: {e}")
            return web.json_response({"error": "Failed to read stack file."}, status=500)

    # ── Character DNA API Handlers (Build-a-Bae / Lip Service Vault) ──

    async def handle_get_dna_chars(request):
        dna_root = os.path.join(get_user_ssg_dir(), "dna_chars")
        files = []
        if os.path.exists(dna_root):
            for f in os.listdir(dna_root):
                if f.lower().endswith(".json"):
                    files.append(f)
        return web.json_response({"files": sorted(files)})

    async def handle_get_build_a_bae_dna_list(request):
        dna_root = os.path.join(get_user_ssg_dir(), "dna_chars")
        dna_entries = []
        if os.path.exists(dna_root):
            for filepath in sorted(glob.glob(os.path.join(dna_root, "*.json"))):
                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        data = json.load(f)
                    stem = os.path.splitext(os.path.basename(filepath))[0]
                    name = (data.get("name") if isinstance(data, dict) else None) or stem
                    dna_dict = data.get("dna", {}) if isinstance(data, dict) else {}
                    b_sex = str(
                        (dna_dict.get("biological_sex") if isinstance(dna_dict, dict) else None)
                        or (data.get("biological_sex") if isinstance(data, dict) else None)
                        or (data.get("gender") if isinstance(data, dict) else None)
                        or ""
                    ).strip()
                    dna_entries.append({
                        "id": stem,
                        "name": name,
                        "gender": b_sex,
                        "sex": b_sex
                    })
                except Exception:
                    pass
        return web.json_response(dna_entries)

    async def handle_save_dna_char(request):
        try:
            data = await request.json()
            name = data.get("name")
            payload = data.get("data")
            if not name or payload is None:
                return web.json_response({"error": "Missing character name or payload"}, status=400)

            safe_name = "".join(c for c in name if c.isalnum() or c in (" ", "-", "_")).strip()
            if not safe_name:
                safe_name = "unnamed_bae"

            dna_root = os.path.join(get_user_ssg_dir(), "dna_chars")
            os.makedirs(dna_root, exist_ok=True)
            file_path = os.path.join(dna_root, f"{safe_name}.json")
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=4)

            return web.json_response({"status": "success", "file": f"{safe_name}.json"})
        except Exception as e:
            print(f"{AW_BLUE}[SSG Modules Error]{AW_RESET} Failed to save character DNA: {e}")
            return web.json_response({"error": "Failed to save character file."}, status=500)

    async def handle_load_dna_char(request):
        name = request.query.get("name")
        if not name:
            return web.json_response({"error": "Missing character name"}, status=400)

        dna_root = os.path.join(get_user_ssg_dir(), "dna_chars")
        file_path, err = _resolve_jailed_json_file(dna_root, name)
        if err:
            return web.json_response({"error": err}, status=400)

        if not os.path.isfile(file_path):
            return web.json_response({"error": "Character file not found on disk"}, status=404)

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return web.json_response({"data": data})
        except Exception as e:
            print(f"{AW_BLUE}[SSG Modules Error]{AW_RESET} Failed to read character DNA file: {e}")
            return web.json_response({"error": "Failed to read character file."}, status=500)

    async def handle_delete_dna_char(request):
        try:
            name = request.query.get("name")
            if not name:
                try:
                    data = await request.json()
                    if isinstance(data, dict):
                        name = data.get("name") or data.get("file") or data.get("id")
                except Exception:
                    name = None
            if not name:
                return web.json_response({"error": "Missing character name"}, status=400)

            dna_root = os.path.join(get_user_ssg_dir(), "dna_chars")
            file_path, err = _resolve_jailed_json_file(dna_root, str(name))
            if err:
                return web.json_response({"error": err}, status=400)

            if not os.path.isfile(file_path):
                return web.json_response({"error": "Character file not found on disk"}, status=404)

            file_name = os.path.basename(file_path)
            os.remove(file_path)
            return web.json_response({"status": "success", "deleted": file_name})
        except Exception as e:
            print(f"{AW_BLUE}[SSG Modules Error]{AW_RESET} Failed to delete character DNA file: {e}")
            return web.json_response({"error": "Failed to delete character file."}, status=500)

    # ── Route Registrations ──

    routes.add_get("/ssg/modules", handle_get_modules)
    routes.add_get("/ssg/modules/capabilities", handle_get_capabilities)
    routes.add_get("/ssg/modules/manual/{manual_id}", handle_get_module_manual)
    routes.add_post("/ssg/manuals/unlock", handle_unlock_manual)
    try:
        from .modules import smart_assistant as _ssg_sa_mod
        _ssg_sa_mod.register_assistant_routes(routes)
    except Exception as _sa_route_err:
        print(f"{AW_BLUE}[SSG Smart Assistant Warning]{AW_RESET} Could not register assistant routes: {_sa_route_err}")
    try:
        from .modules import model_audition as _ssg_aud_mod
        _ssg_aud_mod.register_audition_routes(routes)
    except Exception as _aud_route_err:
        print(f"{AW_BLUE}[SSG Model Audition Warning]{AW_RESET} Could not register audition routes: {_aud_route_err}")
    try:
        from .modules import lora_audition as _ssg_laud_mod
        _ssg_laud_mod.register_lora_audition_routes(routes)
    except Exception as _laud_route_err:
        print(f"{AW_BLUE}[SSG LoRA Audition Warning]{AW_RESET} Could not register lora audition routes: {_laud_route_err}")
    routes.add_get("/ssg/docs", handle_get_docs)
    routes.add_get("/ssg/docs/", handle_get_docs)
    routes.add_get("/ssg/docs/data", handle_get_docs_data)
    routes.add_get("/ssg/build_log/{group}", handle_get_build_log_group)
    routes.add_get("/ssg/matrix", handle_get_model_matrix)
    routes.add_get("/ssg/example_image", handle_get_example_image)

    routes.add_get("/ssg/stacks", handle_get_stacks)
    routes.add_post("/ssg/stacks/save", handle_save_stack)
    routes.add_get("/ssg/stacks/load", handle_load_stack)

    routes.add_get("/ssg/dna_chars", handle_get_dna_chars)
    routes.add_get("/api/ssg/dna_chars", handle_get_dna_chars)
    routes.add_get("/ssg/build_a_bae/dna_list", handle_get_build_a_bae_dna_list)
    routes.add_post("/ssg/dna_chars/save", handle_save_dna_char)
    routes.add_post("/api/ssg/dna_chars/save", handle_save_dna_char)
    routes.add_get("/ssg/dna_chars/load", handle_load_dna_char)
    routes.add_get("/api/ssg/dna_chars/load", handle_load_dna_char)
    routes.add_post("/ssg/dna_chars/delete", handle_delete_dna_char)
    routes.add_post("/api/ssg/dna_chars/delete", handle_delete_dna_char)
    routes.add_delete("/ssg/dna_chars/delete", handle_delete_dna_char)
    routes.add_delete("/api/ssg/dna_chars/delete", handle_delete_dna_char)

except Exception as e:
    print(f"{AW_BLUE}[SSG Modules Warning]{AW_RESET} Could not register SSG API routes: {e}")

# ==========================================================================
# 2B. SMART ASSISTANT DESIGN-MODE AUTO-SWAP HOOK (COMFYUI /prompt)
# ==========================================================================

_ssg_assistant_swap_hook_registered = False


def _trigger_assistant_design_mode_queue_swap():
    """
    Non-blocking helper: if Smart Assistant is in Design Mode (VRAM) with Auto-Swap enabled,
    unloads the large Design model (`keep_alive: 0`) and switches back to Run Mode before ComfyUI renders.
    Instant no-op when disabled, unmounted, or already in Run Mode.
    """
    try:
        from .modules import smart_assistant as _ssg_sa_mod
        return _ssg_sa_mod.on_comfy_prompt_queued()
    except Exception:
        return {"swapped": False}


def ssg_assistant_queue_swap_guard(json_data):
    """
    PromptServer on_prompt_handler hook: auto-swaps Smart Assistant Design Mode -> Run Mode
    on queue if enabled.
    """
    _trigger_assistant_design_mode_queue_swap()
    return json_data


@web.middleware
async def _ssg_assistant_queue_swap_middleware(request, handler):
    if request.method == "POST" and request.path in ("/prompt", "/api/prompt"):
        import asyncio
        swap_res = await asyncio.to_thread(_trigger_assistant_design_mode_queue_swap)
        did_swap = bool((swap_res or {}).get("swapped"))
        try:
            response = await handler(request)
        except Exception:
            if did_swap:
                try:
                    from .modules import smart_assistant as _ssg_sa_mod
                    await asyncio.to_thread(_ssg_sa_mod.on_comfy_idle, "prompt_submit_error")
                except Exception:
                    pass
            raise
        if getattr(response, "status", 200) >= 400:
            try:
                from .modules import smart_assistant as _ssg_sa_mod
                await asyncio.to_thread(
                    _ssg_sa_mod.get_assistant_supervisor().reconcile_queue_idle_bounce_back,
                    "prompt_rejected",
                )
            except Exception:
                pass
        return response
    return await handler(request)


def register_assistant_queue_swap_hook():
    global _ssg_assistant_swap_hook_registered
    if _ssg_assistant_swap_hook_registered:
        return
    try:
        server_inst = getattr(server, "PromptServer", None)
        inst = getattr(server_inst, "instance", None) if server_inst is not None else None
        if inst is None:
            return
        add_handler = getattr(inst, "add_on_prompt_handler", None)
        if callable(add_handler):
            add_handler(ssg_assistant_queue_swap_guard)
        app = getattr(inst, "app", None)
        if app is not None and not getattr(app, "frozen", False):
            if _ssg_assistant_queue_swap_middleware not in app.middlewares:
                app.middlewares.append(_ssg_assistant_queue_swap_middleware)
        _ssg_assistant_swap_hook_registered = True
    except Exception as e:
        print(f"{AW_BLUE}[SSG Smart Assistant Warning]{AW_RESET} Could not register queue swap hook: {e}")


register_assistant_queue_swap_hook()

def seed_default_example_input_image(src_path=None, input_dir=None):
    """
    Copies data/assets/SSG_example.png -> ComfyUI/input/SSG_example.png once if missing.
    Never overwrites an existing SSG_example.png and never crashes startup.
    """
    try:
        src = src_path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "assets", "SSG_example.png")
        if not os.path.isfile(src):
            return False

        target_dir = input_dir
        if not target_dir:
            if folder_paths is None or not hasattr(folder_paths, "get_input_directory"):
                return False
            target_dir = folder_paths.get_input_directory()
        if not target_dir:
            return False

        dst = os.path.join(target_dir, "SSG_example.png")
        if os.path.exists(dst):
            return False

        os.makedirs(target_dir, exist_ok=True)
        shutil.copy2(src, dst)
        print(f"{AW_BLUE}[SSG Smart Modules]{AW_RESET} Seeded default input image: SSG_example.png")
        return True
    except Exception as e:
        print(f"{AW_BLUE}[SSG Smart Modules Warning]{AW_RESET} Could not seed SSG_example.png: {e}")
        return False


seed_default_example_input_image()

# ==========================================================================
# 3. TERMINAL BOOT SEQUENCE TELEMETRY
# ==========================================================================

print(f"{AW_BLUE}=========================================================================={AW_RESET}")
print(f"{AW_BLUE}{AW_BOLD}SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE){AW_RESET}")
print(f"{AW_BLUE}Status: {loaded_modules_count} Zero-Wire Appliances ➔ {AW_BOLD}LOADED SUCCESSFULLY{AW_RESET}")
print(f"{AW_BLUE}\"Drop-in appliances with zero plumbing sprawl.\"{AW_RESET}")
print(f"{AW_BLUE}=========================================================================={AW_RESET}")

WEB_DIRECTORY = "./web"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
