// Mirrors backend/app/models.py. Keep both files in sync.

// `as const` keeps the literal strings, so ModuleId is a union type, not plain `string`.
export const MODULE_IDS = [
  "basis-rank",
  "dot-product",
  "transpose-symmetric",
  "determinant-inverse",
  "four-subspaces",
  "normalization",
  "eigenvectors",
  "svd",
  "pca",
] as const;

export type ModuleId = (typeof MODULE_IDS)[number];

export function isModuleId(value: string): value is ModuleId {
  return (MODULE_IDS as readonly string[]).includes(value);
}

export interface ContentTier {
  text: string;
  target_frame: string;
  zoom_level?: number | null;
}

export interface ModuleSummary {
  id: ModuleId;
  title: string;
}

export interface ModulePayload extends ModuleSummary {
  strang_definition: ContentTier;
  analogy: ContentTier;
  application: ContentTier;
}

export const TIER_KEYS = ["strang_definition", "analogy", "application"] as const;
export type TierKey = (typeof TIER_KEYS)[number];

export const TIER_LABELS: Record<TierKey, string> = {
  strang_definition: "The Math",
  analogy: "In the Kitchen",
  application: "In the Real World",
};
