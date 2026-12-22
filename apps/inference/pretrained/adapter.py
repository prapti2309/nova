"""Isolated pretrained-model adapter interface (Phase 10.2 — Option B Hybrid).

Completely separate from `app.model.NovaTransformer` and the custom training
pipeline. Does NOT download weights automatically or modify CONVERSE routing.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class PretrainedModelSpec:
    model_id: str
    publisher: str
    licence: str
    params_approx: str
    quantization: str
    context_length: int
    local_path: str
    sha256: str


class PretrainedAdapter(Protocol):
    spec: PretrainedModelSpec

    def load(self) -> None:
        ...

    def generate(
        self,
        prompt: str,
        *,
        max_new_tokens: int = 128,
        temperature: float = 0.7,
        top_p: float = 0.9,
    ) -> dict:
        ...

    def unload(self) -> None:
        ...
