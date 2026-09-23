# Kazakhstan / CIS persona localization

Status: **overlay MVP shipped**, full schema/DAG extension still open. This
note documents the audit, what was built, why it stops short of editing the
global schema, and what a follow-up pass with the synthesis pipeline should
do.

## Audit: why the global schema under-represents Kazakhstan/CIS

`persona/schema/dimensions.json` defines 1290 dimensions consumed by
`persona/synthesis/graph/full_dag.json` (a fitted Bayesian-style dependency
graph with conditional probability tables — see
[pipeline.md](pipeline.md)). Fields most relevant
to a Kazakhstan/CIS persona are captive to a global/Western frame:

| Dimension | Values today | Gap for KZ |
|---|---|---|
| `region` | North America, Latin America, Western/Eastern Europe, Sub-Saharan Africa, MENA, South/East/Southeast Asia, Oceania | No Central Asia bucket; Kazakhstan gets folded into "Eastern Europe" at best |
| `primary_language` | English, Mandarin, Spanish, Hindi, Arabic, French, Portuguese, Bengali, Russian, Japanese, German, Swahili | Russian is present; Kazakh is missing entirely |
| `demo_ethnicity_broad` | White/European, Black/African, Hispanic/Latino, East/South/Southeast Asian, Middle Eastern, Indigenous, Pacific Islander, Multiracial | No Central Asian / Turkic bucket for Kazakh, Uzbek, Uyghur, Tatar, etc. |
| `demo_household_income` | USD bands (`<$25k` … `$200k+`) | No tenge (KZT) band; USD bands are not the mental model a KZT-earning persona reasons in |
| (no dimension) | — | No superapp/fintech habit dimension (Kaspi.kz has no analog in any current `topic_*` / `att_*` field) |

Fields that are **already usable as-is** for CIS personas without any schema
change: `religiosity` (Secular/Spiritual/Observant/Devout), `urbanicity`,
`socioeconomic_band`, `economic_motivation`, `lang_russian` (spoken
proficiency), and every generic Big-Five / values / interest dimension.

## Why this pass does not edit `dimensions.json`

`indexConvention` in `dimensions.json` is explicit: each dimension's
1-based `index` is load-bearing — it names persona-bench Harbor tasks
(`persona-bench-dim-{NNN}-{slug}`) and matches array order in
`full_dag.json`'s fitted CPTs. `tests/persona/synthesis/test_visualization_counts.py`
enforces `schema_values == graph_values` (schema and DAG must describe the
exact same dimension→values mapping). Editing `dimensions.json` — even just
appending a new option to an existing `values` array — without re-fitting
`full_dag.json` through the real synthesis pipeline breaks that invariant,
and re-fitting a research-grade Bayesian graph is out of scope for an
additive product pass (it needs the actual grounding/calibration data and
compute the `persona/synthesis/` pipeline was built against).

## What was built instead: an additive KZ overlay

`persona/scripts/generate_kz_cohort.py` builds a Kazakhstan-flavored cohort
without touching the frozen schema/DAG:

1. Start from an existing schema-compliant persona (the checked-in
   `matraix-persona-dev-sample` pool), so every base dimension is already
   valid.
2. Override 2-3 *existing* catalog dimensions with CIS-plausible values that
   are already legal enum members: `region: "Eastern Europe"` (nearest
   existing bucket), `primary_language: "Russian"`, `lang_russian: "Native"`.
3. Add nine new `kz_*` keys directly into the persona's `dimensions` map:
   `kz_region` (17 regions + Almaty/Astana/Shymkent), `kz_urbanicity`,
   `kz_ethnicity`, `kz_home_language`, `kz_religion`, `kz_income_band_kzt`,
   `kz_employment`, `kz_digital_habits_kaspi`, `kz_messaging_app`.

### Overlay v2: coherent personas

v1 sampled every `kz_*` field independently and left the base persona's
Western fields in place, so a single agent prompt could say
`demo_household_income: $100k-200k` next to
`kz_income_band_kzt: 150,000-350,000 KZT/month`, or pair a 70-year-old with
`kz_employment: Student`. Contradictions like these make agent answers
noise. v2 (`kz-overlay-v2`) fixes that:

- **Conditional sampling.** `kz_home_language` and `kz_religion` depend on
  `kz_ethnicity`; `kz_employment` depends on the base `age_bracket`
  (18-24 → mostly students, 65+ → mostly pensioners, working ages never
  student/pensioner); `kz_income_band_kzt` depends on the base
  `socioeconomic_band`.
- **Superseded fields are dropped:** `demo_household_income` (USD),
  `demo_ethnicity_broad`, `demo_citizenship_status`,
  `lifex_immigration_generation`, `health_insurance_status`, and
  `cult_united_states` when it claims the persona is American.
