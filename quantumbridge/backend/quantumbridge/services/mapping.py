"""Conversion between ORM rows and pure domain snapshots."""

from __future__ import annotations

from ..domain.models import Asset, CryptoUsage, Dependency, OrganizationSnapshot
from ..persistence.orm import AssetRow, CryptoUsageRow, OrganizationRow


def usage_to_domain(row: CryptoUsageRow) -> CryptoUsage:
    return CryptoUsage(
        id=row.id,
        purpose=row.purpose,
        algorithm=row.algorithm,
        key_size=row.key_size,
        migration_status=row.migration_status,
        description=row.description,
    )


def asset_to_domain(row: AssetRow) -> Asset:
    return Asset(
        id=row.id,
        name=row.name,
        asset_type=row.asset_type,
        data_sensitivity=row.data_sensitivity,
        business_criticality=row.business_criticality,
        description=row.description,
        usages=[usage_to_domain(u) for u in row.usages],
    )


def organization_to_domain(row: OrganizationRow) -> OrganizationSnapshot:
    return OrganizationSnapshot(
        id=row.id,
        name=row.name,
        template=row.template.value,
        assets=[asset_to_domain(a) for a in row.assets],
        dependencies=[
            Dependency(d.id, d.source_asset_id, d.target_asset_id, d.description)
            for d in row.dependencies
        ],
    )
