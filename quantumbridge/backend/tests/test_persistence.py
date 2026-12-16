import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from quantumbridge.domain.enums import (
    AssetType,
    BusinessCriticality,
    CryptoPurpose,
    DataSensitivity,
    MigrationStatus,
    TemplateId,
)
from quantumbridge.persistence.orm import AssetRow, CryptoUsageRow, DependencyRow, OrganizationRow
from quantumbridge.services import assessments, exchange, inventory, migrations
from quantumbridge.services.errors import ConflictError, NotFoundError, ValidationFailed


def _bank(session, name="Bank"):
    return inventory.create_organization(session, name, TemplateId.BANK)


def test_template_instantiation_persists_everything(session):
    org = _bank(session)
    assert len(org.assets) == 10
    assert len(org.dependencies) == 14
    assert sum(len(a.usages) for a in org.assets) > 15


def test_duplicate_org_name_conflict(session):
    _bank(session)
    with pytest.raises(ConflictError):
        _bank(session)


def test_empty_name_rejected(session):
    with pytest.raises(ValidationFailed):
        inventory.create_organization(session, "   ")


def test_delete_cascades(session):
    org = _bank(session)
    assessments.save_assessment(session, org.id, "baseline")
    inventory.delete_organization(session, org.id)
    for model in (AssetRow, CryptoUsageRow, DependencyRow):
        assert session.scalars(select(model)).all() == []


def test_asset_delete_cascades_dependencies(session):
    org = _bank(session)
    kms = next(a for a in org.assets if a.name == "Hardware Key Manager")
    inventory.delete_asset(session, kms.id)
    deps = session.scalars(select(DependencyRow)).all()
    assert all(kms.id not in (d.source_asset_id, d.target_asset_id) for d in deps)
    assert len(deps) == 14 - 4


def test_db_check_constraint_blocks_self_loop(session):
    org = _bank(session)
    a = org.assets[0]
    session.add(DependencyRow(organization_id=org.id, source_asset_id=a.id, target_asset_id=a.id))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_db_foreign_keys_enforced(session):
    session.add(AssetRow(organization_id=999, name="orphan", asset_type=AssetType.API,
                         data_sensitivity=DataSensitivity.PUBLIC, business_criticality=BusinessCriticality.LOW))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_db_enum_check_constraint(session):
    from sqlalchemy import text
    org = _bank(session)
    with pytest.raises(IntegrityError):
        session.execute(text(
            "INSERT INTO assets (organization_id, name, asset_type, data_sensitivity, business_criticality, description) "
            "VALUES (:o, 'bad', 'spaceship', 'public', 'low', '')"), {"o": org.id})
        session.commit()
    session.rollback()


def test_asset_name_unique_per_org(session):
    org = _bank(session)
    with pytest.raises(ConflictError):
        inventory.create_asset(session, org.id, name="Payments API", asset_type=AssetType.API,
                               data_sensitivity=DataSensitivity.PUBLIC, business_criticality=BusinessCriticality.LOW)
    other = inventory.create_organization(session, "Other")
    inventory.create_asset(session, other.id, name="Payments API", asset_type=AssetType.API,
                           data_sensitivity=DataSensitivity.PUBLIC, business_criticality=BusinessCriticality.LOW)


def test_usage_validation_on_create_and_update(session):
    org = inventory.create_organization(session, "Org")
    a = inventory.create_asset(session, org.id, name="A", asset_type=AssetType.API,
                               data_sensitivity=DataSensitivity.INTERNAL, business_criticality=BusinessCriticality.MEDIUM)
    with pytest.raises(ValidationFailed):
        inventory.create_usage(session, a.id, purpose=CryptoPurpose.DIGITAL_SIGNATURE, algorithm="AES", key_size=256)
    with pytest.raises(ValidationFailed, match="migrated"):
        inventory.create_usage(session, a.id, purpose=CryptoPurpose.DIGITAL_SIGNATURE, algorithm="RSA",
                               key_size=2048, migration_status=MigrationStatus.MIGRATED)
    u = inventory.create_usage(session, a.id, purpose=CryptoPurpose.DIGITAL_SIGNATURE, algorithm="RSA", key_size=2048)
    u = inventory.update_usage(session, u.id, algorithm="ML-DSA-65", migration_status=MigrationStatus.MIGRATED)
    assert u.key_size is None  # default key size for ML-DSA (not applicable)
    with pytest.raises(ValidationFailed):
        inventory.update_usage(session, u.id, key_size=2048)


