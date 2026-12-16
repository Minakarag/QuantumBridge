"""ORM table definitions with database-level constraints."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum as PyEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from ..domain.enums import (
    AssetType,
    BusinessCriticality,
    CryptoPurpose,
    DataSensitivity,
    MigrationStatus,
    TemplateId,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def enum_column(enum_cls: type[PyEnum], name: str) -> Enum:
    """Store enums as their string values with a CHECK constraint."""
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        length=40,
        values_callable=lambda e: [m.value for m in e],
    )


class Base(DeclarativeBase):
    pass


class OrganizationRow(Base):
    __tablename__ = "organizations"
    __table_args__ = (CheckConstraint("length(trim(name)) > 0", name="ck_org_name_nonempty"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    template: Mapped[TemplateId] = mapped_column(enum_column(TemplateId, "template_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    assets: Mapped[list["AssetRow"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan", passive_deletes=True,
        order_by="AssetRow.id",
    )
    dependencies: Mapped[list["DependencyRow"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan", passive_deletes=True,
        order_by="DependencyRow.id",
    )
    assessments: Mapped[list["AssessmentRow"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan", passive_deletes=True,
        order_by="AssessmentRow.id",
    )
    migration_plans: Mapped[list["MigrationPlanRow"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan", passive_deletes=True,
        order_by="MigrationPlanRow.id",
    )


class AssetRow(Base):
    __tablename__ = "assets"
    __table_args__ = (
        UniqueConstraint("organization_id", "name", name="uq_asset_name_per_org"),
        CheckConstraint("length(trim(name)) > 0", name="ck_asset_name_nonempty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    asset_type: Mapped[AssetType] = mapped_column(enum_column(AssetType, "asset_type"), nullable=False)
    data_sensitivity: Mapped[DataSensitivity] = mapped_column(
        enum_column(DataSensitivity, "data_sensitivity"), nullable=False
    )
    business_criticality: Mapped[BusinessCriticality] = mapped_column(
        enum_column(BusinessCriticality, "business_criticality"), nullable=False
    )
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    organization: Mapped[OrganizationRow] = relationship(back_populates="assets")
    usages: Mapped[list["CryptoUsageRow"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan", passive_deletes=True,
        order_by="CryptoUsageRow.id",
    )


class CryptoUsageRow(Base):
    __tablename__ = "crypto_usages"
    __table_args__ = (
        CheckConstraint("key_size IS NULL OR key_size > 0", name="ck_usage_key_size_positive"),
        CheckConstraint("length(algorithm) > 0", name="ck_usage_algorithm_nonempty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    purpose: Mapped[CryptoPurpose] = mapped_column(enum_column(CryptoPurpose, "crypto_purpose"), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(40), nullable=False)
    key_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    migration_status: Mapped[MigrationStatus] = mapped_column(
        enum_column(MigrationStatus, "migration_status"), nullable=False
    )
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    asset: Mapped[AssetRow] = relationship(back_populates="usages")


class DependencyRow(Base):
    __tablename__ = "dependencies"
    __table_args__ = (
        UniqueConstraint("source_asset_id", "target_asset_id", name="uq_dependency_pair"),
        CheckConstraint("source_asset_id <> target_asset_id", name="ck_dependency_no_self_loop"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_asset_id: Mapped[int] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    organization: Mapped[OrganizationRow] = relationship(back_populates="dependencies")


class AssessmentRow(Base):
    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint(
            "overall_readiness IS NULL OR (overall_readiness >= 0 AND overall_readiness <= 100)",
            name="ck_assessment_readiness_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    engine_version: Mapped[str] = mapped_column(String(40), nullable=False)
    overall_readiness: Mapped[float | None] = mapped_column(Float, nullable=True)
    result_json: Mapped[str] = mapped_column(Text, nullable=False)

    organization: Mapped[OrganizationRow] = relationship(back_populates="assessments")


class MigrationPlanRow(Base):
    __tablename__ = "migration_plans"
    __table_args__ = (
        UniqueConstraint("organization_id", "name", name="uq_plan_name_per_org"),
        CheckConstraint("length(trim(name)) > 0", name="ck_plan_name_nonempty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped[OrganizationRow] = relationship(back_populates="migration_plans")
    items: Mapped[list["MigrationPlanItemRow"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan", passive_deletes=True,
        order_by="MigrationPlanItemRow.id",
    )


class MigrationPlanItemRow(Base):
    __tablename__ = "migration_plan_items"
    __table_args__ = (
        UniqueConstraint("plan_id", "usage_id", name="uq_plan_item_usage"),
        CheckConstraint(
            "target_key_size IS NULL OR target_key_size > 0", name="ck_plan_item_key_size_positive"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(
        ForeignKey("migration_plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    usage_id: Mapped[int] = mapped_column(
        ForeignKey("crypto_usages.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_algorithm: Mapped[str] = mapped_column(String(40), nullable=False)
    target_key_size: Mapped[int | None] = mapped_column(Integer, nullable=True)

    plan: Mapped[MigrationPlanRow] = relationship(back_populates="items")
