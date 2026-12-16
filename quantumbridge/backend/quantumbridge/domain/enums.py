"""Enumerations shared across the domain, persistence and API layers."""

from __future__ import annotations

from enum import Enum


class StrEnum(str, Enum):
    """String-valued enum (compatible with Python 3.11+ and JSON serialisation)."""

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.value


class CryptoPurpose(StrEnum):
    PUBLIC_KEY_ENCRYPTION = "public_key_encryption"
    DIGITAL_SIGNATURE = "digital_signature"
    KEY_ESTABLISHMENT = "key_establishment"
    SYMMETRIC_ENCRYPTION = "symmetric_encryption"
    HASHING = "hashing"


class AlgorithmFamily(StrEnum):
    """Broad construction family; used for display and grouping only."""

    RSA = "rsa"
    ELLIPTIC_CURVE = "elliptic_curve"
    FINITE_FIELD_DH = "finite_field_dh"
    BLOCK_CIPHER = "block_cipher"
    STREAM_CIPHER = "stream_cipher"
    HASH_FUNCTION = "hash_function"
    LATTICE = "lattice"
    HASH_BASED_SIGNATURE = "hash_based_signature"


class QuantumClassification(StrEnum):
    """Rule-based classification of an algorithm/key-size combination.

    These classes summarise widely published, qualitative guidance. They are NOT a
    prediction of when (or whether) a cryptographically relevant quantum computer
    will exist.
    """

    # Security rests on integer factoring / discrete logarithms, which Shor's
    # algorithm would solve efficiently on a large fault-tolerant quantum computer.
    QUANTUM_VULNERABLE = "quantum_vulnerable"
    # Already considered weak or deprecated against classical attackers today.
    CLASSICALLY_DEPRECATED = "classically_deprecated"
    # Grover-style search reduces the effective security margin; usually addressed
    # by moving to larger parameters rather than replacing the construction.
    REDUCED_MARGIN = "reduced_margin"
    # Classical construction generally considered to keep an adequate margin.
    QUANTUM_RESISTANT = "quantum_resistant"
    # Standardised post-quantum algorithm (NIST FIPS 203/204/205).
    POST_QUANTUM = "post_quantum"


class AssetType(StrEnum):
    DATABASE = "database"
    AUTHENTICATION_SERVER = "authentication_server"
    API = "api"
    COMMUNICATION_SERVICE = "communication_service"
    BACKUP_SYSTEM = "backup_system"
    NETWORK_GATEWAY = "network_gateway"
    WEB_APPLICATION = "web_application"
    KEY_MANAGEMENT = "key_management"
    IOT_DEVICE = "iot_device"


class DataSensitivity(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class BusinessCriticality(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class MigrationStatus(StrEnum):
    NOT_STARTED = "not_started"
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    MIGRATED = "migrated"
    NOT_REQUIRED = "not_required"


class RiskLevel(StrEnum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TemplateId(StrEnum):
    BANK = "bank"
    HOSPITAL = "hospital"
    TECHNOLOGY_COMPANY = "technology_company"
    TELECOMMUNICATIONS = "telecommunications"
    EMPTY = "empty"
