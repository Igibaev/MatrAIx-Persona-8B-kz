"""Tests for CIS-localized persona generation (persona/scripts/generate_cis_personas.py)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from matraix.cis_personas import (
    CIS_COUNTRIES,
    CIS_COUNTRY_CODES,
    generate_cis_persona_pool,
    resolve_countries,
    write_cis_persona_dataset,
)
from matraix.persona_job import load_manifest


def test_resolve_countries_defaults_to_all() -> None:
    assert resolve_countries(None) == list(CIS_COUNTRIES)
    assert resolve_countries([]) == list(CIS_COUNTRIES)


def test_resolve_countries_rejects_unknown_code() -> None:
    with pytest.raises(ValueError, match="Unknown CIS country code"):
        resolve_countries(["ru", "not-a-country"])


def test_generate_cis_persona_pool_round_robins_countries() -> None:
    entries = generate_cis_persona_pool(count=9, countries=["ru", "kz", "by"], seed=1)
    assert len(entries) == 9
    codes = [entry["country_code"] for entry in entries]
    assert codes == ["ru", "kz", "by"] * 3


def test_generate_cis_persona_pool_pins_locale_dimensions() -> None:
    entries = generate_cis_persona_pool(count=6, countries=["ru", "kz"], seed=2)
    for entry in entries:
        dims = entry["dimensions"]
        assert dims["region"] == "Eastern Europe"
        assert dims["primary_language"] == "Russian"
        assert dims["lang_russian"] == "Native"
        assert entry["locale"]["country"]
        assert entry["locale"]["city"]
        assert entry["locale"]["currency"]
        assert entry["display_name"].strip()

    russia_entries = [e for e in entries if e["country_code"] == "ru"]
    kazakhstan_entries = [e for e in entries if e["country_code"] == "kz"]
    assert all(e["dimensions"]["cult_russia"] == "Native" for e in russia_entries)
    assert all(e["dimensions"]["cult_russia"] == "Lived there" for e in kazakhstan_entries)


def test_generate_cis_persona_pool_rejects_bad_count() -> None:
    with pytest.raises(ValueError, match="count must be > 0"):
        generate_cis_persona_pool(count=0)


def test_write_cis_persona_dataset_round_trips_through_load_manifest(tmp_path: Path) -> None:
    repo_root = tmp_path
    out_dir = repo_root / "persona" / "datasets" / "cis-personas-4"
    entries = generate_cis_persona_pool(count=4, countries=["ru", "uz"], seed=3)

    manifest = write_cis_persona_dataset(
        out_dir=out_dir,
        personas=entries,
        repo_root=repo_root,
        seed=3,
        countries=["ru", "uz"],
    )
    assert manifest["count"] == 4
    assert set(manifest["country_counts"]) == {"ru", "uz"}

    loaded = load_manifest(out_dir, repo_root=repo_root)
    assert len(loaded) == 4
    for item in loaded:
        assert item["locale"]["country"]
        assert item["display_name"]
        assert isinstance(item["dimensions"], dict)

    first_yaml = yaml.safe_load((out_dir / "persona_0001.yaml").read_text(encoding="utf-8"))
    assert first_yaml["locale"]["country"] in {"Россия", "Узбекистан"}
    assert first_yaml["display_name"]


def test_all_cis_country_codes_are_unique() -> None:
    assert len(CIS_COUNTRY_CODES) == len(set(CIS_COUNTRY_CODES))
    assert len(CIS_COUNTRIES) == len(CIS_COUNTRY_CODES)
