import pytest

from quantumbridge.domain.assessment import (
    DISCLAIMER,
    assess_asset,
    assess_organization,
    assess_usage,
    risk_level,
)
from quantumbridge.domain.enums import (
    BusinessCriticality as C,
    CryptoPurpose as P,
    DataSensitivity as S,
    MigrationStatus as M,
    RiskLevel,
)

from .conftest import asset, org, usage


def test_usage_exposure_uses_classification_and_status():
    assert assess_usage(usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048)).exposure == 1.0
    assert assess_usage(usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048, M.IN_PROGRESS)).exposure == 0.6
    assert assess_usage(usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048, M.PLANNED)).exposure == 0.9
    assert assess_usage(usage(1, P.SYMMETRIC_ENCRYPTION, "AES", 128)).exposure == 0.35
    assert assess_usage(usage(1, P.SYMMETRIC_ENCRYPTION, "AES", 256)).exposure == 0.05
    assert assess_usage(usage(1, P.KEY_ESTABLISHMENT, "ML-KEM-768", None, M.MIGRATED)).exposure == 0.0


def test_usage_rationale_is_transparent():
    u = assess_usage(usage(7, P.KEY_ESTABLISHMENT, "ECDH", 256))
    assert "ECDH-256" in u.rationale and "quantum_vulnerable" in u.rationale
    assert u.requires_migration


def test_asset_exposure_formula():
    a = asset(1, "A", [usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048), usage(2, P.SYMMETRIC_ENCRYPTION, "AES", 256)])
    res = assess_asset(a)
    expected = 0.7 * 1.0 + 0.3 * (1.0 + 0.05) / 2
    assert res.exposure == pytest.approx(expected, abs=0.01)
    assert res.impact == 1.0
    assert res.readiness == pytest.approx(100 * (1 - expected), abs=0.01)
    assert res.risk_score == pytest.approx(100 * expected, abs=0.01)
    assert res.risk_level == RiskLevel.CRITICAL.value


def test_impact_scales_risk_but_not_readiness():
    us = [usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048)]
    hi = assess_asset(asset(1, "hi", us, S.RESTRICTED, C.CRITICAL))
    lo = assess_asset(asset(2, "lo", us, S.PUBLIC, C.LOW))
    assert hi.readiness == lo.readiness == 0.0
    assert hi.risk_score == 100.0
    assert lo.risk_score == 25.0
    assert lo.risk_level == RiskLevel.MEDIUM.value


def test_fully_pqc_asset_has_no_risk():
    a = asset(1, "pq", [usage(1, P.KEY_ESTABLISHMENT, "ML-KEM-768", None, M.MIGRATED),
                        usage(2, P.DIGITAL_SIGNATURE, "ML-DSA-65", None, M.MIGRATED)])
    res = assess_asset(a)
    assert res.readiness == 100.0 and res.risk_score == 0.0
    assert res.risk_level == RiskLevel.NONE.value
    assert not res.requires_migration


def test_not_required_on_vulnerable_usage_is_flagged():
    a = asset(1, "x", [usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048, M.NOT_REQUIRED)])
    assert any("not_required" in f for f in assess_asset(a).findings)


def test_risk_level_thresholds():
    assert risk_level(0) == RiskLevel.NONE
    assert risk_level(10) == RiskLevel.LOW
    assert risk_level(25) == RiskLevel.MEDIUM
    assert risk_level(50) == RiskLevel.HIGH
    assert risk_level(75) == RiskLevel.CRITICAL


def test_organization_readiness_is_impact_weighted():
    vulnerable = asset(1, "v", [usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048)], S.RESTRICTED, C.CRITICAL)
    safe = asset(2, "s", [usage(2, P.DIGITAL_SIGNATURE, "ML-DSA-65", None, M.MIGRATED)], S.PUBLIC, C.LOW)
    res = assess_organization(org([vulnerable, safe]))
    # weights 1.0 and 0.25; exposures 1.0 and 0.0
    assert res.overall_readiness == pytest.approx(100 * (1 - 1.0 / 1.25), abs=0.01)
    assert res.assets_requiring_migration == 1
    assert res.disclaimer == DISCLAIMER
    assert "formulas" in res.methodology


def test_empty_inventory_has_no_score():
    res = assess_organization(org([asset(1, "bare", [])]))
    assert res.overall_readiness is None
    assert res.readiness_band is None
    assert any("empty" in f.lower() for f in res.findings)


def test_migration_progress_counts():
    a = asset(1, "a", [
        usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048),
        usage(2, P.KEY_ESTABLISHMENT, "ECDH", 256, M.IN_PROGRESS),
        usage(3, P.KEY_ESTABLISHMENT, "ML-KEM-768", None, M.MIGRATED),
        usage(4, P.SYMMETRIC_ENCRYPTION, "AES", 256, M.NOT_REQUIRED),
    ])
    p = assess_organization(org([a])).migration_progress
    assert (p.tracked_usages, p.migrated, p.in_progress, p.not_started) == (3, 1, 1, 1)
    assert p.percent_complete == pytest.approx(33.33, abs=0.01)


def test_priority_increases_with_dependents():
    us = [usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048)]
    us2 = [usage(2, P.DIGITAL_SIGNATURE, "RSA", 2048)]
    us3 = [usage(3, P.DIGITAL_SIGNATURE, "RSA", 2048)]
    # 1 and 2 depend on 3
    res = assess_organization(org([asset(1, "a", us), asset(2, "b", us2), asset(3, "core", us3)], [(1, 3), (2, 3)]))
    by = {a.asset_name: a for a in res.assets}
    assert by["core"].transitive_dependents == 2
    assert by["core"].migration_priority > by["a"].migration_priority


def test_inventory_matrix_and_counts():
    a = asset(1, "a", [usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048), usage(2, P.HASHING, "SHA-256")])
    res = assess_organization(org([a]))
    assert res.inventory_matrix["digital_signature"]["quantum_vulnerable"] == 1
    assert res.inventory_matrix["hashing"]["quantum_resistant"] == 1
    assert res.classification_counts["quantum_vulnerable"] == 1


def test_assessment_is_deterministic():
    a = asset(1, "a", [usage(1, P.DIGITAL_SIGNATURE, "RSA", 2048), usage(2, P.SYMMETRIC_ENCRYPTION, "AES", 128)])
    snapshot = org([a, asset(2, "b", [usage(3, P.HASHING, "SHA-1")])], [(1, 2)])
    assert assess_organization(snapshot).to_dict() == assess_organization(snapshot).to_dict()
