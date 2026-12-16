from __future__ import annotations

import json

import pytest

from quant_scientist.domain import ValidationError, load_spec


def test_spec_size_limit(tmp_path) -> None:
    path = tmp_path / "huge.json"
    path.write_text(json.dumps({"padding": "x" * 1_000_001}), encoding="utf-8")
    with pytest.raises(ValidationError, match="1 MiB"):
        load_spec(path)
