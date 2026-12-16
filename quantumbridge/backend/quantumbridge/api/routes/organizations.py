from __future__ import annotations

from fastapi import APIRouter, Body, Query, Response, status

from ...services import exchange, inventory
from ..schemas import (
    OrganizationCreate,
    OrganizationUpdate,
    organization_detail,
    organization_summary,
)
from ._common import SessionDep

router = APIRouter(tags=["organizations"])


@router.get("/organizations")
def list_organizations(session: SessionDep) -> list[dict]:
    return [organization_summary(o) for o in inventory.list_organizations(session)]


@router.post("/organizations", status_code=status.HTTP_201_CREATED)
def create_organization(body: OrganizationCreate, session: SessionDep) -> dict:
    org = inventory.create_organization(session, body.name, body.template, body.description)
    return organization_detail(org)


@router.get("/organizations/{org_id}")
def get_organization(org_id: int, session: SessionDep) -> dict:
    return organization_detail(inventory.get_organization(session, org_id))


@router.patch("/organizations/{org_id}")
def update_organization(org_id: int, body: OrganizationUpdate, session: SessionDep) -> dict:
    org = inventory.update_organization(session, org_id, body.name, body.description)
    return organization_detail(org)


@router.delete("/organizations/{org_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_organization(org_id: int, session: SessionDep) -> Response:
    inventory.delete_organization(session, org_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/organizations/{org_id}/export")
def export_organization(
    org_id: int, session: SessionDep, include_assessments: bool = Query(default=True)
) -> dict:
    return exchange.export_organization(session, org_id, include_assessments=include_assessments)


@router.post("/organizations/import", status_code=status.HTTP_201_CREATED)
def import_organization(
    session: SessionDep,
    document: dict = Body(..., description="A document produced by the export endpoint"),
    name: str | None = Query(default=None, max_length=120, description="Override the organization name"),
) -> dict:
    org = exchange.import_organization(session, document, name_override=name)
    return organization_detail(org)
