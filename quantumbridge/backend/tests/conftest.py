from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from quantumbridge.domain.enums import (
    AssetType,
    BusinessCriticality,
    CryptoPurpose,
    DataSensitivity,
    MigrationStatus,
)
from quantumbridge.domain.models import Asset, CryptoUsage, Dependency, OrganizationSnapshot
from quantumbridge.main import create_app
from quantumbridge.persistence.database import Database


@pytest.fixture()
def db() -> Database:
    return Database("sqlite://")


@pytest.fixture()
def session(db: Database):
    with db.session_factory() as s:
        yield s


@pytest.fixture()
def client() -> TestClient:
    app = create_app("sqlite://", serve_frontend=False)
    with TestClient(app) as c:
        yield c


def usage(uid: int, purpose: CryptoPurpose, alg: str, ks: int | None = None,
          status: MigrationStatus = MigrationStatus.NOT_STARTED) -> CryptoUsage:
    return CryptoUsage(uid, purpose, alg, ks, status)


def asset(aid: int, name: str, usages: list[CryptoUsage],
          sens: DataSensitivity = DataSensitivity.RESTRICTED,
          crit: BusinessCriticality = BusinessCriticality.CRITICAL,
          kind: AssetType = AssetType.API) -> Asset:
    return Asset(aid, name, kind, sens, crit, "", usages)


def org(assets: list[Asset], deps: list[tuple[int, int]] | None = None) -> OrganizationSnapshot:
    return OrganizationSnapshot(
        1, "Test Org", "empty", assets,
        [Dependency(i + 1, s, t) for i, (s, t) in enumerate(deps or [])],
    )
