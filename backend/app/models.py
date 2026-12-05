"""API data contract.

These Pydantic models are the single source of truth for the JSON the frontend
receives. ``frontend/src/lib/types.ts`` mirrors them by hand; keep both in sync.
"""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ModuleId(StrEnum):
    """Every flowchart node. Order matches the roadmap (used for prev/next navigation)."""

    BASIS_RANK = "basis-rank"
    DOT_PRODUCT = "dot-product"
    TRANSPOSE_SYMMETRIC = "transpose-symmetric"
    DETERMINANT_INVERSE = "determinant-inverse"
    FOUR_SUBSPACES = "four-subspaces"
    NORMALIZATION = "normalization"
    EIGENVECTORS = "eigenvectors"
    SVD = "svd"
    PCA = "pca"


class StrictModel(BaseModel):
    """Base for all payload models: reject unknown keys (catches typos in JSON files)
    and make instances immutable (safe to share from an in-memory cache)."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class ContentTier(StrictModel):
    text: str = Field(min_length=1, description="Markdown; inline math as $...$.")
    target_frame: str = Field(
        min_length=1,
        description="Excalidraw frame name the camera should fit, e.g. 'pca-analogy'. "
        "The frontend falls back to the module frame ('pca') if it does not exist.",
    )
    zoom_level: float | None = Field(
        default=None, gt=0, description="Optional zoom override; omitted means fit-to-frame."
    )


class ModuleSummary(StrictModel):
    id: ModuleId
    title: str = Field(min_length=1)


class ModulePayload(ModuleSummary):
    strang_definition: ContentTier
    analogy: ContentTier
    application: ContentTier

    def to_summary(self) -> ModuleSummary:
        return ModuleSummary(id=self.id, title=self.title)
