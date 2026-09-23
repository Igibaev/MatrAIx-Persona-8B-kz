/**
 * Display-label overlay for persona dimensions.
 *
 * Canonical dimension ids and enum values stay English everywhere data is
 * stored, filtered, stratified, or scored. This module only swaps what the
 * operator sees: when the UI locale has a committed label pack
 * (persona/schema/labels/dimensions.labels.<locale>.json), lookups return the
 * translated strings; anything untranslated falls back to English.
 */
import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";

import { useI18n, type I18nContextValue } from "@/i18n/I18nProvider";
import { SOURCE_LOCALE } from "@/i18n/source";
import { api } from "./api";
import type { PersonaDimensionLabels } from "./types";

export interface DimensionLabelLookup {
  /** True when a non-English pack is loaded and non-empty. */
  active: boolean;
  /** Translated dimension label, or the given English fallback. */
  dimLabel: (dimId: string, fallback: string) => string;
  /** Translated enum value, or the raw English value. */
  valueLabel: (dimId: string, value: string) => string;
  /** Translated taxonomy group/subgroup title, or the English fallback. */
  taxonomyLabel: (nodeId: string, fallback: string) => string;
}

/**
 * Regional overlay dimensions (``kz_*`` from persona/scripts/generate_kz_cohort.py)
 * are not in dimensions.json, so label packs cannot carry them; their titles
 * live in the UI message catalog instead.
 */
const OVERLAY_DIMENSION_MESSAGE_KEYS = {
  kz_region: "personaOverlay.kzRegion",
  kz_urbanicity: "personaOverlay.kzUrbanicity",
  kz_ethnicity: "personaOverlay.kzEthnicity",
  kz_home_language: "personaOverlay.kzHomeLanguage",
  kz_religion: "personaOverlay.kzReligion",
  kz_income_band_kzt: "personaOverlay.kzIncomeBandKzt",
  kz_employment: "personaOverlay.kzEmployment",
  kz_digital_habits_kaspi: "personaOverlay.kzDigitalHabitsKaspi",
  kz_messaging_app: "personaOverlay.kzMessagingApp",
} as const;

type OverlayDimensionId = keyof typeof OVERLAY_DIMENSION_MESSAGE_KEYS;

function isOverlayDimension(dimId: string): dimId is OverlayDimensionId {
  return Object.prototype.hasOwnProperty.call(OVERLAY_DIMENSION_MESSAGE_KEYS, dimId);
}

export function createDimensionLabelLookup(
  pack: PersonaDimensionLabels | null | undefined,
  t?: I18nContextValue["t"],
): DimensionLabelLookup {
  const dimensions = pack?.available ? pack.dimensions : undefined;
  const taxonomy = pack?.available ? pack.taxonomy : undefined;
  const active = Boolean(
    (dimensions && Object.keys(dimensions).length > 0) ||
      (taxonomy && Object.keys(taxonomy).length > 0),
  );
  return {
    active,
    dimLabel: (dimId, fallback) => {
      const packed = dimensions?.[dimId]?.label;
      if (packed) return packed;
      if (t && isOverlayDimension(dimId)) return t(OVERLAY_DIMENSION_MESSAGE_KEYS[dimId]);
      return fallback;
    },
    valueLabel: (dimId, value) => dimensions?.[dimId]?.values?.[value] || value,
    taxonomyLabel: (nodeId, fallback) => taxonomy?.[nodeId] || fallback,
  };
}

/** Label overlay for the active UI locale; inert English passthrough otherwise. */
export function useDimensionLabels(): DimensionLabelLookup {
  const { locale, t } = useI18n();
  const enabled = locale !== SOURCE_LOCALE;
  const query = useQuery({
    queryKey: ["persona-dimension-labels", locale],
    queryFn: () => api.getPersonaDimensionLabels(locale),
    enabled,
    staleTime: Infinity,
    retry: false,
    refetchOnWindowFocus: false,
  });
  return useMemo(
    () => createDimensionLabelLookup(enabled ? query.data : null, t),
    [enabled, query.data, t],
  );
}
