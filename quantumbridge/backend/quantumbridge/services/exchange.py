"""JSON export / import of organisations.

The exchange format references assets by *name* (unique per organisation) and
cryptographic usages by (asset name, index within the asset), so documents are
portable between databases and contain no database ids.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy.orm import Session

from ..domain.assessment import ENGINE_VERSION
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
    MigrationPlanItemRow,
    MigrationPlanRow,
    OrganizationRow,
)
from .errors import ConflictError, ValidationFailed
from .inventory import _commit, get_organization, validate_usage_config
from .mapping import organization_to_domain
from ..domain import graph as graph_ops
from ..domain.migration import MigrationItem, validate_plan
from ..domain.models import Dependency

FORMAT = "quantumbridge.organization"
SCHEMA_VERSION = 1

Name = Field(min_length=1, max_length=120)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExUsage(_Strict):
    purpose: CryptoPurpose
    algorithm: str = Field(min_length=1, max_length=40)
    key_size: int | None = Field(default=None, gt=0)
    migration_status: MigrationStatus = MigrationStatus.NOT_STARTED
    description: str = ""


class ExAsset(_Strict):
    name: str = Name
    asset_type: AssetType
    data_sensitivity: DataSensitivity
    business_criticality: BusinessCriticality
    description: str = ""
    usages: list[ExUsage] = []


class ExDependency(_Strict):
    source: str = Name
    target: str = Name
    description: str = ""


class ExPlanItem(_Strict):
    asset: str = Name
    usage_index: int = Field(ge=0)
    target_algorithm: str
    target_key_size: int | None = Field(default=None, gt=0)


class ExPlan(_Strict):
    name: str = Name
    description: str = ""
    applied_at: datetime | None = None
    items: list[ExPlanItem] = []


class ExAssessment(_Strict):
    label: str = ""
    created_at: datetime | None = None
    engine_version: str
    overall_readiness: float | None = Field(default=None, ge=0, le=100)
    result: dict


class ExOrganization(_Strict):
    name: str = Name
    description: str = ""
    template: TemplateId = TemplateId.EMPTY


class ExchangeDocument(_Strict):
    format: str
    schema_version: int
    exported_at: datetime | None = None
    engine_version: str | None = None
    organization: ExOrganization
    assets: list[ExAsset] = []
    dependencies: list[ExDependency] = []
    migration_plans: list[ExPlan] = []
    assessments: list[ExAssessment] = []

    @model_validator(mode="after")
    def _check(self) -> "ExchangeDocument":
        if self.format != FORMAT:
            raise ValueError(f"Unsupported format {self.format!r}; expected {FORMAT!r}")
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version {self.schema_version}")
        names = [a.name for a in self.assets]
        dupes = sorted({n for n in names if names.count(n) > 1})
        if dupes:
            raise ValueError(f"Duplicate asset names: {dupes}")
        return self


# ------------------------------------------------------------------------------ export
def export_organization(
    session: Session, org_id: int, include_assessments: bool = True, include_timestamp: bool = True
) -> dict:
    org = get_organization(session, org_id)
    usage_ref: dict[int, tuple[str, int]] = {}
    assets = []
    for a in org.assets:
        usages = []
        for idx, u in enumerate(a.usages):
            usage_ref[u.id] = (a.name, idx)
            usages.append(
                {
                    "purpose": u.purpose.value,
                    "algorithm": u.algorithm,
                    "key_size": u.key_size,
                    "migration_status": u.migration_status.value,
                    "description": u.description,
                }
            )
        assets.append(
            {
                "name": a.name,
                "asset_type": a.asset_type.value,
                "data_sensitivity": a.data_sensitivity.value,
                "business_criticality": a.business_criticality.value,
                "description": a.description,
                "usages": usages,
            }
        )
    names = {a.id: a.name for a in org.assets}
    doc: dict = {
        "format": FORMAT,
        "schema_version": SCHEMA_VERSION,
        "engine_version": ENGINE_VERSION,
        "organization": {
            "name": org.name,
            "description": org.description,
            "template": org.template.value,
        },
        "assets": assets,
        "dependencies": [
            {
                "source": names[d.source_asset_id],
                "target": names[d.target_asset_id],
                "description": d.description,
            }
            for d in org.dependencies
        ],
        "migration_plans": [
            {
                "name": p.name,
                "description": p.description,
                "applied_at": p.applied_at.isoformat() if p.applied_at else None,
                "items": [
                    {
                        "asset": usage_ref[i.usage_id][0],
                        "usage_index": usage_ref[i.usage_id][1],
                        "target_algorithm": i.target_algorithm,
                        "target_key_size": i.target_key_size,
                    }
                    for i in p.items
                    if i.usage_id in usage_ref
                ],
            }
            for p in org.migration_plans
        ],
        "assessments": [],
    }
    if include_timestamp:
        doc["exported_at"] = datetime.now(timezone.utc).isoformat()
    if include_assessments:
        doc["assessments"] = [
            {
                "label": r.label,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "engine_version": r.engine_version,
                "overall_readiness": r.overall_readiness,
                "result": json.loads(r.result_json),
            }
            for r in org.assessments
        ]
    return doc


# ------------------------------------------------------------------------------ import
def parse_document(data: dict) -> ExchangeDocument:
    try:
        return ExchangeDocument.model_validate(data)
    except ValidationError as exc:
        raise ValidationFailed(
            "Invalid QuantumBridge export document",
            details=[{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()],
        ) from exc


def import_organization(session: Session, data: dict, name_override: str | None = None) -> OrganizationRow:
    doc = parse_document(data)
    name = (name_override or doc.organization.name).strip()
    if not name:
        raise ValidationFailed("Organization name must not be empty")
    if session.query(OrganizationRow).filter(OrganizationRow.name == name).first():
        raise ConflictError(
            f"An organization named {name!r} already exists; pass a different name"
        )
    # Validate every usage before writing anything.
    for a in doc.assets:
        for idx, u in enumerate(a.usages):
            try:
                validate_usage_config(u.purpose, u.algorithm, u.key_size, u.migration_status)
            except ValidationFailed as exc:
                raise ValidationFailed(f"Asset {a.name!r} usage {idx}: {exc}") from exc
    asset_names = {a.name for a in doc.assets}
    for d in doc.dependencies:
        if d.source not in asset_names or d.target not in asset_names:
            raise ValidationFailed(f"Dependency {d.source!r} -> {d.target!r} references an unknown asset")

    org = OrganizationRow(name=name, description=doc.organization.description, template=doc.organization.template)
    session.add(org)
    session.flush()
    rows: dict[str, AssetRow] = {}
    for a in doc.assets:
        row = AssetRow(
            organization_id=org.id,
            name=a.name,
            asset_type=a.asset_type,
            data_sensitivity=a.data_sensitivity,
            business_criticality=a.business_criticality,
            description=a.description,
            usages=[
                CryptoUsageRow(
                    purpose=u.purpose,
                    algorithm=u.algorithm,
                    key_size=u.key_size,
                    migration_status=u.migration_status,
                    description=u.description,
                )
                for u in a.usages
            ],
        )
        session.add(row)
        rows[a.name] = row
    session.flush()

    snapshot = organization_to_domain(org)
    for d in doc.dependencies:
        src, dst = rows[d.source].id, rows[d.target].id
        try:
            graph_ops.validate_new_edge(snapshot, src, dst)
        except ValueError as exc:
            session.rollback()
            raise ValidationFailed(f"Dependency {d.source!r} -> {d.target!r}: {exc}") from exc
        dep = DependencyRow(organization_id=org.id, source_asset_id=src, target_asset_id=dst, description=d.description)
        session.add(dep)
        session.flush()
        snapshot.dependencies.append(Dependency(dep.id, src, dst, d.description))

    for p in doc.migration_plans:
        plan_items = []
        for i in p.items:
            asset = rows.get(i.asset)
            if asset is None or i.usage_index >= len(asset.usages):
                session.rollback()
                raise ValidationFailed(f"Plan {p.name!r} references an unknown usage ({i.asset}#{i.usage_index})")
            plan_items.append((asset.usages[i.usage_index].id, i))
        if p.applied_at is None:
            results = validate_plan(
                snapshot,
                [MigrationItem(uid, i.target_algorithm, i.target_key_size) for uid, i in plan_items],
            )
            bad = [e for r in results for e in r.errors]
            if bad:
                session.rollback()
                raise ValidationFailed(f"Plan {p.name!r} is invalid: {'; '.join(bad)}")
        session.add(
            MigrationPlanRow(
                organization_id=org.id,
                name=p.name,
                description=p.description,
                applied_at=p.applied_at,
                items=[
                    MigrationPlanItemRow(usage_id=uid, target_algorithm=i.target_algorithm, target_key_size=i.target_key_size)
                    for uid, i in plan_items
                ],
            )
        )

    for a in doc.assessments:
        session.add(
            AssessmentRow(
                organization_id=org.id,
                label=a.label,
                created_at=a.created_at or datetime.now(timezone.utc),
                engine_version=a.engine_version,
                overall_readiness=a.overall_readiness,
                result_json=json.dumps(a.result, sort_keys=True),
            )
        )
    _commit(session, "Import failed due to a database constraint violation")
    session.refresh(org)
    return org
