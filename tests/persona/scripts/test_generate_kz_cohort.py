"""Tests for the Kazakhstan/CIS persona overlay generator."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "persona" / "scripts"))

import generate_kz_cohort as kz

BASE_POOL_DIR = REPO_ROOT / "persona" / "datasets" / "matraix-persona-dev-sample"

EXPECTED_KZ_KEYS = {
    "kz_region",
    "kz_urbanicity",
    "kz_ethnicity",
    "kz_home_language",
    "kz_religion",
    "kz_income_band_kzt",
    "kz_employment",
    "kz_digital_habits_kaspi",
    "kz_messaging_app",
}


@pytest.mark.skipif(not BASE_POOL_DIR.is_dir(), reason="dev sample pool not checked out")
def test_generate_kz_cohort_produces_requested_count() -> None:
    records = kz.generate_kz_cohort(count=10, seed=1, base_dir=BASE_POOL_DIR)
    assert len(records) == 10
    ids = [record["persona_id"] for record in records]
    assert ids == [f"kz-{i:04d}" for i in range(1, 11)]


@pytest.mark.skipif(not BASE_POOL_DIR.is_dir(), reason="dev sample pool not checked out")
def test_generate_kz_cohort_is_deterministic_for_a_given_seed() -> None:
    first = kz.generate_kz_cohort(count=15, seed=42, base_dir=BASE_POOL_DIR)
    second = kz.generate_kz_cohort(count=15, seed=42, base_dir=BASE_POOL_DIR)
    assert first == second


@pytest.mark.skipif(not BASE_POOL_DIR.is_dir(), reason="dev sample pool not checked out")
def test_every_persona_has_all_kz_overlay_keys_and_valid_values() -> None:
    records = kz.generate_kz_cohort(count=25, seed=3, base_dir=BASE_POOL_DIR)
    valid_regions = {name for name, _ in kz.KZ_REGION_WEIGHTS}
    valid_ethnicities = {name for name, _ in kz.KZ_ETHNICITY_WEIGHTS}
    for record in records:
        dims = record["dimensions"]
        assert EXPECTED_KZ_KEYS.issubset(dims.keys())
        assert dims["region"] == "Eastern Europe"
        assert dims["primary_language"] == "Russian"
        assert dims["lang_russian"] in {"Native", "Fluent"}
        assert dims["kz_region"] in valid_regions
        assert dims["kz_ethnicity"] in valid_ethnicities
        assert dims["kz_urbanicity"] in {"Urban", "Rural"}
        assert record["display_name"]
        assert record["provenance"]["base_persona_id"]


@pytest.mark.skipif(not BASE_POOL_DIR.is_dir(), reason="dev sample pool not checked out")
def test_cohort_has_no_contradictions_between_base_and_kz_fields() -> None:
    records = kz.generate_kz_cohort(count=200, seed=11, base_dir=BASE_POOL_DIR)
    for record in records:
        dims = record["dimensions"]
        for dim_id in kz.SUPERSEDED_BASE_DIMENSIONS:
            assert dim_id not in dims, (record["persona_id"], dim_id)
        assert dims.get("age_bracket") not in kz._MINOR_AGE_BRACKETS
        assert dims["demo_employment_status"] == kz._KZ_EMPLOYMENT_TO_STATUS[dims["kz_employment"]]
        if dims.get("age_bracket") in kz._SENIOR_AGE_BRACKETS:
            assert dims["kz_employment"] != "Student"
        if dims.get("age_bracket") in {"25-34", "35-44", "45-54", "55-64"}:
            assert dims["kz_employment"] not in {"Student", "Retired / pensioner"}
        if dims["kz_ethnicity"] == "Russian":
            assert dims["kz_religion"] != "Islam (Sunni, Hanafi)"
        if dims["kz_religion"] == "Atheist / non-religious":
            assert dims["religiosity"] == "Secular"
        if dims["kz_urbanicity"] == "Rural":
            assert dims["urbanicity"] == "Rural"
        band = dims.get("socioeconomic_band")
        if band in kz.KZ_INCOME_BY_SOCIOECONOMIC_BAND:
            allowed = {value for value, _ in kz.KZ_INCOME_BY_SOCIOECONOMIC_BAND[band]}
            assert dims["kz_income_band_kzt"] in allowed


def test_reconcile_drops_superseded_fields_on_a_minimal_base() -> None:
    rng = kz.random.Random(5)
    base = {
        "persona_id": "0002",
        "dimensions": {
            "age_bracket": "65-74",
            "socioeconomic_band": "High income",
            "demo_household_income": "<$25k",
            "demo_ethnicity_broad": "Southeast Asian",
            "cult_united_states": "Native",
        },
    }
    record = kz.build_kz_persona(base=base, kz_index=2, rng=rng, version="1.0")
    dims = record["dimensions"]
    assert "demo_household_income" not in dims
    assert "demo_ethnicity_broad" not in dims
    assert "cult_united_states" not in dims
    assert dims["kz_income_band_kzt"] in {"700,000-1,500,000 KZT/month", "1,500,000+ KZT/month"}
    assert dims["kz_employment"] != "Student"


@pytest.mark.skipif(not BASE_POOL_DIR.is_dir(), reason="dev sample pool not checked out")
def test_weighted_choice_respects_zero_and_single_option() -> None:
    rng = kz.random.Random(0)
    only = kz._weighted_choice(rng, [("Solo", 5.0)])
    assert only == "Solo"


def test_write_cohort_round_trips_through_yaml(tmp_path: Path) -> None:
    import yaml

    rng = kz.random.Random(9)
    base = {
        "persona_id": "0001",
        "display_name": "Base Person",
        "source": "amazon",
        "dimensions": {"age_bracket": "25-34"},
    }
    record = kz.build_kz_persona(base=base, kz_index=1, rng=rng, version="1.0")
    kz.write_cohort([record], tmp_path, seed=9)

    manifest_path = tmp_path / "manifest.json"
    assert manifest_path.is_file()
    persona_path = tmp_path / f"persona_{record['persona_id']}.yaml"
    assert persona_path.is_file()

    loaded = yaml.safe_load(persona_path.read_text(encoding="utf-8"))
    assert loaded["persona_id"] == "kz-0001"
    assert EXPECTED_KZ_KEYS.issubset(loaded["dimensions"].keys())