def test_dependency_across_orgs_rejected(session):
    a = _bank(session, "A")
    b = _bank(session, "B")
    with pytest.raises(ValidationFailed):
        inventory.create_dependency(session, a.id, a.assets[0].id, b.assets[0].id)


def test_saved_assessment_roundtrip(session):
    org = _bank(session)
    row = assessments.save_assessment(session, org.id, "baseline")
    rows = assessments.list_assessments(session, org.id)
    assert [r.id for r in rows] == [row.id]
    assert row.overall_readiness == assessments.run_assessment(session, org.id).overall_readiness
    assessments.delete_assessment(session, row.id)
    with pytest.raises(NotFoundError):
        assessments.get_assessment(session, row.id)


def test_plan_apply_updates_inventory(session):
    org = _bank(session)
    portal = next(a for a in org.assets if a.name == "Online Banking Portal")
    sig = next(u for u in portal.usages if u.purpose == CryptoPurpose.DIGITAL_SIGNATURE)
    before = assessments.run_assessment(session, org.id).overall_readiness
    plan = migrations.create_plan(session, org.id, "Phase 1",
                                  [{"usage_id": sig.id, "target_algorithm": "ML-DSA-65"}])
    migrations.apply_plan(session, plan.id)
    session.refresh(sig)
    assert sig.algorithm == "ML-DSA-65" and sig.migration_status == MigrationStatus.MIGRATED
    assert assessments.run_assessment(session, org.id).overall_readiness > before
    with pytest.raises(ConflictError):
        migrations.apply_plan(session, plan.id)


def test_export_import_roundtrip(session):
    org = _bank(session)
    portal = next(a for a in org.assets if a.name == "Online Banking Portal")
    migrations.create_plan(session, org.id, "Plan", [{"usage_id": portal.usages[0].id, "target_algorithm": "ML-KEM-768"}])
    assessments.save_assessment(session, org.id, "baseline")
    doc = exchange.export_organization(session, org.id)
    copy = exchange.import_organization(session, doc, name_override="Bank copy")
    doc2 = exchange.export_organization(session, copy.id)
    for key in ("assets", "dependencies", "migration_plans"):
        assert doc[key] == doc2[key]
    assert len(doc2["assessments"]) == 1
    a1 = assessments.run_assessment(session, org.id).to_dict()
    a2 = assessments.run_assessment(session, copy.id).to_dict()
    assert a1["overall_readiness"] == a2["overall_readiness"]


def test_import_rejects_bad_documents(session):
    with pytest.raises(ValidationFailed):
        exchange.import_organization(session, {"format": "something-else"})
    org = _bank(session)
    doc = exchange.export_organization(session, org.id)
    doc["assets"][0]["usages"][0]["algorithm"] = "ML-DSA-65"  # wrong purpose for key exchange
    with pytest.raises(ValidationFailed):
        exchange.import_organization(session, doc, name_override="Broken")
    assert session.scalar(select(OrganizationRow).where(OrganizationRow.name == "Broken")) is None


def test_file_database_persists_between_instances(tmp_path):
    from quantumbridge.persistence.database import Database
    url = f"sqlite:///{tmp_path / 'qb.db'}"
    with Database(url).session_factory() as s:
        inventory.create_organization(s, "Persisted", TemplateId.HOSPITAL)
    with Database(url).session_factory() as s:
        orgs = inventory.list_organizations(s)
        assert [o.name for o in orgs] == ["Persisted"]
        assert len(orgs[0].assets) == 9
