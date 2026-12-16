from __future__ import annotations

from fastapi import APIRouter

from ...domain.assessment import methodology
from ...domain.catalog import CATALOG, RECOMMENDED_TARGETS
from ...domain.enums import (
    AssetType,
    BusinessCriticality,
    CryptoPurpose,
    DataSensitivity,
    MigrationStatus,
    QuantumClassification,
)
from ...domain.templates import TEMPLATES

router = APIRouter(tags=["catalog"])


@router.get("/catalog")
def get_catalog() -> dict:
    """Algorithm catalogue, enumerations, recommended targets and scoring methodology."""
    algorithms = []
    for spec in CATALOG.values():
        algorithms.append(
            {
                "id": spec.id,
                "name": spec.name,
                "family": spec.family.value,
                "purposes": sorted(p.value for p in spec.purposes),
                "key_sizes": list(spec.key_sizes),
                "default_key_size": spec.default_key_size,
                "classification": {
                    ("default" if k is None else str(k)): v.value
                    for k, v in spec.classification.items()
                },
                "standard": spec.standard,
                "notes": spec.notes,
            }
        )
    return {
        "algorithms": algorithms,
        "purposes": [p.value for p in CryptoPurpose],
        "asset_types": [t.value for t in AssetType],
        "data_sensitivities": [s.value for s in DataSensitivity],
        "business_criticalities": [c.value for c in BusinessCriticality],
        "migration_statuses": [m.value for m in MigrationStatus],
        "classifications": [c.value for c in QuantumClassification],
        "recommended_targets": {
            p.value: [{"algorithm": a, "key_size": k} for a, k in targets]
            for p, targets in RECOMMENDED_TARGETS.items()
        },
        "methodology": methodology(),
    }


@router.get("/templates")
def list_templates() -> list[dict]:
    return [
        {
            "id": t.id.value,
            "name": t.name,
            "description": t.description,
            "asset_count": len(t.assets),
            "dependency_count": len(t.dependencies),
        }
        for t in TEMPLATES.values()
    ]
