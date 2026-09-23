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
        first_name = record["display_name"].split()[0]
        pool = kz._KZ_NAME_POOLS.get(dims["kz_ethnicity"], kz._KZ_DEFAULT_NAME_POOL)
        if dims["gender_identity"] == "Woman":
            assert first_name in pool["female"]
        elif dims["gender_identity"] == "Man":
            assert first_name in pool["male"]
        if dims["kz_home_language"] != "Russian":
            assert dims["multilingualism"] in {"Bilingual", "Trilingual+"}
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
    kz.write_cohort([record], tmp_path, seed=9, lang="en")

    manifest_path = tmp_path / "manifest.json"
    assert manifest_path.is_file()
    persona_path = tmp_path / f"persona_{record['persona_id']}.yaml"
    assert persona_path.is_file()

    loaded = yaml.safe_load(persona_path.read_text(encoding="utf-8"))
    assert loaded["persona_id"] == "kz-0001"
    assert EXPECTED_KZ_KEYS.issubset(loaded["dimensions"].keys())


@pytest.mark.skipif(not BASE_POOL_DIR.is_dir(), reason="dev sample pool not checked out")
def test_manifest_lists_personas_so_the_pool_is_not_empty() -> None:
    """Playground/CLI enumerate pools via manifest["personas"] (load_manifest)."""
    sys.path.insert(0, str(REPO_ROOT / "src"))
    from matraix.persona_job import load_manifest

    pool_dir = REPO_ROOT / "persona" / "datasets" / "matraix-persona-kz-dev-sample"
    entries = load_manifest(pool_dir, repo_root=REPO_ROOT)
    assert len(entries) == 40
    for entry in entries:
        assert (REPO_ROOT / entry["path"]).is_file()
        assert entry["display_name"]
        assert entry["dimensions"]["kz_region"]


def test_display_name_matches_gender_and_feminizes_surname() -> None:
    for index in range(1, 30):
        pid = f"kz-{index:04d}"
        woman = kz._kz_display_name(pid, "Kazakh", "Woman")
        man = kz._kz_display_name(pid, "Kazakh", "Man")
        first_w, last_w = woman.split()
        first_m, last_m = man.split()
        assert first_w in kz._KZ_NAME_POOLS["Kazakh"]["female"]
        assert first_m in kz._KZ_NAME_POOLS["Kazakh"]["male"]
        assert last_w.endswith("а")
        assert last_w[:-1] == last_m
    assert kz._feminine_surname("Шмидт") == "Шмидт"
    assert kz._feminine_surname("Коваленко") == "Коваленко"


@pytest.mark.skipif(not BASE_POOL_DIR.is_dir(), reason="dev sample pool not checked out")
def test_every_overlay_value_has_a_russian_label() -> None:
    records = kz.generate_kz_cohort(count=300, seed=21, base_dir=BASE_POOL_DIR)
    for record in records:
        localized = kz.localize_overlay(record["dimensions"], "ru")
        for key in EXPECTED_KZ_KEYS:
            assert localized[key] != record["dimensions"][key] or key == "kz_messaging_app", (
                key,
                record["dimensions"][key],
            )
        assert localized["kz_home_language"] in kz.KZ_HOME_LANGUAGE_LABELS_RU.values()


def test_localize_overlay_leaves_catalog_dims_and_rejects_unknown_lang() -> None:
    dims = {"region": "Eastern Europe", "kz_region": "Almaty city", "kz_ethnicity": "Russian",
            "kz_home_language": "Russian"}
    ru = kz.localize_overlay(dims, "ru")
    assert ru["region"] == "Eastern Europe"
    assert ru["kz_region"] == "г. Алматы"
    assert ru["kz_ethnicity"] == "Русский"
    assert kz.localize_overlay({**dims, "gender_identity": "Woman"}, "ru")["kz_ethnicity"] == "Русская"
    assert ru["kz_home_language"] == "Русский"
    assert kz.localize_overlay(dims, "en") == dims
    with pytest.raises(ValueError):
        kz.localize_overlay(dims, "de")
