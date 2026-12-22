# N.O.V.A. — Remediation 09.5 Report
## Hardware Monitoring & Resource Management

**Date:** 2026-12-22  
**Environment:** Windows 10 (`10.0.19045-SP0`), Python `3.12.10`, `apps/api/.venv` (`torch 2.16.0+cpu`, `psutil` not installed)  
**Safety Confirmation:** `EXP01`, existing RAG evaluation artefacts (`08D`–`08E.2`), and the real development database were not modified.

---

## 1. Real Hardware Detected on Development Machine

Captured via `app.services.hardware_service.collect_snapshot()`:

- **OS / Platform:** `Windows-10-10.0.19045-SP0`
- **CPU:** `Intel64 Family 6 Model 69 Stepping 1, GenuineIntel`, `4` logical cores (`physical_cores`, `utilization_percent`, `current_freq_mhz`, `max_freq_mhz`, `temperature_celsius` reported as `null` with `sensor_status: "unavailable_without_psutil"`)
- **Memory (`win32_global_memory_status`):** Total `8,507,502,592` bytes (~7.92 GiB), Available `1,148,264,448` bytes (~1.07 GiB), Used `7,359,238,144` bytes (~6.85 GiB), Utilization `86.0%`
- **Storage (`shutil.disk_usage`):** Total `255,430,148,096` bytes (~237.89 GiB), Used `233,943,740,416` bytes (~217.88 GiB), Available `21,486,407,680` bytes (~20.01 GiB), Utilization `91.6%`
- **GPU:** `torch_version: "2.16.0+cpu"`, `cuda_available: false`, `device_count: 0`, `status: "cpu_only_or_unsupported"`

---

## 2. Implementation Summary

### Backend
- **`apps/api/app/services/hardware_service.py`:**
  - Cross-platform telemetry collector using optional `psutil` when installed, with stdlib/OS fallbacks (Windows `GlobalMemoryStatusEx`, Linux `/proc/meminfo`, `shutil.disk_usage`, `torch.cuda`).
  - Bounded in-memory telemetry ring buffer (`deque(maxlen=120)`) to avoid high-frequency DB writes.
  - Strict device validation (`validate_device_choice`): supports `auto`, `cpu`, `cuda`; never silently falls back when `cuda` is explicitly requested without `allow_fallback=true`.
  - Conservative resource preflight estimator (`estimate_training_resources`): estimates fp32 model weights + AdamW optimizer/gradients (`3×`) + activation buffer with `1.25×` safety margin; rejects configs exceeding `90%` of available RAM or minimum disk space, and warns above `65%`.
- **`apps/api/app/api/routes/lab.py`:**
  - Enhanced `GET /api/v1/lab/system` (admin-only).
  - Added `GET /api/v1/lab/hardware/telemetry` (admin-only).
  - Added `GET /api/v1/lab/hardware/history?limit=` (admin-only).
  - Added `POST /api/v1/lab/hardware/preflight` (admin-only + CSRF via `_require_admin_csrf`).
  - No absolute filesystem paths or secrets are exposed.

### Frontend
- **`apps/web/src/pages/LabPage.tsx`:**
  - Added 10-second polling interval for the `training` view with clean `window.clearInterval` cleanup on unmount/section change.

---

## 3. Tests & Regression Results

- **New Phase 09.5 test suite:** `apps/api/tests/test_phase095_hardware.py` (4 tests covering real snapshot & history, device validation without silent fallback, preflight safety limits, and 401 admin auth enforcement).
- **Full backend pytest suite (`apps/api`):** `29 passed in 47.92s` (**exit code `0`**).
- **Frontend typecheck & build (`apps/web`):** `tsc -b` passed; `vite build` succeeded in `9.41s` (`1633 modules transformed`, **exit code `0`**).

---

## 4. Unsupported Telemetry & Recommendations

1. **Optional `psutil`:** Not installed in `apps/api/.venv`, so CPU utilization %, physical core count, clock frequency, temperatures, and per-process RSS are honestly reported as `null` / `unavailable_without_psutil`. Install `psutil` in production for full CPU and process-level metrics.
2. **GPU telemetry:** Host is CPU-only (`torch 2.16.0+cpu`). Optional `pynvml` can be added on NVIDIA hosts for GPU utilization %.
3. **Note on current dev host RAM:** Available RAM was ~1.07 GiB (`86%` used) during snapshot; keep local training configs small.
