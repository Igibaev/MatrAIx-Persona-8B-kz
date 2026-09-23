#!/usr/bin/env python3
"""Generate a Kazakhstan/CIS-flavored persona cohort as an additive overlay.

The global 1290-dimension schema (``persona/schema/dimensions.json``) and its
synthesis DAG (``persona/synthesis/graph/full_dag.json``) are frozen research
artifacts: every dimension index is load-bearing (persona-bench task naming,
CPT structure, the checked-in Persona 1M release) and regenerating the DAG
after a schema edit requires re-running the full synthesis pipeline. Rather
than editing that global schema, this script builds a **Kazakhstan overlay**:

1. Start from an existing schema-compliant persona (the checked-in
   ``matraix-persona-dev-sample`` pool) so every base dimension stays valid
   against the catalog and any consistency rules.
2. Override a handful of *existing* catalog dimensions with CIS-plausible
   values (``region``, ``primary_language``, ``lang_russian``, ...).
3. Add a set of new ``kz_*`` keys directly into the persona's ``dimensions``
   map. These are not registered in ``dimensions.json``, but the renderer in
   ``matraix.persona_dimension_catalog`` already handles unknown dimension
   ids gracefully (they land in the "Other attributes" section of the agent
   persona prompt — see ``collect_dimension_items``), so they show up in
   agent behavior with zero runtime changes. They also work directly with
   ``matraix results --group-by kz_region`` (``job_results.py`` reads
   arbitrary keys from the persona YAML's ``dimensions`` map).

Distributions below are coarse, illustrative approximations of publicly
reported Kazakhstan demographics (Bureau of National Statistics figures,
Kaspi.kz-published usage figures) — good enough for demoing and smoke
testing, not a substitute for verified official statistics. See
``docs/persona/localization-kz.md`` for the full methodology note and the
plan for a proper schema/DAG extension.

Usage:

    uv run python persona/scripts/generate_kz_cohort.py --count 40 \\
      --out persona/datasets/matraix-persona-kz-dev-sample --seed 7
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

DEFAULT_BASE_POOL = REPO_ROOT / "persona" / "datasets" / "matraix-persona-dev-sample"
DEFAULT_OUT = REPO_ROOT / "persona" / "datasets" / "matraix-persona-kz-dev-sample"
DEFAULT_COUNT = 40
DEFAULT_SEED = 7

# (value, weight) — coarse approximation of Kazakhstan's 2021 census ethnic
# composition, collapsed to the groups most relevant for product research.
KZ_ETHNICITY_WEIGHTS: list[tuple[str, float]] = [
    ("Kazakh", 63.0),
    ("Russian", 19.0),
    ("Uzbek", 3.0),
    ("Ukrainian", 1.5),
    ("Uyghur", 1.5),
    ("Tatar", 1.0),
    ("German", 1.0),
    ("Other (Korean, Azerbaijani, Turkish, ...)", 10.0),
]

# Region weights bias toward the two largest cities and the more populous
# southern/eastern regions; still covers every administrative unit.
KZ_REGION_WEIGHTS: list[tuple[str, float]] = [
    ("Almaty city", 14.0),
    ("Astana city", 8.0),
    ("Shymkent city", 6.0),
    ("Turkistan Region", 8.0),
    ("Almaty Region", 7.0),
    ("Karaganda Region", 6.5),
    ("East Kazakhstan Region", 6.0),
    ("Jambyl Region", 5.5),
    ("Kyzylorda Region", 4.0),
    ("Aktobe Region", 4.0),
    ("West Kazakhstan Region", 3.0),
    ("Atyrau Region", 3.0),
    ("Mangystau Region", 3.0),
    ("Pavlodar Region", 3.5),
    ("Kostanay Region", 3.5),
    ("North Kazakhstan Region", 3.0),
    ("Akmola Region", 3.5),
    ("Abai Region", 2.0),
    ("Jetisu Region", 2.0),
    ("Ulytau Region", 1.0),
]

_RURAL_REGIONS = {
    name
    for name, _ in KZ_REGION_WEIGHTS
    if "city" not in name
}

KZ_HOME_LANGUAGE_WEIGHTS: list[tuple[str, float]] = [
    ("Kazakh", 35.0),
    ("Russian", 35.0),
    ("Kazakh and Russian (bilingual)", 30.0),
]

KZ_RELIGION_WEIGHTS: list[tuple[str, float]] = [
    ("Islam (Sunni, Hanafi)", 70.0),
    ("Russian Orthodox Christian", 17.0),
    ("Atheist / non-religious", 10.0),
    ("Other / prefer not to say", 3.0),
]

KZ_INCOME_BAND_WEIGHTS: list[tuple[str, float]] = [
    ("<150,000 KZT/month", 25.0),
    ("150,000-350,000 KZT/month", 35.0),
    ("350,000-700,000 KZT/month", 25.0),
    ("700,000-1,500,000 KZT/month", 11.0),
    ("1,500,000+ KZT/month", 4.0),
]

KZ_EMPLOYMENT_WEIGHTS: list[tuple[str, float]] = [
    ("Private sector employee", 34.0),
    ("Public sector / civil service", 16.0),
    ("Quasi-state company (Samruk-Kazyna group, national holdings)", 8.0),
    ("Self-employed / small business owner", 18.0),
    ("Gig work (Yandex Go, inDrive, Wolt courier, ...)", 6.0),
    ("Student", 10.0),
    ("Retired / pensioner", 8.0),
]

KZ_DIGITAL_HABITS_WEIGHTS: list[tuple[str, float]] = [
    ("Kaspi.kz daily super-app user (Pay + Shop + Bank)", 45.0),
    ("Kaspi.kz weekly user, mostly Pay", 30.0),
    ("Kaspi.kz occasional user", 18.0),
    ("Does not use Kaspi.kz", 7.0),
]

KZ_MESSAGING_APP_WEIGHTS: list[tuple[str, float]] = [
    ("WhatsApp", 45.0),
    ("Telegram", 35.0),
    ("Both WhatsApp and Telegram", 20.0),
]

# Name pools keyed by kz_ethnicity so display names actually match the
# overlay's ethnicity field, instead of inheriting the base persona's
# region-generic (Eastern-Europe-pool) name from persona_display_name.py.
_KZ_NAME_POOLS: dict[str, list[tuple[str, str]]] = {
    "Kazakh": [
        ("Aigerim", "Zhaksybekova"),
        ("Nurlan", "Abenov"),
        ("Dana", "Serikova"),
        ("Yerlan", "Tulegenov"),
        ("Aizhan", "Kaliyeva"),
        ("Askar", "Nurpeisov"),
        ("Zhanna", "Baigalieva"),
        ("Talgat", "Amanzholov"),
        ("Madina", "Sultanova"),
        ("Bekzat", "Dzhaksybekov"),
    ],
    "Russian": [
        ("Anastasia", "Volkova"),
        ("Sergey", "Petrov"),
        ("Elena", "Ivanova"),
        ("Dmitry", "Sokolov"),
        ("Marina", "Kuznetsova"),
        ("Andrey", "Morozov"),
    ],
    "Uzbek": [("Nodira", "Yusupova"), ("Bekzod", "Rashidov")],
    "Ukrainian": [("Olena", "Kovalenko"), ("Taras", "Shevchenko")],
    "Uyghur": [("Nurbek", "Turdiyev"), ("Amina", "Ismailova")],
    "Tatar": [("Ainur", "Yunusova"), ("Rustam", "Gainutdinov")],
    "German": [("Irina", "Schmidt"), ("Viktor", "Wagner")],
}
_KZ_DEFAULT_NAME_POOL: list[tuple[str, str]] = [
    ("Aigerim", "Zhaksybekova"),
    ("Sergey", "Petrov"),
    ("Nurlan", "Abenov"),
]


def _kz_display_name(persona_id: str, ethnicity: str) -> str:
    pool = _KZ_NAME_POOLS.get(ethnicity) or _KZ_DEFAULT_NAME_POOL
    digest = hashlib.sha256(f"{persona_id}:{ethnicity}".encode()).hexdigest()
    first = pool[int(digest[:8], 16) % len(pool)][0]
    last = pool[int(digest[8:16], 16) % len(pool)][1]
    return f"{first} {last}"


def _weighted_choice(rng: random.Random, weighted: list[tuple[str, float]]) -> str:
    values = [value for value, _weight in weighted]
    weights = [weight for _value, weight in weighted]
    return rng.choices(values, weights=weights, k=1)[0]


def _load_base_pool(base_dir: Path) -> list[dict[str, Any]]:
    records = []
    for path in sorted(base_dir.glob("persona_*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            records.append(data)
    if not records:
        raise SystemExit(f"error: no persona_*.yaml files found under {base_dir}")
    return records


# Home language depends heavily on ethnicity: Russians, Ukrainians and Germans
# in Kazakhstan are overwhelmingly Russian-speaking at home.
KZ_HOME_LANGUAGE_BY_ETHNICITY: dict[str, list[tuple[str, float]]] = {
    "Kazakh": [
        ("Kazakh", 45.0),
        ("Russian", 15.0),
        ("Kazakh and Russian (bilingual)", 40.0),
    ],
    "Russian": [("Russian", 95.0), ("Kazakh and Russian (bilingual)", 5.0)],
    "Ukrainian": [("Russian", 95.0), ("Kazakh and Russian (bilingual)", 5.0)],
    "German": [("Russian", 95.0), ("Kazakh and Russian (bilingual)", 5.0)],
}

# Religion depends on ethnicity (historically Muslim vs. Orthodox groups).
_MUSLIM_MAJORITY_ETHNICITIES = {"Kazakh", "Uzbek", "Uyghur", "Tatar"}
_ORTHODOX_MAJORITY_ETHNICITIES = {"Russian", "Ukrainian"}
KZ_RELIGION_MUSLIM_MAJORITY: list[tuple[str, float]] = [
    ("Islam (Sunni, Hanafi)", 85.0),
    ("Atheist / non-religious", 12.0),
    ("Other / prefer not to say", 3.0),
]
KZ_RELIGION_ORTHODOX_MAJORITY: list[tuple[str, float]] = [
    ("Russian Orthodox Christian", 70.0),
    ("Atheist / non-religious", 25.0),
    ("Other / prefer not to say", 5.0),
]

# Tenge income bands conditioned on the base persona's socioeconomic band, so
# a "High income" persona never lands in the lowest KZT bracket.
KZ_INCOME_BY_SOCIOECONOMIC_BAND: dict[str, list[tuple[str, float]]] = {
    "Low income": [("<150,000 KZT/month", 75.0), ("150,000-350,000 KZT/month", 25.0)],
    "Lower-middle": [
        ("<150,000 KZT/month", 30.0),
        ("150,000-350,000 KZT/month", 60.0),
        ("350,000-700,000 KZT/month", 10.0),
    ],
    "Middle": [
        ("150,000-350,000 KZT/month", 40.0),
        ("350,000-700,000 KZT/month", 50.0),
        ("700,000-1,500,000 KZT/month", 10.0),
    ],
    "Upper-middle": [
        ("350,000-700,000 KZT/month", 35.0),
        ("700,000-1,500,000 KZT/month", 55.0),
        ("1,500,000+ KZT/month", 10.0),
    ],
    "High income": [
        ("700,000-1,500,000 KZT/month", 30.0),
        ("1,500,000+ KZT/month", 70.0),
    ],
}

_MINOR_AGE_BRACKETS = {"Under 5", "5-12", "13-17"}
_STUDENT_AGE_BRACKETS = {"18-24"}
_SENIOR_AGE_BRACKETS = {"65-74", "75-84", "85+", "65+"}

KZ_EMPLOYMENT_STUDENT_AGE: list[tuple[str, float]] = [
    ("Student", 50.0),
    ("Private sector employee", 25.0),
    ("Gig work (Yandex Go, inDrive, Wolt courier, ...)", 15.0),
    ("Self-employed / small business owner", 10.0),
]
KZ_EMPLOYMENT_SENIOR_AGE: list[tuple[str, float]] = [
    ("Retired / pensioner", 80.0),
    ("Self-employed / small business owner", 10.0),
    ("Public sector / civil service", 10.0),
]
# Working-age distribution: the base weights minus students and pensioners.
KZ_EMPLOYMENT_WORKING_AGE: list[tuple[str, float]] = [
    (value, weight)
    for value, weight in KZ_EMPLOYMENT_WEIGHTS
    if value not in {"Student", "Retired / pensioner"}
]

# Existing catalog dims that the overlay supersedes. Their base values come
# from a globally sampled (mostly Western) persona and would contradict the
# kz_* fields inside the same agent prompt (e.g. "$100k-200k household income"
# next to "150,000-350,000 KZT/month"), so they are dropped.
SUPERSEDED_BASE_DIMENSIONS: tuple[str, ...] = (
    "demo_household_income",
    "demo_ethnicity_broad",
    "demo_citizenship_status",
    "lifex_immigration_generation",
    "health_insurance_status",
)

_KZ_RELIGION_TO_AFFILIATION = {
    "Islam (Sunni, Hanafi)": "Muslim",
    "Russian Orthodox Christian": "Christian",
    "Atheist / non-religious": "Atheist / agnostic",
}

_KZ_EMPLOYMENT_TO_STATUS = {
    "Private sector employee": "Full-time",
    "Public sector / civil service": "Full-time",
    "Quasi-state company (Samruk-Kazyna group, national holdings)": "Full-time",
    "Self-employed / small business owner": "Self-employed",
    "Gig work (Yandex Go, inDrive, Wolt courier, ...)": "Gig / freelance",
    "Student": "Student",
    "Retired / pensioner": "Retired",
}


def _employment_weights(age_bracket: Any) -> list[tuple[str, float]]:
    if age_bracket in _STUDENT_AGE_BRACKETS:
        return KZ_EMPLOYMENT_STUDENT_AGE
    if age_bracket in _SENIOR_AGE_BRACKETS:
        return KZ_EMPLOYMENT_SENIOR_AGE
    if age_bracket is None:
        return KZ_EMPLOYMENT_WEIGHTS
    return KZ_EMPLOYMENT_WORKING_AGE


def _religion_weights(ethnicity: str) -> list[tuple[str, float]]:
    if ethnicity in _MUSLIM_MAJORITY_ETHNICITIES:
        return KZ_RELIGION_MUSLIM_MAJORITY
    if ethnicity in _ORTHODOX_MAJORITY_ETHNICITIES:
        return KZ_RELIGION_ORTHODOX_MAJORITY
    return KZ_RELIGION_WEIGHTS


def _build_kz_overlay(rng: random.Random, base_dimensions: dict[str, Any]) -> dict[str, str]:
    """Sample kz_* fields conditioned on each other and on the base persona.

    Region, ethnicity, Kaspi habits and messenger stay independent draws;
    home language and religion depend on ethnicity, employment on age, and
    income on the base persona's socioeconomic band.
    """
    region = _weighted_choice(rng, KZ_REGION_WEIGHTS)
    ethnicity = _weighted_choice(rng, KZ_ETHNICITY_WEIGHTS)
    overlay = {
        "kz_region": region,
        "kz_urbanicity": (
            "Urban" if region not in _RURAL_REGIONS or rng.random() < 0.55 else "Rural"
        ),
        "kz_ethnicity": ethnicity,
        "kz_home_language": _weighted_choice(
            rng, KZ_HOME_LANGUAGE_BY_ETHNICITY.get(ethnicity, KZ_HOME_LANGUAGE_WEIGHTS)
        ),
        "kz_religion": _weighted_choice(rng, _religion_weights(ethnicity)),
        "kz_income_band_kzt": _weighted_choice(
            rng,
            KZ_INCOME_BY_SOCIOECONOMIC_BAND.get(
                base_dimensions.get("socioeconomic_band"), KZ_INCOME_BAND_WEIGHTS
            ),
        ),
        "kz_employment": _weighted_choice(
            rng, _employment_weights(base_dimensions.get("age_bracket"))
        ),
        "kz_digital_habits_kaspi": _weighted_choice(rng, KZ_DIGITAL_HABITS_WEIGHTS),
        "kz_messaging_app": _weighted_choice(rng, KZ_MESSAGING_APP_WEIGHTS),
    }
    return overlay


def _apply_cis_globals(dimensions: dict[str, Any], rng: random.Random) -> None:
    """Override a few *existing* catalog dims with CIS-plausible values.

    Stays inside the current enum values shipped in dimensions.json, so this
    never invalidates schema/DAG consistency checks.
    """
    dimensions["region"] = "Eastern Europe"  # nearest existing bucket to Central Asia
    dimensions["primary_language"] = "Russian"
    dimensions["lang_russian"] = "Native"
    if rng.random() < 0.4:
        dimensions["multilingualism"] = dimensions.get("multilingualism") or "Bilingual"


def _reconcile_base_dimensions(dimensions: dict[str, Any], overlay: dict[str, str]) -> None:
    """Make catalog dims agree with the kz_* overlay so the prompt has no contradictions."""
    for dim_id in SUPERSEDED_BASE_DIMENSIONS:
        dimensions.pop(dim_id, None)
    if dimensions.get("cult_united_states") in {"Native", "Lived there"}:
        dimensions.pop("cult_united_states")

    affiliation = _KZ_RELIGION_TO_AFFILIATION.get(overlay["kz_religion"])
    if affiliation:
        dimensions["demo_religion_affiliation"] = affiliation
    else:
        dimensions.pop("demo_religion_affiliation", None)
    if overlay["kz_religion"] == "Atheist / non-religious":
        dimensions["religiosity"] = "Secular"

    dimensions["demo_employment_status"] = _KZ_EMPLOYMENT_TO_STATUS[overlay["kz_employment"]]

    if overlay["kz_urbanicity"] == "Rural":
        dimensions["urbanicity"] = "Rural"
    elif overlay["kz_region"] in {"Almaty city", "Astana city", "Shymkent city"}:
        dimensions["urbanicity"] = "Dense urban"
    elif dimensions.get("urbanicity") in {"Rural", "Nomadic / remote"}:
        dimensions["urbanicity"] = "Small town"

    home_language = overlay["kz_home_language"]
    if home_language == "Kazakh":
        dimensions["lang_russian"] = "Fluent"
    if home_language == "Kazakh and Russian (bilingual)":
        if dimensions.get("multilingualism") in (None, "Monolingual"):
            dimensions["multilingualism"] = "Bilingual"


def build_kz_persona(
    *,
    base: dict[str, Any],
    kz_index: int,
    rng: random.Random,
    version: str,
) -> dict[str, Any]:
    dimensions = dict(base.get("dimensions") or {})
    _apply_cis_globals(dimensions, rng)
    overlay = _build_kz_overlay(rng, dimensions)
    dimensions.update(overlay)
    _reconcile_base_dimensions(dimensions, overlay)

    persona_id = f"kz-{kz_index:04d}"
    record: dict[str, Any] = {
        "persona_id": persona_id,
        "version": version,
        "source": "kz-overlay-v2",
        "display_name": _kz_display_name(persona_id, overlay["kz_ethnicity"]),
        "dimensions": dimensions,
        "provenance": {
            "overlay": "kz-overlay-v2",
            "base_persona_id": base.get("persona_id"),
            "base_source": base.get("source"),
            "note": (
                "CIS/Kazakhstan overlay generated by "
                "persona/scripts/generate_kz_cohort.py. kz_* dimensions are not "
                "part of the global 1290-dim catalog; see "
                "docs/persona/localization-kz.md."
            ),
        },
    }
    return record


def generate_kz_cohort(
    *,
    count: int,
    seed: int,
    base_dir: Path,
    persona_version: str = "1.0",
) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    # Product research targets adults; a KZ income band or Kaspi habits on a
    # child persona would be nonsense.
    base_pool = [
        record
        for record in _load_base_pool(base_dir)
        if (record.get("dimensions") or {}).get("age_bracket") not in _MINOR_AGE_BRACKETS
    ]
    out: list[dict[str, Any]] = []
    for index in range(1, count + 1):
        base = rng.choice(base_pool)
        out.append(
            build_kz_persona(base=base, kz_index=index, rng=rng, version=persona_version)
        )
    return out


def write_cohort(records: list[dict[str, Any]], out_dir: Path, *, seed: int) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for record in records:
        path = out_dir / f"persona_{record['persona_id']}.yaml"
        path.write_text(
            yaml.safe_dump(record, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
    manifest = {
        "kind": "matraix-persona-kz-dev-sample",
        "description": (
            "Kazakhstan/CIS overlay cohort for smoke-testing and demos. Not part "
            "of the official Persona 1M release. See "
            "docs/persona/localization-kz.md for methodology and limitations."
        ),
        "count": len(records),
        "seed": seed,
        "schema_version": "1.0",
        "overlay_version": "kz-overlay-v2",
        "smoke_persona_id": records[0]["persona_id"] if records else None,
        "kz_dimension_ids": [
            "kz_region",
            "kz_urbanicity",
            "kz_ethnicity",
            "kz_home_language",
            "kz_religion",
            "kz_income_band_kzt",
            "kz_employment",
            "kz_digital_habits_kaspi",
            "kz_messaging_app",
        ],
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=DEFAULT_COUNT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--base-pool", type=Path, default=DEFAULT_BASE_POOL)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    records = generate_kz_cohort(count=args.count, seed=args.seed, base_dir=args.base_pool)
    write_cohort(records, args.out, seed=args.seed)
    print(f"Wrote {len(records)} personas + manifest.json to {args.out}")


if __name__ == "__main__":
    main()
