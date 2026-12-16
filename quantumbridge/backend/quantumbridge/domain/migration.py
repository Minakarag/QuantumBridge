"""Migration target validation and before/after simulation (pure, side-effect free)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .assessment import AssessmentResult, assess_organization
from .catalog import CATALOG, RECOMMENDED_TARGETS, UnknownAlgorithmError, get_algorithm
from .enums import MigrationStatus, QuantumClassification
from .models import CryptoUsage, OrganizationSnapshot

SAFE_TARGET_CLASSES = frozenset(
    {QuantumClassification.POST_QUANTUM, QuantumClassification.QUANTUM_RESISTANT}
)


@dataclass(frozen=True)
class MigrationItem:
    usage_id: int
    target_algorithm: str
    target_key_size: int | None = None


@dataclass
class ItemValidation:
    usage_id: int
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class MigrationValidationError(ValueError):
    def __init__(self, results: list[ItemValidation]):
        self.results = results
        msgs = [f"usage {r.usage_id}: {e}" for r in results for e in r.errors]
        super().__init__("; ".join(msgs) or "Invalid migration plan")


def validate_item(usage: CryptoUsage | None, item: MigrationItem) -> ItemValidation:
    result = ItemValidation(usage_id=item.usage_id, valid=True)
    if usage is None:
        result.errors.append("Usage does not exist in this organisation")
        result.valid = False
        return result
    try:
        spec = get_algorithm(item.target_algorithm)
    except UnknownAlgorithmError as exc:
        result.errors.append(str(exc))
        result.valid = False
        return result
    if usage.purpose not in spec.purposes:
        allowed = ", ".join(sorted(p.value for p in spec.purposes))
        result.errors.append(
            f"{spec.id} is not compatible with purpose {usage.purpose.value} "
            f"(supports: {allowed})"
        )
    else:
        try:
            cls = spec.classify(item.target_key_size)
        except ValueError as exc:
            result.errors.append(str(exc))
        else:
            if cls not in SAFE_TARGET_CLASSES:
                result.errors.append(
                    f"{spec.id} with key size {item.target_key_size} is classified "
                    f"{cls.value}; migration targets must be post_quantum or quantum_resistant"
                )
    if usage.algorithm == item.target_algorithm and usage.key_size == item.target_key_size:
        result.errors.append("Target is identical to the current configuration")
    current_cls = get_algorithm(usage.algorithm).classify(usage.key_size)
    if current_cls in SAFE_TARGET_CLASSES and not result.errors:
        result.warnings.append(
            f"Current configuration is already {current_cls.value}; migration is optional"
        )
    result.valid = not result.errors
    return result


def validate_plan(org: OrganizationSnapshot, items: list[MigrationItem]) -> list[ItemValidation]:
    index = org.usage_index()
    results: list[ItemValidation] = []
    seen: set[int] = set()
    for item in items:
        usage = index.get(item.usage_id)
        res = validate_item(usage[1] if usage else None, item)
        if item.usage_id in seen:
            res.errors.append("Usage appears more than once in the plan")
            res.valid = False
        seen.add(item.usage_id)
        results.append(res)
    return results


def apply_items(org: OrganizationSnapshot, items: list[MigrationItem]) -> OrganizationSnapshot:
    """Return a *copy* of ``org`` with the items applied and marked as migrated."""
    results = validate_plan(org, items)
    if not all(r.valid for r in results):
        raise MigrationValidationError(results)
    after = org.clone()
    index = after.usage_index()
    for item in items:
        _, usage = index[item.usage_id]
        usage.algorithm = item.target_algorithm
        usage.key_size = item.target_key_size
        usage.migration_status = MigrationStatus.MIGRATED
    return after


@dataclass
class AssetDelta:
    asset_id: int
    asset_name: str
    readiness_before: float | None
    readiness_after: float | None
    risk_before: float
    risk_after: float
    risk_level_before: str
    risk_level_after: str


@dataclass
class MigrationComparison:
    before: AssessmentResult
    after: AssessmentResult
    readiness_delta: float | None
    assets_requiring_migration_delta: int
    asset_deltas: list[AssetDelta]
    validations: list[ItemValidation]


def simulate(org: OrganizationSnapshot, items: list[MigrationItem]) -> MigrationComparison:
    before = assess_organization(org)
    after_org = apply_items(org, items)
    after = assess_organization(after_org)
    before_assets = {a.asset_id: a for a in before.assets}
    deltas = []
    for a in after.assets:
        b = before_assets[a.asset_id]
        if b.risk_score != a.risk_score or b.readiness != a.readiness:
            deltas.append(
                AssetDelta(
                    asset_id=a.asset_id,
                    asset_name=a.asset_name,
                    readiness_before=b.readiness,
                    readiness_after=a.readiness,
                    risk_before=b.risk_score,
                    risk_after=a.risk_score,
                    risk_level_before=b.risk_level,
                    risk_level_after=a.risk_level,
                )
            )
    delta = (
        round(after.overall_readiness - before.overall_readiness, 2)
        if before.overall_readiness is not None and after.overall_readiness is not None
        else None
    )
    return MigrationComparison(
        before=before,
        after=after,
        readiness_delta=delta,
        assets_requiring_migration_delta=after.assets_requiring_migration
        - before.assets_requiring_migration,
        asset_deltas=deltas,
        validations=validate_plan(org, items),
    )


def suggest_targets(usage: CryptoUsage) -> list[MigrationItem]:
    """Recommended, purpose-compatible targets for a usage (excluding its current config)."""
    return [
        MigrationItem(usage.id, alg, ks)
        for alg, ks in RECOMMENDED_TARGETS[usage.purpose]
        if not (alg == usage.algorithm and ks == usage.key_size) and alg in CATALOG
    ]


def compatible_targets(usage: CryptoUsage) -> list[tuple[str, int | None]]:
    """Every catalogue configuration that is a valid target for this usage's purpose."""
    out: list[tuple[str, int | None]] = []
    for spec in CATALOG.values():
        if usage.purpose not in spec.purposes:
            continue
        sizes: list[int | None] = list(spec.key_sizes) if spec.key_size_applicable else [None]
        for ks in sizes:
            if spec.classify(ks) in SAFE_TARGET_CLASSES:
                out.append((spec.id, ks))
    return out
