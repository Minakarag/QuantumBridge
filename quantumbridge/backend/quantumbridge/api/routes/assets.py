from __future__ import annotations

from fastapi import APIRouter, Response, status

from ...services import inventory, migrations
from ..schemas import (
    AssetCreate,
    AssetUpdate,
    DependencyCreate,
    UsageCreate,
    UsageUpdate,
    asset_out,
    dependency_out,
    usage_out,
)
from ._common import SessionDep

router = APIRouter(tags=["inventory"])


@router.post("/organizations/{org_id}/assets", status_code=status.HTTP_201_CREATED)
def create_asset(org_id: int, body: AssetCreate, session: SessionDep) -> dict:
    asset = inventory.create_asset(
        session,
        org_id,
        name=body.name,
        asset_type=body.asset_type,
        data_sensitivity=body.data_sensitivity,
        business_criticality=body.business_criticality,
        description=body.description,
        usages=[u.model_dump() for u in body.usages],
    )
    return asset_out(asset)


@router.get("/assets/{asset_id}")
def get_asset(asset_id: int, session: SessionDep) -> dict:
    return asset_out(inventory.get_asset(session, asset_id))


@router.patch("/assets/{asset_id}")
def update_asset(asset_id: int, body: AssetUpdate, session: SessionDep) -> dict:
    asset = inventory.update_asset(session, asset_id, **body.model_dump(exclude_unset=True))
    return asset_out(asset)


@router.delete("/assets/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(asset_id: int, session: SessionDep) -> Response:
    inventory.delete_asset(session, asset_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/assets/{asset_id}/usages", status_code=status.HTTP_201_CREATED)
def create_usage(asset_id: int, body: UsageCreate, session: SessionDep) -> dict:
    return usage_out(inventory.create_usage(session, asset_id, **body.model_dump()))


@router.patch("/usages/{usage_id}")
def update_usage(usage_id: int, body: UsageUpdate, session: SessionDep) -> dict:
    return usage_out(inventory.update_usage(session, usage_id, **body.model_dump(exclude_unset=True)))


@router.delete("/usages/{usage_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_usage(usage_id: int, session: SessionDep) -> Response:
    inventory.delete_usage(session, usage_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/usages/{usage_id}/targets")
def usage_targets(usage_id: int, session: SessionDep) -> dict:
    """Purpose-compatible post-quantum / quantum-resistant migration targets."""
    return migrations.targets_for_usage(session, usage_id)


@router.post("/organizations/{org_id}/dependencies", status_code=status.HTTP_201_CREATED)
def create_dependency(org_id: int, body: DependencyCreate, session: SessionDep) -> dict:
    dep = inventory.create_dependency(
        session, org_id, body.source_asset_id, body.target_asset_id, body.description
    )
    return dependency_out(dep)


@router.delete("/dependencies/{dependency_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dependency(dependency_id: int, session: SessionDep) -> Response:
    inventory.delete_dependency(session, dependency_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
