"""Generate a synthetic persona pool localized to CIS countries.

The 1290-dim catalog (``persona/schema/dimensions.json``) has no per-country
dimension — only a coarse ``region`` (``"Eastern Europe"``, etc.) and a
handful of world languages for ``primary_language``. Rather than editing the
shared schema (every downstream consumer hard-codes ``1290`` attributes; see
``persona/post_process/unified_dataset/schema.py`` and the taxonomy docs),
this module layers a small, optional ``locale`` block on top of an otherwise
normal Full-DAG persona:

* ``dimensions`` stay the standard catalog — unchanged, still exactly 1290
  keys, still consistent with :func:`matraix.persona_consistency.validate_dimensions`.
* ``locale`` is a new **top-level** YAML key (like ``display_name``), read by
  ``persona_macros.md.j2``'s ``render_locale`` macro so the persona's system
  prompt names their country, city, and currency.

This keeps CIS pools fully compatible with everything that already consumes
``persona/datasets/<pool>/manifest.json`` (Playground dataset picker, Harbor
job generation, ``matraix.persona_job.load_manifest``), while avoiding a
schema/DAG migration.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import yaml

from matraix.persona_generator import SYNTHETIC_SOURCE, generate_persona_pool

DEFAULT_PERSONA_VERSION = "1.0"


@dataclass(frozen=True)
class CisCountry:
    """Locale metadata for one CIS-region country."""

    code: str
    name_ru: str
    name_en: str
    currency_code: str
    currency_name_ru: str
    cities_ru: tuple[str, ...]
    male_first_names: tuple[str, ...]
    female_first_names: tuple[str, ...]
    male_last_names: tuple[str, ...]
    female_last_names: tuple[str, ...]
    # Familiarity with Russian culture (existing ``cult_russia`` dimension
    # value) — "Native" for Russia itself, "Lived there" for the shared
    # post-Soviet cultural/media space elsewhere in the region.
    cult_russia_value: str = "Lived there"


CIS_COUNTRIES: tuple[CisCountry, ...] = (
    CisCountry(
        code="ru",
        name_ru="Россия",
        name_en="Russia",
        currency_code="RUB",
        currency_name_ru="российский рубль",
        cities_ru=("Москва", "Санкт-Петербург", "Новосибирск", "Екатеринбург", "Казань", "Нижний Новгород"),
        male_first_names=("Александр", "Дмитрий", "Иван", "Сергей", "Михаил", "Андрей", "Алексей"),
        female_first_names=("Анна", "Мария", "Екатерина", "Ольга", "Наталья", "Ирина", "Светлана"),
        male_last_names=("Иванов", "Смирнов", "Кузнецов", "Попов", "Соколов", "Волков"),
        female_last_names=("Иванова", "Смирнова", "Кузнецова", "Попова", "Соколова", "Волкова"),
        cult_russia_value="Native",
    ),
    CisCountry(
        code="kz",
        name_ru="Казахстан",
        name_en="Kazakhstan",
        currency_code="KZT",
        currency_name_ru="казахстанский тенге",
        cities_ru=("Алматы", "Астана", "Шымкент", "Караганда", "Актобе"),
        male_first_names=("Алишер", "Ерлан", "Данияр", "Нурлан", "Бекзат", "Азамат"),
        female_first_names=("Айгерим", "Алия", "Динара", "Жанна", "Гульнара", "Сауле"),
        male_last_names=("Нурланов", "Ахметов", "Байсеитов", "Сериков", "Тулегенов"),
        female_last_names=("Нурланова", "Ахметова", "Байсеитова", "Серикова", "Тулегенова"),
    ),
    CisCountry(
        code="by",
        name_ru="Беларусь",
        name_en="Belarus",
        currency_code="BYN",
        currency_name_ru="белорусский рубль",
        cities_ru=("Минск", "Гомель", "Витебск", "Гродно", "Брест"),
        male_first_names=("Андрэй", "Дзмiтрый", "Максiм", "Павел", "Сяргей"),
        female_first_names=("Алена", "Вераніка", "Ганна", "Дар'я", "Юлія"),
        male_last_names=("Багдановіч", "Казлоў", "Мельнік", "Сакалоў", "Шэвцоў"),
        female_last_names=("Багдановіч", "Казлова", "Мельнік", "Сакалова", "Шэвцова"),
    ),
    CisCountry(
        code="uz",
        name_ru="Узбекистан",
        name_en="Uzbekistan",
        currency_code="UZS",
        currency_name_ru="узбекский сум",
        cities_ru=("Ташкент", "Самарканд", "Бухара", "Наманган", "Андижан"),
        male_first_names=("Аброр", "Бехзод", "Жасур", "Сардор", "Шерзод"),
        female_first_names=("Дилноза", "Малика", "Нигора", "Феруза", "Шахноза"),
        male_last_names=("Каримов", "Юсупов", "Расулов", "Тошматов", "Абдуллаев"),
        female_last_names=("Каримова", "Юсупова", "Расулова", "Тошматова", "Абдуллаева"),
    ),
    CisCountry(
        code="kg",
        name_ru="Кыргызстан",
        name_en="Kyrgyzstan",
        currency_code="KGS",
        currency_name_ru="кыргызский сом",
        cities_ru=("Бишкек", "Ош", "Джалал-Абад", "Каракол"),
        male_first_names=("Азамат", "Бакыт", "Данияр", "Нурбек", "Эрлан"),
        female_first_names=("Айжан", "Гульнара", "Жылдыз", "Нурия", "Чолпон"),
        male_last_names=("Абдиев", "Джумабеков", "Токтогулов", "Садыков"),
        female_last_names=("Абдиева", "Джумабекова", "Токтогулова", "Садыкова"),
    ),
    CisCountry(
        code="tj",
        name_ru="Таджикистан",
        name_en="Tajikistan",
        currency_code="TJS",
        currency_name_ru="таджикский сомони",
        cities_ru=("Душанбе", "Худжанд", "Куляб", "Бохтар"),
        male_first_names=("Фаррух", "Хуршед", "Шариф", "Джамшед", "Рустам"),
        female_first_names=("Зарина", "Мадина", "Нигина", "Парвина", "Ситора"),
        male_last_names=("Раджабов", "Каримов", "Назаров", "Юсупов"),
        female_last_names=("Раджабова", "Каримова", "Назарова", "Юсупова"),
    ),
    CisCountry(
        code="am",
        name_ru="Армения",
        name_en="Armenia",
        currency_code="AMD",
        currency_name_ru="армянский драм",
        cities_ru=("Ереван", "Гюмри", "Ванадзор"),
        male_first_names=("Артур", "Гарик", "Давид", "Нарек", "Тигран"),
        female_first_names=("Анна", "Лилит", "Мариам", "Нарине", "Сона"),
        male_last_names=("Петросян", "Саркисян", "Григорян", "Оганесян"),
        female_last_names=("Петросян", "Саркисян", "Григорян", "Оганесян"),
    ),
    CisCountry(
        code="az",
        name_ru="Азербайджан",
        name_en="Azerbaijan",
        currency_code="AZN",
        currency_name_ru="азербайджанский манат",
        cities_ru=("Баку", "Гянджа", "Сумгайыт"),
        male_first_names=("Эльвин", "Рашад", "Тарлан", "Фарид", "Ниджат"),
        female_first_names=("Айгюн", "Гюнель", "Лейла", "Севиндж", "Нармин"),
        male_last_names=("Алиев", "Мамедов", "Гусейнов", "Асланов"),
        female_last_names=("Алиева", "Мамедова", "Гусейнова", "Асланова"),
    ),
    CisCountry(
        code="md",
        name_ru="Молдова",
        name_en="Moldova",
        currency_code="MDL",
        currency_name_ru="молдавский лей",
        cities_ru=("Кишинёв", "Тирасполь", "Бельцы"),
        male_first_names=("Андрей", "Виктор", "Иван", "Николай", "Сергей"),
        female_first_names=("Виктория", "Дойна", "Мариана", "Оксана", "Татьяна"),
        male_last_names=("Попеску", "Русу", "Кожокару", "Морару"),
        female_last_names=("Попеску", "Русу", "Кожокару", "Морару"),
    ),
)

_BY_CODE: dict[str, CisCountry] = {country.code: country for country in CIS_COUNTRIES}
CIS_COUNTRY_CODES: tuple[str, ...] = tuple(country.code for country in CIS_COUNTRIES)


def resolve_countries(codes: Sequence[str] | None) -> list[CisCountry]:
    """Validate and resolve country codes; ``None``/empty -> all CIS countries."""
    if not codes:
        return list(CIS_COUNTRIES)
    resolved: list[CisCountry] = []
    unknown: list[str] = []
    for raw in codes:
        code = str(raw).strip().lower()
        if not code:
            continue
        country = _BY_CODE.get(code)
        if country is None:
            unknown.append(code)
        else:
            resolved.append(country)
    if unknown:
        raise ValueError(
            "Unknown CIS country code(s): {}. Known codes: {}".format(
                ", ".join(unknown), ", ".join(CIS_COUNTRY_CODES)
            )
        )
    if not resolved:
        raise ValueError("No valid CIS country codes provided")
    return resolved


def _display_name(country: CisCountry, gender_identity: str | None, rng: random.Random) -> str:
    if gender_identity == "Woman":
        first_pool, last_pool = country.female_first_names, country.female_last_names
    elif gender_identity == "Man":
        first_pool, last_pool = country.male_first_names, country.male_last_names
    else:
        # Non-binary / self-described / prefer not to say / unset: draw from
        # the combined pool so the name is still locale-appropriate.
        first_pool = country.male_first_names + country.female_first_names
        last_pool = country.male_last_names + country.female_last_names
    return "{} {}".format(rng.choice(first_pool), rng.choice(last_pool))


def _locale_block(country: CisCountry, rng: random.Random) -> dict[str, str]:
    return {
        "country": country.name_ru,
        "country_en": country.name_en,
        "city": rng.choice(country.cities_ru),
        "currency": "{} ({})".format(country.currency_name_ru, country.currency_code),
        "language": "русский (повседневный язык общения)",
        "note": (
            "Отвечай на русском языке. Ориентируйся на местные цены, бренды и "
            "привычки — ты живёшь здесь, а не в другой стране."
        ),
    }


def generate_cis_persona_pool(
    *,
    count: int,
    countries: Sequence[str] | None = None,
    seed: int = 42,
    persona_version: str = DEFAULT_PERSONA_VERSION,
) -> list[dict[str, Any]]:
    """Sample ``count`` CIS-localized personas from the Full DAG.

    Countries are assigned round-robin over ``countries`` (default: all of
    :data:`CIS_COUNTRIES`) so a pool of e.g. 90 personas over 9 countries
    yields exactly 10 per country. Every other dimension is still sampled
    normally by the Full DAG — only ``region``, ``primary_language``,
    ``lang_russian``, and (for Russia) ``cult_russia`` are pinned for realism.
    """
    if count <= 0:
        raise ValueError("count must be > 0")
    resolved = resolve_countries(countries)

    base = generate_persona_pool(count=count, seed=seed, include_smoke=False)
    rng = random.Random(seed)
    entries: list[dict[str, Any]] = []
    for index, base_entry in enumerate(base):
        country = resolved[index % len(resolved)]
        dims = dict(base_entry["dimensions"])
        dims["region"] = "Eastern Europe"
        dims["primary_language"] = "Russian"
        if "lang_russian" in dims:
            dims["lang_russian"] = "Native"
        if "cult_russia" in dims:
            dims["cult_russia"] = country.cult_russia_value

        persona_id = str(index + 1).zfill(4)
        entries.append(
            {
                "persona_id": persona_id,
                "version": persona_version,
                "source": SYNTHETIC_SOURCE,
                "display_name": _display_name(country, dims.get("gender_identity"), rng),
                "dimensions": dims,
                "locale": _locale_block(country, rng),
                "country_code": country.code,
            }
        )
    return entries


def write_cis_persona_dataset(
    *,
    out_dir: Path,
    personas: list[dict[str, Any]],
    repo_root: Path,
    seed: int,
    countries: Sequence[str],
) -> dict[str, Any]:
    """Write one YAML per persona + ``manifest.json`` (Cyrillic-safe)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("persona_*.yaml"):
        stale.unlink()

    manifest_personas: list[dict[str, Any]] = []
    country_counts: dict[str, int] = {}
    dimension_ids = list(personas[0]["dimensions"]) if personas else []

    for entry in personas:
        persona_id = entry["persona_id"]
        rel_path = "{}/persona_{}.yaml".format(out_dir.relative_to(repo_root), persona_id)
        payload = {
            "persona_id": persona_id,
            "version": entry.get("version", DEFAULT_PERSONA_VERSION),
            "source": entry.get("source"),
            "display_name": entry.get("display_name"),
            "locale": entry.get("locale"),
            "dimensions": entry["dimensions"],
        }
        (repo_root / rel_path).write_text(
            yaml.safe_dump(payload, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        manifest_personas.append(
            {
                "persona_id": persona_id,
                "path": rel_path,
                "source": entry.get("source"),
                "display_name": entry.get("display_name"),
                "locale": entry.get("locale"),
                "dimensions": entry["dimensions"],
            }
        )
        code = str(entry.get("country_code") or "")
        if code:
            country_counts[code] = country_counts.get(code, 0) + 1

    manifest: dict[str, Any] = {
        "kind": "cis-personas",
        "count": len(manifest_personas),
        "seed": seed,
        "schema_version": DEFAULT_PERSONA_VERSION,
        "countries": list(countries),
        "country_counts": country_counts,
        "dimension_ids": dimension_ids,
        "dimension_count": len(dimension_ids),
        "personas": manifest_personas,
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest
