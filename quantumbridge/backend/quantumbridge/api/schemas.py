"""Request/response schemas and row serialisers."""

from __future__ import annotations

import json
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from ..domain.catalog import get_algorithm
from ..domain.enums import (
    AssetType,
    BusinessCriticality,
    CryptoPurpose,
    DataSensitivity,
    MigrationStatus,
    TemplateId,
)
from ..persistence.orm import (
    AssessmentRow,
    AssetRow,
    CryptoUsageRow,
    DependencyRow,
    MigrationPlanRow,
    OrganizationRow,
)


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ------------------------------------------------------------------------------ inputs
class OrganizationCreate(_In):
    name: str = Field(min_length=1, max_length=120)
    template: TemplateId = TemplateId.EMPTY
    description: str = Field(default="", max_length=2000)


class OrganizationUpdate(_In):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)


class UsageCreate(_In):
    purpose: CryptoPurpose
    algorithm: str = Field(min_length=1, max_length=40)
    key_size: int | None = Field(default=None, gt=0, le=65536)
    migration_status: MigrationStatus = MigrationStatus.NOT_STARTED
    description: str = Field(default="", max_length=2000)


class UsageUpdate(_In):
    purpose: CryptoPurpose | None = None
    algorithm: str | None = Field(default=None, min_length=1, max_length=40)
    key_size: int | None = Field(default=None, gt=0, le=65536)
    migration_status: MigrationStatus | None = None
    description: str | None = Field(default=None, max_length=2000)


class AssetCreate(_In):
    name: str = Field(min_length=1, max_length=120)
    asset_type: AssetType
    data_sensitivity: DataSensitivity
    business_criticality: BusinessCriticality
    description: str = Field(default="", max_length=2000)
    usages: list[UsageCreate] = []


class AssetUpdate(_In):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    asset_type: AssetType | None = None
    data_sensitivity: DataSensitivity | None = None
    business_criticality: BusinessCriticality | None = None
    description: str | None = Field(default=None, max_length=2000)


class DependencyCreate(_In):
    source_asset_id: int = Field(gt=0)
    target_asset_id: int = Field(gt=0)
    description: str = Field(default="", max_length=2000)


class AssessmentSave(_In):
    label: str = Field(default="", max_length=120)


class MigrationItemIn(_In):
    usage_id: int = Field(gt=0)
    target_algorithm: str = Field(min_length=1, max_length=40)
    target_key_size: int | None = Field(default=None, gt=0, le=65536)


class MigrationItemsIn(_In):
    items: list[MigrationItemIn] = Field(min_length=1, max_length=1000)


class MigrationPlanCreate(MigrationItemsIn):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)


# --------------------------------------------------------------------------- serialisers
def usage_out(u: CryptoUsageRow) -> dict:
    spec = get_algorithm(u.algorithm)
    return {
        "id": u.id,
        "asset_id": u.asset_id,
        "purpose": u.purpose.value,
        "algorithm": u.algorithm,
        "algorithm_name": spec.name,
        "key_size": u.key_size,
        "migration_status": u.migration_status.value,
        "classification": spec.classify(u.key_size).value,
        "description": u.description,
    }


def asset_out(a: AssetRow) -> dict:
    return {
        "id": a.id,
        "organization_id": a.organization_id,
        "name": a.name,
        "asset_type": a.asset_type.value,
        "data_sensitivity": a.data_sensitivity.value,
        "business_criticality": a.business_criticality.value,
        "description": a.description,
        "usages": [usage_out(u) for u in a.usages],
    }


def dependency_out(d: DependencyRow) -> dict:
    return {
        "id": d.id,
        "organization_id": d.organization_id,
        "source_asset_id": d.source_asset_id,
        "target_asset_id": d.target_asset_id,
        "description": d.description,
    }


def _ts(v: datetime | None) -> str | None:
    return v.isoformat() if v else None


def organization_summary(o: OrganizationRow) -> dict:
    return {
        "id": o.id,
        "name": o.name,
        "description": o.description,
        "template": o.template.value,
        "created_at": _ts(o.created_at),
        "updated_at": _ts(o.updated_at),
        "asset_count": len(o.assets),
        "usage_count": sum(len(a.usages) for a in o.assets),
        "dependency_count": len(o.dependencies),
    }


def organization_detail(o: OrganizationRow) -> dict:
    return {
        **organization_summary(o),
        "assets": [asset_out(a) for a in o.assets],
        "dependencies": [dependency_out(d) for d in o.dependencies],
    }


def assessment_out(r: AssessmentRow, include_result: bool = False) -> dict:
    out = {
        "id": r.id,
        "organization_id": r.organization_id,
        "label": r.label,
        "created_at": _ts(r.created_at),
        "engine_version": r.engine_version,
        "overall_readiness": r.overall_readiness,
    }
    if include_result:
        out["result"] = json.loads(r.result_json)
    return out


def plan_out(p: MigrationPlanRow) -> dict:
    return {
        "id": p.id,
        "organization_id": p.organization_id,
        "name": p.name,
        "description": p.description,
        "created_at": _ts(p.created_at),
        "applied_at": _ts(p.applied_at),
        "items": [
            {
                "id": i.id,
                "usage_id": i.usage_id,
                "target_algorithm": i.target_algorithm,
                "target_key_size": i.target_key_size,
            }
            for i in p.items
        ],
    }
