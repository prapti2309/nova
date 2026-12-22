"""Cross-platform hardware telemetry and resource preflight service (Phase 09.5).

Uses optional `psutil` when installed and falls back cleanly to stdlib + OS APIs
(Windows GlobalMemoryStatusEx / Linux /proc/meminfo / shutil.disk_usage / torch).
Never fabricates GPU metrics or sensor values, and never exposes absolute paths.
"""
from __future__ import annotations

import ctypes
import os
import platform
import shutil
import sys
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_HISTORY: deque[dict[str, Any]] = deque(maxlen=120)


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _try_psutil():
    try:
        import psutil  # type: ignore
        return psutil
    except ImportError:
        return None


def _windows_memory() -> dict[str, Any] | None:
    if sys.platform != "win32":
        return None

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
        return None
    total = int(stat.ullTotalPhys)
    avail = int(stat.ullAvailPhys)
    used = max(0, total - avail)
    return {
        "total_bytes": total,
        "available_bytes": avail,
        "used_bytes": used,
        "utilization_percent": float(stat.dwMemoryLoad),
        "source": "win32_global_memory_status",
    }


def _linux_memory() -> dict[str, Any] | None:
    p = Path("/proc/meminfo")
    if not p.is_file():
        return None
    try:
        vals: dict[str, int] = {}
        for line in p.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                vals[parts[0].rstrip(":")] = int(parts[1]) * 1024
        total = vals.get("MemTotal")
        avail = vals.get("MemAvailable", vals.get("MemFree"))
        if not total or avail is None:
            return None
        used = max(0, total - avail)
        return {
            "total_bytes": total,
            "available_bytes": avail,
            "used_bytes": used,
            "utilization_percent": round((used / total) * 100.0, 1),
            "source": "proc_meminfo",
        }
    except OSError:
        return None


def _dir_size_bytes(path: Path) -> int | None:
    if not path.is_dir():
        return 0
    total = 0
    try:
        for root, _, files in os.walk(path):
            for name in files:
                fp = Path(root) / name
                try:
                    total += fp.stat().st_size
                except OSError:
                    continue
        return total
    except OSError:
        return None


def collect_cpu_telemetry() -> dict[str, Any]:
    psutil = _try_psutil()
    data: dict[str, Any] = {
        "processor": platform.processor() or None,
        "logical_cores": os.cpu_count(),
        "physical_cores": None,
        "utilization_percent": None,
        "current_freq_mhz": None,
        "max_freq_mhz": None,
        "temperature_celsius": None,
        "sensor_status": "unavailable_without_psutil",
    }
    if psutil is not None:
        try:
            data["physical_cores"] = psutil.cpu_count(logical=False)
            data["utilization_percent"] = psutil.cpu_percent(interval=0.0)
            freq = psutil.cpu_freq()
            if freq:
                data["current_freq_mhz"] = round(freq.current, 1)
                data["max_freq_mhz"] = round(freq.max, 1) if freq.max else None
            data["sensor_status"] = "ok"
        except Exception as exc:
            data["sensor_status"] = f"error:{type(exc).__name__}"
        try:
            temps = getattr(psutil, "sensors_temperatures", lambda: {})()
            if temps:
                first = next(iter(temps.values()), [])
                if first:
                    data["temperature_celsius"] = getattr(first[0], "current", None)
        except Exception:
            data["temperature_celsius"] = None
    return data


def collect_memory_telemetry() -> dict[str, Any]:
    psutil = _try_psutil()
    if psutil is not None:
        try:
            vm = psutil.virtual_memory()
            proc_rss = psutil.Process(os.getpid()).memory_info().rss
            return {
                "total_bytes": int(vm.total),
                "available_bytes": int(vm.available),
                "used_bytes": int(vm.used),
                "utilization_percent": float(vm.percent),
                "api_process_rss_bytes": int(proc_rss),
                "source": "psutil",
            }
        except Exception as exc:
            return {"source": f"error:{type(exc).__name__}", "utilization_percent": None}

    mem = _windows_memory() or _linux_memory()
    if mem is not None:
        mem["api_process_rss_bytes"] = None
        return mem
    return {
        "total_bytes": None,
        "available_bytes": None,
        "used_bytes": None,
        "utilization_percent": None,
        "api_process_rss_bytes": None,
        "source": "unavailable",
    }


def collect_storage_telemetry(api_root: Path, dataset_dir: Path, checkpoint_dir: Path) -> dict[str, Any]:
    try:
        du = shutil.disk_usage(api_root)
        total, used, free = int(du.total), int(du.used), int(du.free)
        util = round((used / total) * 100.0, 1) if total > 0 else None
    except OSError as exc:
        return {"source": f"error:{type(exc).__name__}", "utilization_percent": None}
    return {
        "total_bytes": total,
        "used_bytes": used,
        "available_bytes": free,
        "utilization_percent": util,
        "dataset_storage_bytes": _dir_size_bytes(dataset_dir),
        "checkpoint_storage_bytes": _dir_size_bytes(checkpoint_dir),
        "source": "shutil.disk_usage",
    }


