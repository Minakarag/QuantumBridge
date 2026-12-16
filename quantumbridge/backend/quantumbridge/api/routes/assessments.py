from __future__ import annotations

from fastapi import APIRouter, Response, status

from ...services import assessments
from ..schemas import AssessmentSave, assessment_out
from ._common import SessionDep

router = APIRouter(tags=["assessment"])


@router.get("/organizations/{org_id}/assessment")
def current_assessment(org_id: int, session: SessionDep) -> dict:
    """Run the rule-based engine against the current inventory (not persisted)."""
    return assessments.run_assessment(session, org_id).to_dict()


@router.get("/organizations/{org_id}/graph")
def dependency_graph(org_id: int, session: SessionDep) -> dict:
    return assessments.graph_view(session, org_id)


@router.post("/organizations/{org_id}/assessments", status_code=status.HTTP_201_CREATED)
def save_assessment(org_id: int, body: AssessmentSave, session: SessionDep) -> dict:
    return assessment_out(assessments.save_assessment(session, org_id, body.label), include_result=True)


@router.get("/organizations/{org_id}/assessments")
def list_assessments(org_id: int, session: SessionDep) -> list[dict]:
    return [assessment_out(r) for r in assessments.list_assessments(session, org_id)]


@router.get("/assessments/{assessment_id}")
def get_assessment(assessment_id: int, session: SessionDep) -> dict:
    return assessment_out(assessments.get_assessment(session, assessment_id), include_result=True)


@router.delete("/assessments/{assessment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assessment(assessment_id: int, session: SessionDep) -> Response:
    assessments.delete_assessment(session, assessment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
