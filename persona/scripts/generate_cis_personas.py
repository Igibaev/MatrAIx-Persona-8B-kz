#!/usr/bin/env python3
"""Generate a synthetic persona pool localized to CIS countries.

Same 1290-dim Full-DAG schema as any MatrAIx pool, plus a top-level
``locale`` block (country / city / currency / language) so persona answers
reflect local prices and context. Writes
``persona/datasets/cis-personas-<count>/`` (listed in the Playground Dataset
picker), or pass ``--out`` for a custom path.

Examples:

    # 200 personas spread evenly over all CIS countries
    uv run python persona/scripts/generate_cis_personas.py --count 200

    # 60 personas, only Russia / Kazakhstan / Belarus
    uv run python persona/scripts/generate_cis_personas.py --count 60 --countries ru,kz,by
"""

from __future__ import annotations

import argparse
from pathlib import Path

from matraix.cis_personas import (
    CIS_COUNTRY_CODES,
    generate_cis_persona_pool,
    write_cis_persona_dataset,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DATASETS_DIR = REPO_ROOT / "persona" / "datasets"
DEFAULT_COUNT = 200


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--count",
        type=int,
        default=DEFAULT_COUNT,
        help=f"How many personas to sample (default: {DEFAULT_COUNT})",
    )
    parser.add_argument(
        "--countries",
        default=",".join(CIS_COUNTRY_CODES),
        help=(
            "Comma-separated country codes to draw from (round-robin). "
            f"Known codes: {', '.join(CIS_COUNTRY_CODES)}"
        ),
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output directory (default: persona/datasets/cis-personas-<count>)",
    )
    args = parser.parse_args()

    if args.count <= 0:
        raise SystemExit("--count must be > 0")

    countries = [c.strip().lower() for c in args.countries.split(",") if c.strip()]

    out = args.out if args.out is not None else DATASETS_DIR / f"cis-personas-{args.count}"
    if not out.is_absolute():
        out = REPO_ROOT / out

    print(
        "[generate-cis] sampling {} personas for [{}] (seed={})".format(
            args.count, ", ".join(countries), args.seed
        )
    )
    personas = generate_cis_persona_pool(count=args.count, countries=countries, seed=args.seed)
    manifest = write_cis_persona_dataset(
        out_dir=out,
        personas=personas,
        repo_root=REPO_ROOT,
        seed=args.seed,
        countries=countries,
    )
    rel = out.relative_to(REPO_ROOT)
    print(f"[generate-cis] wrote {manifest['count']} personas -> {rel}")
    print(f'[generate-cis] country counts: {manifest["country_counts"]}')
    print(
        f'[generate-cis] pick "{rel.name}" in Playground -> Setup -> Dataset, '
        f'or set persona_pool="{rel}"'
    )


if __name__ == "__main__":
    main()
