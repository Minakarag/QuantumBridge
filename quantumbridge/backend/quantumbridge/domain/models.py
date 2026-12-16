"""Plain domain objects used by the assessment engine, graph operations and migration
simulation. They are persistence-agnostic snapshots of an organisation."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from .enums import (
    AssetType,
    BusinessCriticality,
    CryptoPurpose,
    DataSensitivity,
    MigrationStatus,
)


@dataclass
class CryptoUsage:
    id: int
    purpose: CryptoPurpose
    algorithm: str
    key_size: int | None
    migration_status: MigrationStatus = MigrationStatus.NOT_STARTED
    description: str = ""


@dataclass
class Asset:
    id: int
    name: str
    asset_type: AssetType
    data_sensitivity: DataSensitivity
    business_criticality: BusinessCriticality
    description: str = ""
    usages: list[CryptoUsage] = field(default_factory=list)


@dataclass
class Dependency:
    """``source`` depends on ``target`` (e.g. an API depends on its database)."""

    id: int
    source_id: int
    target_id: int
    description: str = ""


@dataclass
class OrganizationSnapshot:
    id: int
    name: str
    template: str
    assets: list[Asset] = field(default_factory=list)
    dependencies: list[Dependency] = field(default_factory=list)

    def clone(self) -> "OrganizationSnapshot":
        return copy.deepcopy(self)

    def asset_by_id(self) -> dict[int, Asset]:
        return {a.id: a for a in self.assets}

    def usage_index(self) -> dict[int, tuple[Asset, CryptoUsage]]:
        return {u.id: (a, u) for a in self.assets for u in a.usages}
