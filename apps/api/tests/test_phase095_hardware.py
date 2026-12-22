"""Phase 09.5 Hardware Monitoring & Resource Management tests."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.services.hardware_service import (
    collect_snapshot,
    estimate_training_resources,
    get_history,
    validate_device_choice,
)


def test_real_hardware_snapshot_and_history():
    api_root = Path(__file__).resolve().parents[1]
    snap = collect_snapshot(api_root, api_root / "data" / "lab_datasets", api_root.parent / "inference" / "experiments")
    assert snap["cpu"]["logical_cores"] is not None and snap["cpu"]["logical_cores"] >= 1
    assert snap["storage"]["total_bytes"] is not None and snap["storage"]["total_bytes"] > 0
    assert snap["storage"]["available_bytes"] is not None and snap["storage"]["available_bytes"] > 0
    assert "cuda_available" in snap["gpu"]
    assert snap["memory"]["total_bytes"] is not None and snap["memory"]["total_bytes"] > 0
    assert len(get_history(10)) >= 1


def test_device_validation_never_silently_falls_back():
    assert validate_device_choice("auto", cuda_available=False)["selected_device"] == "cpu"
    assert validate_device_choice("auto", cuda_available=True)["selected_device"] == "cuda"
    assert validate_device_choice("cpu", cuda_available=True)["selected_device"] == "cpu"

    no_fb = validate_device_choice("cuda", cuda_available=False, allow_fallback=False)
    assert no_fb["valid"] is False
    assert no_fb["selected_device"] is None

    with_fb = validate_device_choice("cuda", cuda_available=False, allow_fallback=True)
    assert with_fb["valid"] is True
    assert with_fb["selected_device"] == "cpu"
    assert with_fb["fallback_used"] is True


def test_resource_preflight_rejects_oversized_and_allows_small():
    snap = {
        "memory": {"available_bytes": 4 * 1024 ** 3},
        "storage": {"available_bytes": 10 * 1024 ** 3},
        "gpu": {"cuda_available": False},
    }
    small = estimate_training_resources(
        param_count=114_752,
        batch_size=2,
        context_length=64,
        grad_accum_steps=2,
        requested_device="cpu",
        allow_fallback=False,
        snapshot=snap,
    )
    assert small["safe_to_start"] is True
    assert small["errors"] == []

    huge = estimate_training_resources(
        param_count=2_000_000_000,
        batch_size=4,
        context_length=2048,
        grad_accum_steps=4,
        requested_device="cpu",
        allow_fallback=False,
        snapshot=snap,
    )
    assert huge["safe_to_start"] is False
    assert len(huge["errors"]) >= 1


def test_hardware_endpoints_require_admin_auth():
    client = TestClient(app)
    assert client.get("/api/v1/lab/hardware/telemetry").status_code == 401
    assert client.get("/api/v1/lab/hardware/history").status_code == 401
    assert client.post(
        "/api/v1/lab/hardware/preflight",
        json={"param_count": 10000, "batch_size": 2, "context_length": 64},
    ).status_code == 401
