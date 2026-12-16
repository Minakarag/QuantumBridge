from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Response, status

from ...domain.migration import MigrationComparison
from ...services import migrations
from ..schemas import MigrationItemsIn, MigrationPlanCreate, plan_out
from ._common import SessionDep

router = APIRouter(tags=["migration"])


def _comparison(c: MigrationComparison) -> dict:
    return {
        "before": c.before.to_dict(),
        "after": c.after.to_dict(),
        "readiness_delta": c.readiness_delta,
        "assets_requiring_migration_delta": c.assets_requiring_migration_delta,
        "asset_deltas": [asdict(d) for d in c.asset_deltas],
        "validations": [asdict(v) for v in c.validations],
    }


def _items(body: MigrationItemsIn) -> list[dict]:
    return [i.model_dump() for i in body.items]


@router.post("/organizations/{org_id}/migration/validate")
def validate_migration(org_id: int, body: MigrationItemsIn, session: SessionDep) -> dict:
    results = migrations.validate_items(session, org_id, _items(body))
    return {"valid": all(r.valid for r in results), "items": [asdict(r) for r in results]}


@router.post("/organizations/{org_id}/migration/simulate")
def simulate_migration(org_id: int, body: MigrationItemsIn, session: SessionDep) -> dict:
    """Hypothetical before/after comparison. Does not modify the inventory."""
    return _comparison(migrations.simulate_items(session, org_id, _items(body)))


@router.post("/organizations/{org_id}/migration-plans", status_code=status.HTTP_201_CREATED)
def create_plan(org_id: int, body: MigrationPlanCreate, session: SessionDep) -> dict:
    plan = migrations.create_plan(session, org_id, body.name, _items(body), body.description)
    return plan_out(plan)


@router.get("/organizations/{org_id}/migration-plans")
def list_plans(org_id: int, session: SessionDep) -> list[dict]:
    return [plan_out(p) for p in migrations.list_plans(session, org_id)]


@router.get("/migration-plans/{plan_id}")
def get_plan(plan_id: int, session: SessionDep) -> dict:
    return plan_out(migrations.get_plan(session, plan_id))


@router.delete("/migration-plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plan(plan_id: int, session: SessionDep) -> Response:
    migrations.delete_plan(session, plan_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/migration-plans/{plan_id}/simulate")
def simulate_plan(plan_id: int, session: SessionDep) -> dict:
    return _comparison(migrations.simulate_plan(session, plan_id))


@router.post("/migration-plans/{plan_id}/apply")
def apply_plan(plan_id: int, session: SessionDep) -> dict:
    """Apply the plan to the inventory (usages take target configs, status=migrated)."""
    return plan_out(migrations.apply_plan(session, plan_id))
