import pytest

from quantumbridge.domain.enums import CryptoPurpose as P, MigrationStatus as M
from quantumbridge.domain.migration import (
    MigrationItem,
    MigrationValidationError,
    apply_items,
    compatible_targets,
    simulate,
    suggest_targets,
    validate_plan,
)

from .conftest import asset, org, usage


@pytest.fixture()
def snapshot():
    return org([
        asset(1, "gw", [usage(1, P.KEY_ESTABLISHMENT, "ECDH", 256), usage(2, P.DIGITAL_SIGNATURE, "RSA", 2048)]),
        asset(2, "db", [usage(3, P.SYMMETRIC_ENCRYPTION, "AES", 128), usage(4, P.PUBLIC_KEY_ENCRYPTION, "RSA", 3072)]),
    ], [(1, 2)])


def _errors(snapshot, *items):
    return [r.errors for r in validate_plan(snapshot, list(items))]


def test_valid_targets_by_purpose(snapshot):
    res = validate_plan(snapshot, [
        MigrationItem(1, "ML-KEM-768"),
        MigrationItem(2, "ML-DSA-65"),
        MigrationItem(3, "AES", 256),
        MigrationItem(4, "ML-KEM-1024"),
    ])
    assert all(r.valid for r in res), res


@pytest.mark.parametrize("item,needle", [
    (MigrationItem(1, "ML-DSA-65"), "not compatible with purpose key_establishment"),
    (MigrationItem(2, "ML-KEM-768"), "not compatible with purpose digital_signature"),
    (MigrationItem(3, "ML-KEM-768"), "not compatible"),
    (MigrationItem(3, "AES", 128), "Target is identical"),
    (MigrationItem(2, "ECDSA", 384), "migration targets must be"),
    (MigrationItem(1, "ML-KEM-768", 768), "not applicable"),
    (MigrationItem(3, "AES", 512), "not valid"),
    (MigrationItem(1, "NOPE"), "Unknown algorithm"),
    (MigrationItem(99, "ML-KEM-768"), "does not exist"),
])
def test_invalid_targets(snapshot, item, needle):
    errors = _errors(snapshot, item)[0]
    assert any(needle in e for e in errors), errors


def test_aes128_rejected_as_target():
    o = org([asset(1, "x", [usage(1, P.SYMMETRIC_ENCRYPTION, "3DES", 168)])])
    errs = _errors(o, MigrationItem(1, "AES", 128))[0]
    assert any("reduced_margin" in e for e in errs)


def test_duplicate_usage_in_plan(snapshot):
    res = validate_plan(snapshot, [MigrationItem(1, "ML-KEM-768"), MigrationItem(1, "ML-KEM-1024")])
    assert res[0].valid and not res[1].valid


def test_simulate_improves_readiness_without_mutating(snapshot):
    before_alg = snapshot.assets[0].usages[0].algorithm
    cmp = simulate(snapshot, [MigrationItem(1, "ML-KEM-768"), MigrationItem(2, "ML-DSA-65")])
    assert snapshot.assets[0].usages[0].algorithm == before_alg
    assert cmp.after.overall_readiness > cmp.before.overall_readiness
    assert cmp.readiness_delta == pytest.approx(cmp.after.overall_readiness - cmp.before.overall_readiness, abs=0.01)
    gw = next(d for d in cmp.asset_deltas if d.asset_name == "gw")
    assert gw.risk_after < gw.risk_before
    assert cmp.after.migration_progress.migrated == 2


def test_full_migration_reaches_high_readiness(snapshot):
    cmp = simulate(snapshot, [
        MigrationItem(1, "ML-KEM-768"), MigrationItem(2, "ML-DSA-65"),
        MigrationItem(3, "AES", 256), MigrationItem(4, "ML-KEM-1024"),
    ])
    assert cmp.after.assets_requiring_migration == 0
    assert cmp.after.overall_readiness >= 95


def test_apply_items_rejects_invalid(snapshot):
    with pytest.raises(MigrationValidationError):
        apply_items(snapshot, [MigrationItem(1, "ML-DSA-65")])


def test_apply_marks_migrated(snapshot):
    after = apply_items(snapshot, [MigrationItem(1, "ML-KEM-768")])
    u = after.usage_index()[1][1]
    assert u.algorithm == "ML-KEM-768" and u.key_size is None and u.migration_status == M.MIGRATED


def test_suggestions_and_compatible_targets(snapshot):
    u = snapshot.assets[0].usages[1]  # RSA signature
    assert [i.target_algorithm for i in suggest_targets(u)][0] == "ML-DSA-65"
    algs = {a for a, _ in compatible_targets(u)}
    assert {"ML-DSA-44", "ML-DSA-65", "SLH-DSA-SHA2-128s"} <= algs
    assert not algs & {"ML-KEM-768", "RSA", "AES"}
