"""Organisation, asset, cryptographic-usage and dependency management."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..domain import graph as graph_ops
from ..domain.catalog import UnknownAlgorithmError, get_algorithm, validate_crypto_config
from ..domain.enums import (
    AssetType,
    BusinessCriticality,
    CryptoPurpose,
    DataSensitivity,
    MigrationStatus,
    TemplateId,
)
from ..domain.migration import SAFE_TARGET_CLASSES
from ..domain.templates import get_template
from ..persistence.orm import (
    AssetRow,
    CryptoUsageRow,
    DependencyRow,
    OrganizationRow,
)
from .errors import ConflictError, NotFoundError, ValidationFailed
from .mapping import organization_to_domain


# ---------------------------------------------------------------------------- helpers
def _commit(session: Session, conflict_message: str) -> None:
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError(conflict_message) from exc


def _clean_name(name: str, what: str) -> str:
    cleaned = (name or "").strip()
    if not cleaned:
        raise ValidationFailed(f"{what} name must not be empty")
    if len(cleaned) > 120:
        raise ValidationFailed(f"{what} name must be at most 120 characters")
    return cleaned


def validate_usage_config(
    purpose: CryptoPurpose, algorithm: str, key_size: int | None, status: MigrationStatus
) -> None:
    try:
        cls = validate_crypto_config(algorithm, purpose, key_size)
    except UnknownAlgorithmError as exc:
        raise ValidationFailed(str(exc)) from exc
    except ValueError as exc:
        raise ValidationFailed(str(exc)) from exc
    if status == MigrationStatus.MIGRATED and cls not in SAFE_TARGET_CLASSES:
        raise ValidationFailed(
            f"Status 'migrated' requires a post-quantum or quantum-resistant configuration; "
            f"{algorithm} is classified {cls.value}"
        )


# ------------------------------------------------------------------------ organizations
def list_organizations(session: Session) -> list[OrganizationRow]:
    return list(session.scalars(select(OrganizationRow).order_by(OrganizationRow.id)))


def get_organization(session: Session, org_id: int) -> OrganizationRow:
    org = session.get(OrganizationRow, org_id)
    if org is None:
        raise NotFoundError(f"Organization {org_id} not found")
    return org


def create_organization(
    session: Session, name: str, template: TemplateId | str = TemplateId.EMPTY, description: str = ""
) -> OrganizationRow:
    name = _clean_name(name, "Organization")
    try:
        spec = get_template(template)
    except ValueError as exc:
        raise ValidationFailed(str(exc)) from exc
    if session.scalar(select(OrganizationRow).where(OrganizationRow.name == name)):
        raise ConflictError(f"An organization named {name!r} already exists")
    org = OrganizationRow(name=name, description=description or spec.description, template=spec.id)
    session.add(org)
    session.flush()
    by_name: dict[str, AssetRow] = {}
    for a in spec.assets:
        row = AssetRow(
            organization_id=org.id,
            name=a.name,
            asset_type=a.asset_type,
            data_sensitivity=a.sensitivity,
            business_criticality=a.criticality,
            description=a.description,
            usages=[
                CryptoUsageRow(
                    purpose=u.purpose,
                    algorithm=u.algorithm,
                    key_size=u.key_size,
                    migration_status=u.status,
                    description=u.description,
                )
                for u in a.usages
            ],
        )
        session.add(row)
        by_name[a.name] = row
    session.flush()
    for src, dst, desc in spec.dependencies:
        session.add(
            DependencyRow(
                organization_id=org.id,
                source_asset_id=by_name[src].id,
                target_asset_id=by_name[dst].id,
                description=desc,
            )
        )
    _commit(session, f"Could not create organization {name!r}")
    session.refresh(org)
    return org


def update_organization(
    session: Session, org_id: int, name: str | None = None, description: str | None = None
) -> OrganizationRow:
    org = get_organization(session, org_id)
    if name is not None:
        org.name = _clean_name(name, "Organization")
    if description is not None:
        org.description = description
    _commit(session, f"An organization named {org.name!r} already exists")
    return org


def delete_organization(session: Session, org_id: int) -> None:
    org = get_organization(session, org_id)
    session.delete(org)
    session.commit()


def snapshot(session: Session, org_id: int):
    return organization_to_domain(get_organization(session, org_id))


# ------------------------------------------------------------------------------ assets
def get_asset(session: Session, asset_id: int) -> AssetRow:
    asset = session.get(AssetRow, asset_id)
    if asset is None:
        raise NotFoundError(f"Asset {asset_id} not found")
    return asset


def create_asset(
    session: Session,
    org_id: int,
    *,
    name: str,
    asset_type: AssetType,
    data_sensitivity: DataSensitivity,
    business_criticality: BusinessCriticality,
    description: str = "",
    usages: list[dict] | None = None,
) -> AssetRow:
    get_organization(session, org_id)
    name = _clean_name(name, "Asset")
    usage_rows = []
    for u in usages or []:
        status = MigrationStatus(u.get("migration_status", MigrationStatus.NOT_STARTED))
        purpose = CryptoPurpose(u["purpose"])
        validate_usage_config(purpose, u["algorithm"], u.get("key_size"), status)
        usage_rows.append(
            CryptoUsageRow(
                purpose=purpose,
                algorithm=u["algorithm"],
                key_size=u.get("key_size"),
                migration_status=status,
                description=u.get("description", ""),
            )
        )
    asset = AssetRow(
        organization_id=org_id,
        name=name,
        asset_type=asset_type,
        data_sensitivity=data_sensitivity,
        business_criticality=business_criticality,
        description=description,
        usages=usage_rows,
    )
    session.add(asset)
    _commit(session, f"An asset named {name!r} already exists in this organization")
    session.refresh(asset)
    return asset


def update_asset(session: Session, asset_id: int, **fields) -> AssetRow:
    asset = get_asset(session, asset_id)
    for key in ("name", "asset_type", "data_sensitivity", "business_criticality", "description"):
        if fields.get(key) is not None:
            value = fields[key]
            if key == "name":
                value = _clean_name(value, "Asset")
            setattr(asset, key, value)
    _commit(session, f"An asset named {asset.name!r} already exists in this organization")
    return asset


def delete_asset(session: Session, asset_id: int) -> None:
    asset = get_asset(session, asset_id)
    session.delete(asset)
    session.commit()


# ---------------------------------------------------------------------- crypto usages
def get_usage(session: Session, usage_id: int) -> CryptoUsageRow:
    usage = session.get(CryptoUsageRow, usage_id)
    if usage is None:
        raise NotFoundError(f"Cryptographic usage {usage_id} not found")
    return usage


def create_usage(
    session: Session,
    asset_id: int,
    *,
    purpose: CryptoPurpose,
    algorithm: str,
    key_size: int | None = None,
    migration_status: MigrationStatus = MigrationStatus.NOT_STARTED,
    description: str = "",
) -> CryptoUsageRow:
    get_asset(session, asset_id)
    validate_usage_config(purpose, algorithm, key_size, migration_status)
    usage = CryptoUsageRow(
        asset_id=asset_id,
        purpose=purpose,
        algorithm=algorithm,
        key_size=key_size,
        migration_status=migration_status,
        description=description,
    )
    session.add(usage)
    _commit(session, "Could not create cryptographic usage")
    session.refresh(usage)
    return usage


_UNSET = object()


def update_usage(session: Session, usage_id: int, **fields) -> CryptoUsageRow:
    """Partial update. ``key_size`` may be explicitly set to ``None``.

    When the algorithm changes and ``key_size`` is not supplied, the algorithm's default
    key size is used.
    """
    usage = get_usage(session, usage_id)
    purpose = fields.get("purpose") or usage.purpose
    algorithm = fields.get("algorithm") or usage.algorithm
    status = fields.get("migration_status") or usage.migration_status
    if "key_size" in fields:
        key_size = fields["key_size"]
    elif algorithm != usage.algorithm:
        try:
            key_size = get_algorithm(algorithm).default_key_size
        except UnknownAlgorithmError as exc:
            raise ValidationFailed(str(exc)) from exc
    else:
        key_size = usage.key_size
    validate_usage_config(CryptoPurpose(purpose), algorithm, key_size, MigrationStatus(status))
    usage.purpose = CryptoPurpose(purpose)
    usage.algorithm = algorithm
    usage.key_size = key_size
    usage.migration_status = MigrationStatus(status)
    if fields.get("description") is not None:
        usage.description = fields["description"]
    _commit(session, "Could not update cryptographic usage")
    return usage


def delete_usage(session: Session, usage_id: int) -> None:
    usage = get_usage(session, usage_id)
    session.delete(usage)
    session.commit()


# ------------------------------------------------------------------------ dependencies
def create_dependency(
    session: Session, org_id: int, source_asset_id: int, target_asset_id: int, description: str = ""
) -> DependencyRow:
    org = get_organization(session, org_id)
    try:
        graph_ops.validate_new_edge(organization_to_domain(org), source_asset_id, target_asset_id)
    except ValueError as exc:
        msg = str(exc)
        if "already exists" in msg:
            raise ConflictError(msg) from exc
        raise ValidationFailed(msg) from exc
    dep = DependencyRow(
        organization_id=org_id,
        source_asset_id=source_asset_id,
        target_asset_id=target_asset_id,
        description=description,
    )
    session.add(dep)
    _commit(session, "This dependency already exists")
    session.refresh(dep)
    return dep


def delete_dependency(session: Session, dependency_id: int) -> None:
    dep = session.get(DependencyRow, dependency_id)
    if dep is None:
        raise NotFoundError(f"Dependency {dependency_id} not found")
    session.delete(dep)
    session.commit()
