"""Transparent, deterministic, rule-based readiness assessment.

IMPORTANT: every score produced here is an *illustrative simulation score* derived from
the fixed rule tables below. It is not a scientifically validated security measurement
and does not predict when a quantum computer might break any algorithm.

Scoring model (all inputs and weights are returned with each result):

* usage exposure   = CLASSIFICATION_EXPOSURE[class] x STATUS_FACTOR[migration status]
* asset exposure   = 0.7 x max(usage exposure) + 0.3 x mean(usage exposure)
* asset impact     = 0.5 x SENSITIVITY_WEIGHT + 0.5 x CRITICALITY_WEIGHT
* asset readiness  = 100 x (1 - asset exposure)
* asset risk score = 100 x asset exposure x asset impact
* organisation readiness = 100 x (1 - sum(impact x exposure) / sum(impact))
  over assets that have at least one cryptographic usage
* migration priority = risk score x (1 + 0.05 x min(transitive dependents, 10))
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from statistics import mean

from . import graph as graph_ops
from .catalog import get_algorithm
from .enums import (
    BusinessCriticality,
    DataSensitivity,
    MigrationStatus,
    QuantumClassification,
    RiskLevel,
)
from .models import Asset, CryptoUsage, OrganizationSnapshot

ENGINE_VERSION = "rules-0.1.0"

DISCLAIMER = (
    "Illustrative simulation score produced by a fixed, rule-based model over synthetic "
    "data. It is not a validated security measurement and does not predict when or "
    "whether a quantum computer will break any algorithm."
)

Q = QuantumClassification

CLASSIFICATION_EXPOSURE: dict[QuantumClassification, float] = {
    Q.POST_QUANTUM: 0.0,
    Q.QUANTUM_RESISTANT: 0.05,
    Q.REDUCED_MARGIN: 0.35,
    Q.QUANTUM_VULNERABLE: 1.0,
    Q.CLASSICALLY_DEPRECATED: 1.0,
}

STATUS_FACTOR: dict[MigrationStatus, float] = {
    MigrationStatus.NOT_STARTED: 1.0,
    MigrationStatus.NOT_REQUIRED: 1.0,
    MigrationStatus.PLANNED: 0.9,
    # e.g. a hybrid classical+PQC deployment that is partially rolled out
    MigrationStatus.IN_PROGRESS: 0.6,
    MigrationStatus.MIGRATED: 1.0,
}

SENSITIVITY_WEIGHT: dict[DataSensitivity, float] = {
    DataSensitivity.PUBLIC: 0.25,
    DataSensitivity.INTERNAL: 0.5,
    DataSensitivity.CONFIDENTIAL: 0.75,
    DataSensitivity.RESTRICTED: 1.0,
}

CRITICALITY_WEIGHT: dict[BusinessCriticality, float] = {
    BusinessCriticality.LOW: 0.25,
    BusinessCriticality.MEDIUM: 0.5,
    BusinessCriticality.HIGH: 0.75,
    BusinessCriticality.CRITICAL: 1.0,
}

# (minimum score, level), evaluated top-down
RISK_THRESHOLDS: list[tuple[float, RiskLevel]] = [
    (75.0, RiskLevel.CRITICAL),
    (50.0, RiskLevel.HIGH),
    (25.0, RiskLevel.MEDIUM),
    (0.000001, RiskLevel.LOW),
]

READINESS_BANDS: list[tuple[float, str]] = [
    (85.0, "advanced"),
    (65.0, "progressing"),
    (40.0, "early"),
    (0.0, "minimal"),
]

NEEDS_MIGRATION = frozenset({Q.QUANTUM_VULNERABLE, Q.CLASSICALLY_DEPRECATED, Q.REDUCED_MARGIN})


def _r(x: float) -> float:
    return round(x, 2)


def risk_level(score: float) -> RiskLevel:
    for threshold, level in RISK_THRESHOLDS:
        if score >= threshold:
            return level
    return RiskLevel.NONE


def readiness_band(score: float | None) -> str | None:
    if score is None:
        return None
    for threshold, band in READINESS_BANDS:
        if score >= threshold:
            return band
    return "minimal"


@dataclass
class UsageAssessment:
    usage_id: int
    purpose: str
    algorithm: str
    key_size: int | None
    migration_status: str
    classification: str
    base_exposure: float
    status_factor: float
    exposure: float
    requires_migration: bool
    rationale: str


@dataclass
class AssetAssessment:
    asset_id: int
    asset_name: str
    asset_type: str
    data_sensitivity: str
    business_criticality: str
    impact: float
    exposure: float
    readiness: float | None
    risk_score: float
    risk_level: str
    requires_migration: bool
    transitive_dependents: int
    migration_priority: float
    usages: list[UsageAssessment] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)


@dataclass
class MigrationProgress:
    tracked_usages: int
    migrated: int
    in_progress: int
    planned: int
    not_started: int
    percent_complete: float | None


@dataclass
class AssessmentResult:
    engine_version: str
    disclaimer: str
    organization_id: int
    organization_name: str
    overall_readiness: float | None
    readiness_band: str | None
    asset_count: int
    usage_count: int
    assets_requiring_migration: int
    usages_requiring_migration: int
    risk_level_counts: dict[str, int]
    classification_counts: dict[str, int]
    inventory_matrix: dict[str, dict[str, int]]
    migration_progress: MigrationProgress
    assets: list[AssetAssessment]
    findings: list[str]
    methodology: dict

    def to_dict(self) -> dict:
        return asdict(self)


def assess_usage(usage: CryptoUsage) -> UsageAssessment:
    spec = get_algorithm(usage.algorithm)
    cls = spec.classify(usage.key_size)
    base = CLASSIFICATION_EXPOSURE[cls]
    factor = STATUS_FACTOR[usage.migration_status]
    exposure = base * factor
    label = f"{usage.algorithm}-{usage.key_size}" if usage.key_size else usage.algorithm
    rationale = (
        f"{label} used for {usage.purpose.value} is classified {cls.value} "
        f"(base exposure {base:.2f}); migration status {usage.migration_status.value} "
        f"applies factor {factor:.2f} => exposure {exposure:.2f}."
    )
    return UsageAssessment(
        usage_id=usage.id,
        purpose=usage.purpose.value,
        algorithm=usage.algorithm,
        key_size=usage.key_size,
        migration_status=usage.migration_status.value,
        classification=cls.value,
        base_exposure=_r(base),
        status_factor=factor,
        exposure=_r(exposure),
        requires_migration=cls in NEEDS_MIGRATION,
        rationale=rationale,
    )


def assess_asset(asset: Asset, dependents: int = 0) -> AssetAssessment:
    impact = 0.5 * SENSITIVITY_WEIGHT[asset.data_sensitivity] + 0.5 * CRITICALITY_WEIGHT[
        asset.business_criticality
    ]
    usages = [assess_usage(u) for u in sorted(asset.usages, key=lambda u: u.id)]
    findings: list[str] = []
    if usages:
        exposures = [u.exposure for u in usages]
        exposure = 0.7 * max(exposures) + 0.3 * mean(exposures)
        readiness: float | None = _r(100 * (1 - exposure))
    else:
        exposure = 0.0
        readiness = None
        findings.append("No cryptographic usages recorded; asset is excluded from readiness.")
    risk_score = _r(100 * exposure * impact)
    priority = _r(risk_score * (1 + 0.05 * min(dependents, 10)))
    for u in usages:
        if u.requires_migration and u.migration_status == MigrationStatus.NOT_REQUIRED.value:
            findings.append(
                f"Usage #{u.usage_id} ({u.algorithm}) is marked not_required but is "
                f"classified {u.classification}; review this decision."
            )
        if u.classification == Q.CLASSICALLY_DEPRECATED.value:
            findings.append(
                f"Usage #{u.usage_id} ({u.algorithm}) is already deprecated for classical "
                "reasons, independent of quantum threats."
            )
    return AssetAssessment(
        asset_id=asset.id,
        asset_name=asset.name,
        asset_type=asset.asset_type.value,
        data_sensitivity=asset.data_sensitivity.value,
        business_criticality=asset.business_criticality.value,
        impact=_r(impact),
        exposure=_r(exposure),
        readiness=readiness,
        risk_score=risk_score,
        risk_level=risk_level(risk_score).value,
        requires_migration=any(u.requires_migration for u in usages),
        transitive_dependents=dependents,
        migration_priority=priority,
        usages=usages,
        findings=findings,
    )


def _progress(org: OrganizationSnapshot, usage_results: list[UsageAssessment]) -> MigrationProgress:
    tracked = [
        u
        for u in usage_results
        if u.migration_status != MigrationStatus.NOT_REQUIRED.value
        and (u.requires_migration or u.migration_status == MigrationStatus.MIGRATED.value)
    ]

    def count(status: MigrationStatus) -> int:
        return sum(1 for u in tracked if u.migration_status == status.value)

    migrated = count(MigrationStatus.MIGRATED)
    return MigrationProgress(
        tracked_usages=len(tracked),
        migrated=migrated,
        in_progress=count(MigrationStatus.IN_PROGRESS),
        planned=count(MigrationStatus.PLANNED),
        not_started=count(MigrationStatus.NOT_STARTED),
        percent_complete=_r(100 * migrated / len(tracked)) if tracked else None,
    )


def assess_organization(org: OrganizationSnapshot) -> AssessmentResult:
    g = graph_ops.build_graph(org)
    dependents = graph_ops.transitive_dependents(g)
    assets = [assess_asset(a, dependents.get(a.id, 0)) for a in sorted(org.assets, key=lambda a: a.id)]
    assets_with_usages = [a for a in assets if a.usages]
    all_usages = [u for a in assets for u in a.usages]

    if assets_with_usages:
        total_impact = sum(a.impact for a in assets_with_usages)
        weighted = sum(a.impact * a.exposure for a in assets_with_usages)
        overall: float | None = _r(100 * (1 - weighted / total_impact))
    else:
        overall = None

    risk_counts = {lvl.value: 0 for lvl in RiskLevel}
    for a in assets:
        risk_counts[a.risk_level] += 1
    class_counts = {c.value: 0 for c in QuantumClassification}
    matrix: dict[str, dict[str, int]] = {}
    for u in all_usages:
        class_counts[u.classification] += 1
        row = matrix.setdefault(u.purpose, {c.value: 0 for c in QuantumClassification})
        row[u.classification] += 1

    findings: list[str] = []
    if overall is None:
        findings.append("Inventory is empty: add cryptographic usages to obtain a readiness score.")
    summary = graph_ops.summarize(g)
    if not summary.is_acyclic:
        findings.append(f"Dependency graph contains {len(summary.cycles)} cycle(s).")
    by_id = org.asset_by_id()
    for asset_id, count in summary.most_depended_on[:3]:
        a = next(x for x in assets if x.asset_id == asset_id)
        if a.requires_migration:
            findings.append(
                f"{by_id[asset_id].name} requires migration and {count} asset(s) depend on it "
                "directly or indirectly."
            )

    return AssessmentResult(
        engine_version=ENGINE_VERSION,
        disclaimer=DISCLAIMER,
        organization_id=org.id,
        organization_name=org.name,
        overall_readiness=overall,
        readiness_band=readiness_band(overall),
        asset_count=len(assets),
        usage_count=len(all_usages),
        assets_requiring_migration=sum(1 for a in assets if a.requires_migration),
        usages_requiring_migration=sum(1 for u in all_usages if u.requires_migration),
        risk_level_counts=risk_counts,
        classification_counts=class_counts,
        inventory_matrix=matrix,
        migration_progress=_progress(org, all_usages),
        assets=assets,
        findings=findings,
        methodology=methodology(),
    )


def methodology() -> dict:
    return {
        "engine_version": ENGINE_VERSION,
        "classification_exposure": {k.value: v for k, v in CLASSIFICATION_EXPOSURE.items()},
        "status_factor": {k.value: v for k, v in STATUS_FACTOR.items()},
        "sensitivity_weight": {k.value: v for k, v in SENSITIVITY_WEIGHT.items()},
        "criticality_weight": {k.value: v for k, v in CRITICALITY_WEIGHT.items()},
        "risk_thresholds": [[t, lvl.value] for t, lvl in RISK_THRESHOLDS],
        "readiness_bands": [[t, b] for t, b in READINESS_BANDS],
        "formulas": {
            "usage_exposure": "classification_exposure x status_factor",
            "asset_exposure": "0.7 x max(usage_exposure) + 0.3 x mean(usage_exposure)",
            "asset_impact": "0.5 x sensitivity_weight + 0.5 x criticality_weight",
            "asset_readiness": "100 x (1 - asset_exposure)",
            "asset_risk_score": "100 x asset_exposure x asset_impact",
            "overall_readiness": "100 x (1 - sum(impact x exposure) / sum(impact))",
            "migration_priority": "risk_score x (1 + 0.05 x min(transitive_dependents, 10))",
        },
        "disclaimer": DISCLAIMER,
    }