- **Catalog fields are aligned** with the overlay:
  `demo_religion_affiliation`, `religiosity` (atheists → Secular),
  `demo_employment_status`, `urbanicity`, `lang_russian` (Kazakh-at-home →
  Fluent), `multilingualism`.
- **Minors are excluded** from the base pool.

`tests/persona/scripts/test_generate_kz_cohort.py` checks these invariants
on a 200-persona cohort.

**Playground-ready output.**

- `manifest.json` lists every persona (`personas: [...]`); without that list
  Playground and `matraix.persona_job.load_manifest` saw the pool as empty.
- Display names are Cyrillic, matched to ethnicity and gender (feminine
  surnames: Абенов → Абенова); when the base persona has no gender, the one
  implied by the name is written to `gender_identity`.
- `kz_*` values are written in Russian by default (`--lang ru`; `--lang en`
  keeps the canonical English values the generator works with). Persona
  cards show `kz_region` in place of the catalog `region` bucket, and the UI
  labels `kz_*` fields through its message catalog (`personaOverlay.*`).
- `source` is the short label `kz`.

**Markdown surveys target this pool directly.** In a survey's front matter,
`audience: {country: [KZ]}` becomes `"pool":
"persona/datasets/matraix-persona-kz-dev-sample"` in `persona_strategy.json`
(the schema has no `country` dimension, so a filter would match nobody).
`audience.pool` sets any other dataset; an unsupported country fails the
import with an explicit error.

These `kz_*` keys are **not** registered in `dimensions.json`, but that is
fine at runtime:

- `matraix.persona_dimension_catalog.collect_dimension_items` already
  handles unknown dimension ids gracefully — they render into the "Other
  attributes" section of the agent's persona prompt, so a KZ persona agent
  genuinely "knows" its region, ethnicity, income band, and Kaspi.kz habits.
- `matraix results --group-by kz_region` (or `kz_ethnicity`, etc.) works
  out of the box — `job_results.py` reads arbitrary keys straight out of the
  persona YAML's `dimensions` map, not a fixed catalog.
- They do **not** work with Playground's stratified *generation-time*
  `dimensionFilters` (that path pins cells on the DAG sampler, which only
  knows the registered 1290 ids) — the KZ cohort is a fixed, pre-generated
  pool you point a task's `persona_strategy.json` / `--persona-ids` at, not
  something Playground can freshly stratify-sample by `kz_region` today.

Distribution weights (ethnicity ~63% Kazakh / ~19% Russian / rest, region
population weighting toward Almaty/Astana/Shymkent, Kaspi.kz usage tiers) are
coarse, illustrative approximations of publicly reported Bureau of National
Statistics RK figures and Kaspi.kz's own published usage numbers — good
enough for demos and smoke tests, **not** a substitute for licensed/verified
official statistics in a real research deliverable.

### Generate the sample cohort

```bash
uv run python persona/scripts/generate_kz_cohort.py \
  --count 40 --seed 7 --out persona/datasets/matraix-persona-kz-dev-sample  # --lang ru (default) | en
```

Writes `persona_kz-0001.yaml` … `persona_kz-00NN.yaml` plus a `manifest.json`
under the output directory, in the same shape as
`matraix-persona-dev-sample`. Point a survey/chat/web task at one directly:

```bash
uv run matraix smoke application/tasks/example-survey-ru_kaspi-app-feedback \
  --persona persona/datasets/matraix-persona-kz-dev-sample/persona_kz-0001.yaml
```

## Follow-up: a proper schema/DAG extension

A future pass with access to the synthesis pipeline and real grounding data
should, in order:

1. Add `Central Asia` to `region`, `Kazakh` to `primary_language`, a
   `Central Asian` bucket to `demo_ethnicity_broad`, and a first-class
   `lang_kazakh` proficiency dimension (mirroring `lang_russian`) —
   appended at the end of `dimensions.json` (indices 1291+, never inserted
   mid-list) so `persona-bench-dim-{NNN}` naming for every existing
   dimension stays stable.
2. Re-run the `persona/synthesis/` calibration pipeline so
   `full_dag.json`'s CPTs actually model those new nodes' conditional
   dependencies (age × region × ethnicity × income, etc.) instead of being
   sampled independently, and regenerate
   `persona/synthesis/visualization/full_dag_overview.html` so
   `test_visualization_counts.py` stays green.
3. Replace this overlay's illustrative weights with sourced, cited
   Bureau of National Statistics RK tables (stat.gov.kz) and Kaspi.kz /
   Halyk investor-relations published usage figures, following the same
   "evidence-aware human grounding" methodology the 1M release uses (see
   [pipeline.md](pipeline.md)).
4. Extend `dimensionFilters` / `persona_pool_service.py` so a task's
   `persona_strategy.json` can stratify-sample a fresh KZ cohort by the new
   first-class dimensions, not just point at a pre-generated pool.
5. Publish a `matraix-persona-kz-*` coreset (mirroring the public
   Persona 1M release process) once (1)-(3) are done.