def collect_gpu_telemetry() -> dict[str, Any]:
    try:
        import torch

        cuda_ok = bool(torch.cuda.is_available())
        info: dict[str, Any] = {
            "torch_version": torch.__version__,
            "cuda_available": cuda_ok,
            "cuda_version": getattr(torch.version, "cuda", None),
            "device_count": int(torch.cuda.device_count()) if cuda_ok else 0,
            "devices": [],
            "status": "cuda_ready" if cuda_ok else "cpu_only_or_unsupported",
        }
        if cuda_ok:
            for idx in range(info["device_count"]):
                props = torch.cuda.get_device_properties(idx)
                free_b, total_b = torch.cuda.mem_get_info(idx)
                info["devices"].append(
                    {
                        "index": idx,
                        "name": props.name,
                        "total_memory_bytes": int(total_b),
                        "available_memory_bytes": int(free_b),
                        "utilization_percent": None,
                    }
                )
        return info
    except ImportError:
        return {
            "torch_version": None,
            "cuda_available": False,
            "cuda_version": None,
            "device_count": 0,
            "devices": [],
            "status": "torch_not_installed",
        }


def collect_snapshot(api_root: Path, dataset_dir: Path, checkpoint_dir: Path, record_history: bool = True) -> dict[str, Any]:
    snap = {
        "timestamp": _utc(),
        "host": {
            "os": platform.system(),
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "api_pid": os.getpid(),
        },
        "cpu": collect_cpu_telemetry(),
        "memory": collect_memory_telemetry(),
        "storage": collect_storage_telemetry(api_root, dataset_dir, checkpoint_dir),
        "gpu": collect_gpu_telemetry(),
        "optional_dependencies": {
            "psutil_installed": _try_psutil() is not None,
        },
    }
    if record_history:
        _HISTORY.append(
            {
                "timestamp": snap["timestamp"],
                "cpu_percent": snap["cpu"]["utilization_percent"],
                "memory_percent": snap["memory"]["utilization_percent"],
                "storage_percent": snap["storage"]["utilization_percent"],
                "cuda_available": snap["gpu"]["cuda_available"],
            }
        )
    return snap


def get_history(limit: int = 60) -> list[dict[str, Any]]:
    items = list(_HISTORY)
    return items[-max(1, min(limit, 120)):]


def validate_device_choice(requested: str, cuda_available: bool, allow_fallback: bool = False) -> dict[str, Any]:
    req = (requested or "auto").strip().lower()
    if req not in ("auto", "cpu", "cuda"):
        return {"valid": False, "selected_device": None, "reason": f"Unsupported device '{requested}'. Use 'auto', 'cpu', or 'cuda'."}
    if req == "auto":
        return {"valid": True, "selected_device": "cuda" if cuda_available else "cpu", "fallback_used": False, "reason": None}
    if req == "cpu":
        return {"valid": True, "selected_device": "cpu", "fallback_used": False, "reason": None}
    if cuda_available:
        return {"valid": True, "selected_device": "cuda", "fallback_used": False, "reason": None}
    if allow_fallback:
        return {"valid": True, "selected_device": "cpu", "fallback_used": True, "reason": "CUDA unavailable; explicit fallback to CPU permitted."}
    return {"valid": False, "selected_device": None, "fallback_used": False, "reason": "CUDA requested but unavailable, and fallback is disabled."}


def estimate_training_resources(
    *,
    param_count: int,
    batch_size: int,
    context_length: int,
    grad_accum_steps: int,
    requested_device: str,
    allow_fallback: bool,
    snapshot: dict[str, Any],
) -> dict[str, Any]:
    """Conservative heuristic estimate (never claimed as exact consumption)."""
    bytes_per_param = 4  # fp32 baseline
    model_bytes = param_count * bytes_per_param
    # AdamW keeps momentum + variance (2x) + gradients (1x)
    optimizer_bytes = model_bytes * 3
    activation_bytes = batch_size * context_length * 1024  # conservative buffer
    estimated_total_bytes = int((model_bytes + optimizer_bytes + activation_bytes) * 1.25)

    avail_ram = snapshot.get("memory", {}).get("available_bytes")
    avail_disk = snapshot.get("storage", {}).get("available_bytes")
    cuda_ok = bool(snapshot.get("gpu", {}).get("cuda_available"))

    dev = validate_device_choice(requested_device, cuda_ok, allow_fallback=allow_fallback)
    warnings: list[str] = []
    errors: list[str] = []

    if not dev["valid"]:
        errors.append(dev["reason"])
    elif dev.get("fallback_used"):
        warnings.append(dev["reason"])

    if avail_ram is not None:
        if estimated_total_bytes > int(avail_ram * 0.90):
            errors.append("Estimated memory exceeds 90% of currently available RAM safety limit.")
        elif estimated_total_bytes > int(avail_ram * 0.65):
            warnings.append("Estimated memory exceeds 65% of currently available RAM.")
    else:
        warnings.append("Available RAM telemetry unavailable; cannot enforce RAM safety limit.")

    min_disk = max(model_bytes * 4, 256 * 1024 * 1024)
    if avail_disk is not None and avail_disk < min_disk:
        errors.append("Insufficient free disk space for safe checkpointing.")

    if batch_size * grad_accum_steps >= 64:
        warnings.append("Large effective batch size may increase CPU training latency significantly.")

    return {
        "safe_to_start": len(errors) == 0,
        "estimate_disclaimer": "Conservative heuristic estimate; actual runtime memory may differ.",
        "device": dev,
        "estimates_bytes": {
            "model_weights": model_bytes,
            "optimizer_and_grads": optimizer_bytes,
            "activations_buffer": activation_bytes,
            "total_with_margin": estimated_total_bytes,
        },
        "available_bytes": {
            "ram": avail_ram,
            "disk": avail_disk,
        },
        "warnings": warnings,
        "errors": errors,
    }
