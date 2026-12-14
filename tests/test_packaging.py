"""Regression tests for PEP 621 packaging and resource loading."""

from __future__ import annotations

import json
import sys
from importlib.resources import files
from pathlib import Path

import pytest

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - Python 3.10 fallback
    import tomli as tomllib  # type: ignore[import-not-found]

import qc_engine
from qc_engine.engine import get_schema_validator, process_dataset, validate_record

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_packaged_schema() -> dict:
    """Load the QC JSON schema exclusively from installed package resources."""
    resource = files("qc_engine.schemas").joinpath("evidence_qc_schema_v1.0.0.json")
    if not resource.is_file():
        raise FileNotFoundError(
            "Packaged schema resource 'qc_engine.schemas/evidence_qc_schema_v1.0.0.json' is missing."
        )
    return json.loads(resource.read_text(encoding="utf-8"))


def _load_synthetic_records() -> list[dict]:
    """Load synthetic evidence records exclusively from installed package resources."""
    resource = files("qc_engine.data").joinpath("synthetic_evidence.json")
    if not resource.is_file():
        raise FileNotFoundError(
            "Packaged data resource 'qc_engine.data/synthetic_evidence.json' is missing."
        )
    return json.loads(resource.read_text(encoding="utf-8"))


def test_pyproject_dependencies_and_optional_test_group() -> None:
    pyproject_path = REPO_ROOT / "pyproject.toml"
    data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))

    project = data["project"]
    assert project["name"] == "qc-engine"
    assert project["version"] == "1.0.0"
    assert "jsonschema==4.26.0" in project["dependencies"]
    assert all(not dep.startswith("pytest") for dep in project["dependencies"])

    optional_test = project["optional-dependencies"]["test"]
    assert "pytest==9.1.1" in optional_test
    assert any(dep.startswith("tomli") and 'python_version < "3.11"' in dep for dep in optional_test)


def test_packaged_schema_resource_is_accessible() -> None:
    schema = _load_packaged_schema()
    assert isinstance(schema, dict)
    assert schema["$schema"].startswith("https://json-schema.org/draft/2020-12")


def test_packaged_synthetic_data_resource_is_accessible() -> None:
    records = _load_synthetic_records()
    assert isinstance(records, list)
    assert len(records) > 0
    assert "evidence_id" in records[0]


def test_missing_packaged_resource_fails_explicitly(monkeypatch) -> None:
    missing = files("qc_engine.data").joinpath("nonexistent_resource.json")
    assert not missing.is_file()

    def _missing_files(package: str):
        raise ModuleNotFoundError(f"No module named '{package}'")

    monkeypatch.setattr(sys.modules[__name__], "files", _missing_files)
    with pytest.raises(ModuleNotFoundError):
        _load_synthetic_records()


def test_missing_resource_file_in_existing_package_raises_file_not_found(monkeypatch) -> None:
    class _MissingResource:
        def is_file(self) -> bool:
            return False

    class _ExistingPackage:
        def joinpath(self, _name: str) -> _MissingResource:
            return _MissingResource()

    monkeypatch.setattr(sys.modules[__name__], "files", lambda _package: _ExistingPackage())
    with pytest.raises(FileNotFoundError, match="synthetic_evidence.json"):
        _load_synthetic_records()


def test_schema_validator_loads_without_repo_cwd(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    get_schema_validator.cache_clear()
    validator = get_schema_validator()
    assert validator.schema["$schema"].startswith("https://json-schema.org/draft/2020-12")


def test_engine_validates_synthetic_dataset_from_unrelated_cwd(
    tmp_path: Path, monkeypatch
) -> None:
    records = _load_synthetic_records()
    assert isinstance(records, list)
    assert len(records) > 0

    monkeypatch.chdir(tmp_path)
    get_schema_validator.cache_clear()

    assert Path(qc_engine.__file__).resolve().is_file()
    first_result = validate_record(records[0])
    assert first_result["valid"] is True

    dataset_result = process_dataset(records)
    assert dataset_result["record_count"] == len(records)
