"""Deterministic synthetic infrastructure templates.

All names are generic and fictional. Templates contain no personal, proprietary or
company-specific information. Instantiating a template always yields the same assets,
cryptographic usages and dependencies, which keeps sample data reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .catalog import validate_crypto_config
from .enums import (
    AssetType as T,
    BusinessCriticality as C,
    CryptoPurpose as P,
    DataSensitivity as S,
    MigrationStatus as M,
    TemplateId,
)


@dataclass(frozen=True)
class UsageSpec:
    purpose: P
    algorithm: str
    key_size: int | None
    status: M = M.NOT_STARTED
    description: str = ""


@dataclass(frozen=True)
class AssetSpec:
    name: str
    asset_type: T
    sensitivity: S
    criticality: C
    description: str
    usages: tuple[UsageSpec, ...] = ()


@dataclass(frozen=True)
class TemplateSpec:
    id: TemplateId
    name: str
    description: str
    assets: tuple[AssetSpec, ...] = ()
    # (dependent asset name, dependency asset name, description)
    dependencies: tuple[tuple[str, str, str], ...] = field(default_factory=tuple)


def U(purpose: P, alg: str, ks: int | None = None, status: M = M.NOT_STARTED, desc: str = "") -> UsageSpec:
    return UsageSpec(purpose, alg, ks, status, desc)


TLS_KEX = lambda alg="ECDH", ks=256, st=M.NOT_STARTED: U(P.KEY_ESTABLISHMENT, alg, ks, st, "TLS key exchange")  # noqa: E731
TLS_CERT = lambda alg="RSA", ks=2048, st=M.NOT_STARTED: U(P.DIGITAL_SIGNATURE, alg, ks, st, "TLS server certificate")  # noqa: E731

BANK = TemplateSpec(
    id=TemplateId.BANK,
    name="Retail bank",
    description="Synthetic retail bank with online banking, payments and core ledger.",
    assets=(
        AssetSpec("Online Banking Portal", T.WEB_APPLICATION, S.CONFIDENTIAL, C.CRITICAL,
                  "Customer-facing web banking front end.",
                  (TLS_KEX("X25519", None), TLS_CERT("RSA", 2048),
                   U(P.HASHING, "SHA-256", None, desc="Session token integrity"))),
        AssetSpec("Mobile API Gateway", T.NETWORK_GATEWAY, S.CONFIDENTIAL, C.CRITICAL,
                  "Edge gateway terminating TLS for mobile apps.",
                  (TLS_KEX("ECDH", 256, M.IN_PROGRESS), TLS_CERT("ECDSA", 256))),
        AssetSpec("Identity Provider", T.AUTHENTICATION_SERVER, S.RESTRICTED, C.CRITICAL,
                  "Customer and staff authentication; issues signed tokens.",
                  (U(P.DIGITAL_SIGNATURE, "RSA", 2048, desc="Token signing (JWT)"),
                   U(P.HASHING, "SHA-256", None, desc="Credential hashing pipeline input"),
                   TLS_KEX())),
        AssetSpec("Payments API", T.API, S.RESTRICTED, C.CRITICAL,
                  "Initiates and authorises payments.",
                  (TLS_KEX(), U(P.DIGITAL_SIGNATURE, "ECDSA", 384, desc="Payment message signing"),
                   U(P.SYMMETRIC_ENCRYPTION, "AES", 256, desc="Field-level encryption"))),
        AssetSpec("Core Banking Ledger", T.DATABASE, S.RESTRICTED, C.CRITICAL,
                  "System of record for accounts and balances.",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 256, M.NOT_REQUIRED, "Encryption at rest"),
                   U(P.KEY_ESTABLISHMENT, "RSA", 3072, desc="Key wrapping for data keys"))),
        AssetSpec("Card Data Vault", T.DATABASE, S.RESTRICTED, C.HIGH,
                  "Tokenised card data store.",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 128, desc="Token vault encryption"),
                   U(P.HASHING, "SHA-1", None, desc="Legacy token lookup hash"))),
        AssetSpec("Hardware Key Manager", T.KEY_MANAGEMENT, S.RESTRICTED, C.CRITICAL,
                  "Key management service backed by HSMs.",
                  (U(P.PUBLIC_KEY_ENCRYPTION, "RSA", 4096, desc="Key export wrapping"),
                   U(P.DIGITAL_SIGNATURE, "ML-DSA-65", None, M.MIGRATED, "Firmware attestation"))),
        AssetSpec("Interbank Messaging", T.COMMUNICATION_SERVICE, S.RESTRICTED, C.HIGH,
                  "Secure messaging with partner institutions.",
                  (U(P.DIGITAL_SIGNATURE, "RSA", 2048, desc="Message signing"),
                   U(P.KEY_ESTABLISHMENT, "DH", 2048, desc="Channel key agreement"))),
        AssetSpec("Nightly Backup", T.BACKUP_SYSTEM, S.RESTRICTED, C.MEDIUM,
                  "Encrypted off-site backups (long retention).",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 256, desc="Backup encryption"),
                   U(P.PUBLIC_KEY_ENCRYPTION, "RSA", 2048, desc="Backup key escrow"))),
        AssetSpec("Branch VPN Gateway", T.NETWORK_GATEWAY, S.INTERNAL, C.HIGH,
                  "Site-to-site VPN for branch offices.",
                  (U(P.KEY_ESTABLISHMENT, "DH", 1024, desc="IKE key exchange (legacy group)"),
                   U(P.SYMMETRIC_ENCRYPTION, "3DES", 168, desc="Legacy tunnel cipher"))),
    ),
    dependencies=(
        ("Online Banking Portal", "Identity Provider", "Login and session tokens"),
        ("Online Banking Portal", "Payments API", "Payment initiation"),
        ("Mobile API Gateway", "Identity Provider", "Token validation"),
        ("Mobile API Gateway", "Payments API", "Payment routing"),
        ("Payments API", "Core Banking Ledger", "Balance updates"),
        ("Payments API", "Card Data Vault", "Card tokenisation"),
        ("Payments API", "Interbank Messaging", "Clearing messages"),
        ("Payments API", "Hardware Key Manager", "Signing keys"),
        ("Identity Provider", "Hardware Key Manager", "Token signing keys"),
        ("Core Banking Ledger", "Hardware Key Manager", "Data encryption keys"),
        ("Card Data Vault", "Hardware Key Manager", "Vault keys"),
        ("Nightly Backup", "Core Banking Ledger", "Backs up ledger"),
        ("Nightly Backup", "Card Data Vault", "Backs up vault"),
        ("Interbank Messaging", "Branch VPN Gateway", "Legacy branch connectivity"),
    ),
)

HOSPITAL = TemplateSpec(
    id=TemplateId.HOSPITAL,
    name="Regional hospital",
    description="Synthetic hospital with health records, imaging and clinical devices.",
    assets=(
        AssetSpec("Patient Portal", T.WEB_APPLICATION, S.RESTRICTED, C.HIGH,
                  "Appointment booking and results viewing.",
                  (TLS_KEX("X25519", None), TLS_CERT("RSA", 2048))),
        AssetSpec("Clinical Directory", T.AUTHENTICATION_SERVER, S.CONFIDENTIAL, C.CRITICAL,
                  "Staff single sign-on and badge authentication.",
                  (U(P.DIGITAL_SIGNATURE, "RSA", 2048, desc="SAML assertion signing"),
                   U(P.HASHING, "SHA-256", None), TLS_KEX())),
        AssetSpec("Health Records Database", T.DATABASE, S.RESTRICTED, C.CRITICAL,
                  "Electronic health records (long confidentiality lifetime).",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 256, M.NOT_REQUIRED, "Encryption at rest"),
                   U(P.KEY_ESTABLISHMENT, "RSA", 2048, desc="Replication channel key transport"))),
        AssetSpec("Clinical Integration API", T.API, S.RESTRICTED, C.CRITICAL,
                  "HL7/FHIR-style integration between clinical systems.",
                  (TLS_KEX("ECDH", 384, M.PLANNED), TLS_CERT("ECDSA", 384))),
        AssetSpec("Imaging Archive", T.DATABASE, S.RESTRICTED, C.HIGH,
                  "Medical imaging storage.",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 128), U(P.HASHING, "MD5", None, desc="Legacy image checksums"))),
        AssetSpec("Infusion Pump Network", T.IOT_DEVICE, S.CONFIDENTIAL, C.CRITICAL,
                  "Connected bedside devices (long device lifetime).",
                  (U(P.DIGITAL_SIGNATURE, "ECDSA", 256, desc="Firmware signature verification"),
                   U(P.SYMMETRIC_ENCRYPTION, "AES", 128, desc="Device telemetry"))),
        AssetSpec("Staff Messaging", T.COMMUNICATION_SERVICE, S.CONFIDENTIAL, C.MEDIUM,
                  "Secure clinical messaging.",
                  (U(P.KEY_ESTABLISHMENT, "X25519", None, M.IN_PROGRESS, "End-to-end session keys"),
                   U(P.DIGITAL_SIGNATURE, "Ed25519", None))),
        AssetSpec("Records Backup", T.BACKUP_SYSTEM, S.RESTRICTED, C.MEDIUM,
                  "Encrypted backups of clinical data.",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 256), U(P.PUBLIC_KEY_ENCRYPTION, "RSA", 3072, desc="Backup key wrapping"))),
        AssetSpec("Hospital Edge Firewall", T.NETWORK_GATEWAY, S.INTERNAL, C.HIGH,
                  "Perimeter gateway and remote access VPN.",
                  (U(P.KEY_ESTABLISHMENT, "DH", 2048), TLS_CERT("RSA", 2048))),
    ),
    dependencies=(
        ("Patient Portal", "Clinical Integration API", "Results retrieval"),
        ("Patient Portal", "Hospital Edge Firewall", "Ingress"),
        ("Clinical Integration API", "Health Records Database", "Record access"),
        ("Clinical Integration API", "Imaging Archive", "Image retrieval"),
        ("Clinical Integration API", "Clinical Directory", "Service authentication"),
        ("Infusion Pump Network", "Clinical Integration API", "Dose orders"),
        ("Staff Messaging", "Clinical Directory", "User authentication"),
        ("Records Backup", "Health Records Database", "Backs up records"),
        ("Records Backup", "Imaging Archive", "Backs up images"),
    ),
)

TECH = TemplateSpec(
    id=TemplateId.TECHNOLOGY_COMPANY,
    name="SaaS technology company",
    description="Synthetic software-as-a-service provider with a public API and CI pipeline.",
    assets=(
        AssetSpec("Public Web App", T.WEB_APPLICATION, S.INTERNAL, C.HIGH,
                  "Marketing site and customer dashboard.",
                  (TLS_KEX("X25519", None, M.IN_PROGRESS), TLS_CERT("ECDSA", 256))),
        AssetSpec("Edge Load Balancer", T.NETWORK_GATEWAY, S.INTERNAL, C.CRITICAL,
                  "TLS termination for all public traffic.",
                  (TLS_KEX("ML-KEM-768", None, M.MIGRATED), TLS_CERT("ECDSA", 256))),
        AssetSpec("Customer API", T.API, S.CONFIDENTIAL, C.CRITICAL,
                  "Public REST API used by customers.",
                  (U(P.DIGITAL_SIGNATURE, "Ed25519", None, desc="Webhook signing"),
                   U(P.HASHING, "SHA-256", None, desc="API key hashing input"))),
        AssetSpec("OAuth Server", T.AUTHENTICATION_SERVER, S.RESTRICTED, C.CRITICAL,
                  "Issues access tokens.",
                  (U(P.DIGITAL_SIGNATURE, "RSA", 2048, M.PLANNED, "Access token signing"), TLS_KEX())),
        AssetSpec("Tenant Database", T.DATABASE, S.CONFIDENTIAL, C.CRITICAL,
                  "Multi-tenant application data.",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 256, M.NOT_REQUIRED, "Encryption at rest"),)),
        AssetSpec("Secrets Manager", T.KEY_MANAGEMENT, S.RESTRICTED, C.CRITICAL,
                  "Stores service credentials and data keys.",
                  (U(P.PUBLIC_KEY_ENCRYPTION, "RSA", 4096, desc="Envelope key wrapping"),
                   U(P.SYMMETRIC_ENCRYPTION, "AES", 256))),
        AssetSpec("Build Pipeline", T.API, S.INTERNAL, C.HIGH,
                  "CI/CD system producing signed release artefacts.",
                  (U(P.DIGITAL_SIGNATURE, "RSA", 3072, desc="Release artefact signing"),
                   U(P.HASHING, "SHA-256", None))),
        AssetSpec("Event Bus", T.COMMUNICATION_SERVICE, S.CONFIDENTIAL, C.HIGH,
                  "Internal message streaming.",
                  (U(P.KEY_ESTABLISHMENT, "ECDH", 256), U(P.SYMMETRIC_ENCRYPTION, "ChaCha20-Poly1305", 256))),
        AssetSpec("Snapshot Backups", T.BACKUP_SYSTEM, S.CONFIDENTIAL, C.MEDIUM,
                  "Database snapshots.",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 256),)),
    ),
    dependencies=(
        ("Public Web App", "Edge Load Balancer", "Ingress"),
        ("Public Web App", "Customer API", "Dashboard data"),
        ("Customer API", "Edge Load Balancer", "Ingress"),
        ("Customer API", "OAuth Server", "Token validation"),
        ("Customer API", "Tenant Database", "Data access"),
        ("Customer API", "Event Bus", "Async jobs"),
        ("OAuth Server", "Secrets Manager", "Signing keys"),
        ("Tenant Database", "Secrets Manager", "Data keys"),
        ("Event Bus", "Customer API", "Callbacks"),
        ("Build Pipeline", "Secrets Manager", "Release signing keys"),
        ("Snapshot Backups", "Tenant Database", "Backs up tenant data"),
    ),
)

TELECOM = TemplateSpec(
    id=TemplateId.TELECOMMUNICATIONS,
    name="Telecommunications operator",
    description="Synthetic (simplified) operator with subscriber management and signalling. "
    "A richer telecom/IoT template is a roadmap item.",
    assets=(
        AssetSpec("Subscriber Database", T.DATABASE, S.RESTRICTED, C.CRITICAL,
                  "Subscriber identities and long-term keys.",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 128, desc="Subscriber key storage"),)),
        AssetSpec("Authentication Centre", T.AUTHENTICATION_SERVER, S.RESTRICTED, C.CRITICAL,
                  "Subscriber authentication function.",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 128), U(P.HASHING, "SHA-256", None))),
        AssetSpec("Signalling Gateway", T.NETWORK_GATEWAY, S.CONFIDENTIAL, C.CRITICAL,
                  "Inter-operator signalling edge.",
                  (U(P.KEY_ESTABLISHMENT, "ECDH", 256), TLS_CERT("ECDSA", 256))),
        AssetSpec("Provisioning API", T.API, S.CONFIDENTIAL, C.HIGH,
                  "Service activation for retail systems.",
                  (TLS_KEX(), TLS_CERT("RSA", 2048))),
        AssetSpec("Customer Self-care Portal", T.WEB_APPLICATION, S.CONFIDENTIAL, C.MEDIUM,
                  "Account management for customers.",
                  (TLS_KEX("X25519", None), TLS_CERT("RSA", 2048))),
        AssetSpec("Operator PKI", T.KEY_MANAGEMENT, S.RESTRICTED, C.CRITICAL,
                  "Issues device and network-element certificates.",
                  (U(P.DIGITAL_SIGNATURE, "RSA", 4096, desc="Root CA signing"),
                   U(P.DIGITAL_SIGNATURE, "SLH-DSA-SHA2-128s", None, M.IN_PROGRESS, "Pilot PQ root"))),
        AssetSpec("CDR Archive", T.BACKUP_SYSTEM, S.CONFIDENTIAL, C.MEDIUM,
                  "Call-detail record archive.",
                  (U(P.SYMMETRIC_ENCRYPTION, "AES", 256), U(P.HASHING, "SHA-1", None))),
    ),
    dependencies=(
        ("Customer Self-care Portal", "Provisioning API", "Account changes"),
        ("Provisioning API", "Subscriber Database", "Subscriber records"),
        ("Authentication Centre", "Subscriber Database", "Long-term keys"),
        ("Signalling Gateway", "Authentication Centre", "Roaming authentication"),
        ("Signalling Gateway", "Operator PKI", "Certificates"),
        ("Provisioning API", "Operator PKI", "Certificates"),
        ("CDR Archive", "Signalling Gateway", "Usage records"),
    ),
)

EMPTY = TemplateSpec(
    id=TemplateId.EMPTY,
    name="Empty organisation",
    description="No predefined assets; build the inventory manually.",
)

TEMPLATES: dict[TemplateId, TemplateSpec] = {
    t.id: t for t in (BANK, HOSPITAL, TECH, TELECOM, EMPTY)
}


def get_template(template_id: TemplateId | str) -> TemplateSpec:
    try:
        return TEMPLATES[TemplateId(template_id)]
    except ValueError:
        raise ValueError(f"Unknown template: {template_id!r}") from None


def validate_template(t: TemplateSpec) -> None:
    """Sanity-check a template (used by tests)."""
    names = [a.name for a in t.assets]
    if len(names) != len(set(names)):
        raise ValueError(f"Duplicate asset names in template {t.id}")
    for a in t.assets:
        for u in a.usages:
            validate_crypto_config(u.algorithm, u.purpose, u.key_size)
    for src, dst, _ in t.dependencies:
        if src not in names or dst not in names or src == dst:
            raise ValueError(f"Invalid dependency {src} -> {dst} in template {t.id}")
