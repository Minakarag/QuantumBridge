"""Persisted migration plans: create, simulate, apply."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..domain.enums import MigrationStatus
from ..domain.migration import (
    MigrationComparison,
    MigrationItem,
    compatible_targets,
    simulate,
    suggest_targets,
    validate_plan,
)
from ..persistence.orm import CryptoUsageRow, MigrationPlanItemRow, MigrationPlanRow
from .errors import ConflictError, NotFoundError, ValidationFailed
from .inventory import _clean_name, _commit, get_organization, get_usage
from .mapping import organization_to_domain, usage_to_domain


def _items(raw: list[dict]) -> list[MigrationItem]:
    if not raw:
        raise ValidationFailed("A migration plan needs at least one item")
    return [
        MigrationItem(int(i["usage_id"]), str(i["target_algorithm"]), i.get("target_key_size"))
        for i in raw
    ]


def validate_items(session: Session, org_id: int, raw_items: list[dict]):
    org = organization_to_domain(get_organization(session, org_id))
    return validate_plan(org, _items(raw_items))


def _ensure_valid(results) -> None:
    if not all(r.valid for r in results):
        raise ValidationFailed(
            "Migration plan contains incompatible or invalid targets",
            details=[asdict(r) for r in results],
        )


def simulate_items(session: Session, org_id: int, raw_items: list[dict]) -> MigrationComparison:
    org = organization_to_domain(get_organization(session, org_id))
    items = _items(raw_items)
    _ensure_valid(validate_plan(org, items))
    return simulate(org, items)


def targets_for_usage(session: Session, usage_id: int) -> dict:
    usage = usage_to_domain(get_usage(session, usage_id))
    return {
        "usage_id": usage.id,
        "purpose": usage.purpose.value,
        "recommended": [
            {"algorithm": i.target_algorithm, "key_size": i.target_key_size}
            for i in suggest_targets(usage)
        ],
        "compatible": [
            {"algorithm": alg, "key_size": ks}
            for alg, ks in compatible_targets(usage)
            if not (alg == usage.algorithm and ks == usage.key_size)
        ],
    }


# --------------------------------------------------------------------- persisted plans
def create_plan(
    session: Session, org_id: int, name: str, items: list[dict], description: str = ""
) -> MigrationPlanRow:
    name = _clean_name(name, "Plan")
    results = validate_items(session, org_id, items)
    _ensure_valid(results)
    if session.scalar(
        select(MigrationPlanRow).where(
            MigrationPlanRow.organization_id == org_id, MigrationPlanRow.name == name
        )
    ):
        raise ConflictError(f"A migration plan named {name!r} already exists")
    plan = MigrationPlanRow(
        organization_id=org_id,
        name=name,
        description=description,
        items=[
            MigrationPlanItemRow(
                usage_id=i.usage_id,
                target_algorithm=i.target_algorithm,
                target_key_size=i.target_key_size,
            )
            for i in _items(items)
        ],
    )
    session.add(plan)
    _commit(session, f"A migration plan named {name!r} already exists")
    session.refresh(plan)
    return plan


def list_plans(session: Session, org_id: int) -> list[MigrationPlanRow]:
    get_organization(session, org_id)
    return list(
        session.scalars(
            select(MigrationPlanRow)
            .where(MigrationPlanRow.organization_id == org_id)
            .order_by(MigrationPlanRow.id)
        )
    )


def get_plan(session: Session, plan_id: int) -> MigrationPlanRow:
    plan = session.get(MigrationPlanRow, plan_id)
    if plan is None:
        raise NotFoundError(f"Migration plan {plan_id} not found")
    return plan


def delete_plan(session: Session, plan_id: int) -> None:
    session.delete(get_plan(session, plan_id))
    session.commit()


def _plan_items_raw(plan: MigrationPlanRow) -> list[dict]:
    return [
        {
            "usage_id": i.usage_id,
            "target_algorithm": i.target_algorithm,
            "target_key_size": i.target_key_size,
        }
        for i in plan.items
    ]


def simulate_plan(session: Session, plan_id: int) -> MigrationComparison:
    plan = get_plan(session, plan_id)
    if not plan.items:
        raise ValidationFailed("This plan has no remaining items (usages may have been deleted)")
    return simulate_items(session, plan.organization_id, _plan_items_raw(plan))


def apply_plan(session: Session, plan_id: int) -> MigrationPlanRow:
    """Commit a plan to the inventory: usages take the target config and become migrated."""
    plan = get_plan(session, plan_id)
    if plan.applied_at is not None:
        raise ConflictError("This migration plan has already been applied")
    if not plan.items:
        raise ValidationFailed("This plan has no remaining items (usages may have been deleted)")
    results = validate_items(session, plan.organization_id, _plan_items_raw(plan))
    _ensure_valid(results)
    for item in plan.items:
        usage = session.get(CryptoUsageRow, item.usage_id)
        assert usage is not None  # validated above
        usage.algorithm = item.target_algorithm
        usage.key_size = item.target_key_size
        usage.migration_status = MigrationStatus.MIGRATED
    plan.applied_at = datetime.now(timezone.utc)
    session.commit()
    session.refresh(plan)
    return plan
