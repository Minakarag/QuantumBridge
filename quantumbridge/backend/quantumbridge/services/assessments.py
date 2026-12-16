"""Running and persisting readiness assessments, and graph views."""

from __future__ import annotations

import json
from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..domain import graph as graph_ops
from ..domain.assessment import AssessmentResult, assess_organization
from ..domain.catalog import get_algorithm
from ..persistence.orm import AssessmentRow
from .errors import NotFoundError
from .inventory import get_organization
from .mapping import organization_to_domain


def run_assessment(session: Session, org_id: int) -> AssessmentResult:
    return assess_organization(organization_to_domain(get_organization(session, org_id)))


def save_assessment(session: Session, org_id: int, label: str = "") -> AssessmentRow:
    result = run_assessment(session, org_id)
    row = AssessmentRow(
        organization_id=org_id,
        label=(label or "").strip()[:120],
        engine_version=result.engine_version,
        overall_readiness=result.overall_readiness,
        result_json=json.dumps(result.to_dict(), sort_keys=True),
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def list_assessments(session: Session, org_id: int) -> list[AssessmentRow]:
    get_organization(session, org_id)
    return list(
        session.scalars(
            select(AssessmentRow)
            .where(AssessmentRow.organization_id == org_id)
            .order_by(AssessmentRow.id.desc())
        )
    )


def get_assessment(session: Session, assessment_id: int) -> AssessmentRow:
    row = session.get(AssessmentRow, assessment_id)
    if row is None:
        raise NotFoundError(f"Assessment {assessment_id} not found")
    return row


def delete_assessment(session: Session, assessment_id: int) -> None:
    session.delete(get_assessment(session, assessment_id))
    session.commit()


def graph_view(session: Session, org_id: int) -> dict:
    """Nodes (with deterministic layout and risk), edges and a structural summary."""
    org = organization_to_domain(get_organization(session, org_id))
    g = graph_ops.build_graph(org)
    layout = graph_ops.layered_layout(g)
    result = assess_organization(org)
    by_asset = {a.asset_id: a for a in result.assets}
    nodes = []
    for asset in org.assets:
        a = by_asset[asset.id]
        col, layer = layout[asset.id]
        nodes.append(
            {
                "id": asset.id,
                "name": asset.name,
                "asset_type": asset.asset_type.value,
                "data_sensitivity": asset.data_sensitivity.value,
                "business_criticality": asset.business_criticality.value,
                "column": col,
                "layer": layer,
                "risk_level": a.risk_level,
                "risk_score": a.risk_score,
                "readiness": a.readiness,
                "requires_migration": a.requires_migration,
                "transitive_dependents": a.transitive_dependents,
                "direct_dependencies": sorted(g.successors(asset.id)),
                "direct_dependents": sorted(g.predecessors(asset.id)),
                "usages": [
                    {
                        **asdict(u),
                        "algorithm_name": get_algorithm(u.algorithm).name,
                    }
                    for u in a.usages
                ],
            }
        )
    summary = graph_ops.summarize(g)
    return {
        "organization_id": org.id,
        "nodes": nodes,
        "edges": [
            {"id": d.id, "source": d.source_id, "target": d.target_id, "description": d.description}
            for d in org.dependencies
        ],
        "summary": {
            **asdict(summary),
            "most_depended_on": [
                {"asset_id": n, "dependents": c} for n, c in summary.most_depended_on
            ],
        },
    }
