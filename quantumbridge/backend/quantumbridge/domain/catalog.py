"""Catalogue of representative cryptographic algorithms.

The catalogue is *descriptive metadata only*. QuantumBridge never implements or
executes cryptographic primitives; future benchmarking work must use established
libraries (see ROADMAP.md).

Classification rules (summarised, qualitative):

* RSA, finite-field Diffie-Hellman and elliptic-curve schemes (ECDSA, ECDH, X25519,
  Ed25519) rely on problems that Shor's algorithm would solve on a sufficiently large
  fault-tolerant quantum computer. Increasing the key size does not change that
  classification, so all key sizes are ``QUANTUM_VULNERABLE``. Sizes that are already
  weak classically (e.g. RSA-1024) are ``CLASSICALLY_DEPRECATED``.
* Symmetric ciphers and hash functions are affected by Grover-style search, which at
  most gives a quadratic speed-up. AES-128 is flagged as ``REDUCED_MARGIN`` for
  long-lived data; AES-192/256, ChaCha20-Poly1305 and SHA-2/SHA-3 with >=256-bit
  outputs are ``QUANTUM_RESISTANT``. 3DES, SHA-1 and MD5 are ``CLASSICALLY_DEPRECATED``.
* ML-KEM (FIPS 203), ML-DSA (FIPS 204) and SLH-DSA (FIPS 205) are ``POST_QUANTUM``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .enums import AlgorithmFamily, CryptoPurpose, QuantumClassification

P = CryptoPurpose
Q = QuantumClassification


@dataclass(frozen=True)
class AlgorithmSpec:
    id: str
    name: str
    family: AlgorithmFamily
    purposes: frozenset[CryptoPurpose]
    # Allowed key sizes in bits. Empty => key size is not applicable (fixed by the
    # parameter set, e.g. ML-KEM-768, or not a keyed primitive, e.g. SHA-256).
    key_sizes: tuple[int, ...] = ()
    default_key_size: int | None = None
    # Classification per key size; ``None`` key covers algorithms without key sizes.
    classification: dict[int | None, QuantumClassification] = field(default_factory=dict)
    standard: str = ""
    notes: str = ""

    @property
    def key_size_applicable(self) -> bool:
        return bool(self.key_sizes)

    def classify(self, key_size: int | None) -> QuantumClassification:
        if self.key_size_applicable:
            if key_size not in self.key_sizes:
                raise ValueError(
                    f"Key size {key_size!r} is not valid for {self.id}; "
                    f"allowed: {list(self.key_sizes)}"
                )
            return self.classification[key_size]
        if key_size is not None:
            raise ValueError(f"Key size is not applicable to {self.id}")
        return self.classification[None]

    @property
    def is_quantum_safe_target(self) -> bool:
        """Whether at least one configuration is acceptable as a migration target."""
        return any(c in _SAFE_TARGET_CLASSES for c in self.classification.values())


_SAFE_TARGET_CLASSES = frozenset({Q.POST_QUANTUM, Q.QUANTUM_RESISTANT})


def _same(cls: QuantumClassification, sizes: tuple[int, ...]) -> dict[int | None, QuantumClassification]:
    return {s: cls for s in sizes}


_ALGORITHMS: list[AlgorithmSpec] = [
    # --- Classical public-key (Shor-vulnerable) ------------------------------------
    AlgorithmSpec(
        id="RSA",
        name="RSA",
        family=AlgorithmFamily.RSA,
        purposes=frozenset({P.PUBLIC_KEY_ENCRYPTION, P.DIGITAL_SIGNATURE, P.KEY_ESTABLISHMENT}),
        key_sizes=(1024, 2048, 3072, 4096),
        default_key_size=2048,
        classification={
            1024: Q.CLASSICALLY_DEPRECATED,
            2048: Q.QUANTUM_VULNERABLE,
            3072: Q.QUANTUM_VULNERABLE,
            4096: Q.QUANTUM_VULNERABLE,
        },
        standard="PKCS #1 / RFC 8017",
        notes="Integer factoring; larger moduli do not provide quantum resistance.",
    ),
    AlgorithmSpec(
        id="ECDSA",
        name="ECDSA",
        family=AlgorithmFamily.ELLIPTIC_CURVE,
        purposes=frozenset({P.DIGITAL_SIGNATURE}),
        key_sizes=(256, 384, 521),
        default_key_size=256,
        classification=_same(Q.QUANTUM_VULNERABLE, (256, 384, 521)),
        standard="FIPS 186-5",
        notes="Elliptic-curve discrete logarithm (P-256/P-384/P-521).",
    ),
    AlgorithmSpec(
        id="Ed25519",
        name="Ed25519 (EdDSA)",
        family=AlgorithmFamily.ELLIPTIC_CURVE,
        purposes=frozenset({P.DIGITAL_SIGNATURE}),
        classification={None: Q.QUANTUM_VULNERABLE},
        standard="RFC 8032 / FIPS 186-5",
        notes="Elliptic-curve discrete logarithm.",
    ),
    AlgorithmSpec(
        id="ECDH",
        name="ECDH",
        family=AlgorithmFamily.ELLIPTIC_CURVE,
        purposes=frozenset({P.KEY_ESTABLISHMENT}),
        key_sizes=(256, 384, 521),
        default_key_size=256,
        classification=_same(Q.QUANTUM_VULNERABLE, (256, 384, 521)),
        standard="NIST SP 800-56A",
        notes="Elliptic-curve Diffie-Hellman over NIST curves.",
    ),
    AlgorithmSpec(
        id="X25519",
        name="X25519",
        family=AlgorithmFamily.ELLIPTIC_CURVE,
        purposes=frozenset({P.KEY_ESTABLISHMENT}),
        classification={None: Q.QUANTUM_VULNERABLE},
        standard="RFC 7748",
        notes="Commonly paired with ML-KEM in hybrid TLS key exchange.",
    ),
    AlgorithmSpec(
        id="DH",
        name="Finite-field Diffie-Hellman",
        family=AlgorithmFamily.FINITE_FIELD_DH,
        purposes=frozenset({P.KEY_ESTABLISHMENT}),
        key_sizes=(1024, 2048, 3072, 4096),
        default_key_size=2048,
        classification={
            1024: Q.CLASSICALLY_DEPRECATED,
            2048: Q.QUANTUM_VULNERABLE,
            3072: Q.QUANTUM_VULNERABLE,
            4096: Q.QUANTUM_VULNERABLE,
        },
        standard="RFC 7919",
        notes="Finite-field discrete logarithm.",
    ),
    # --- Symmetric encryption ------------------------------------------------------
    AlgorithmSpec(
        id="AES",
        name="AES",
        family=AlgorithmFamily.BLOCK_CIPHER,
        purposes=frozenset({P.SYMMETRIC_ENCRYPTION}),
        key_sizes=(128, 192, 256),
        default_key_size=256,
        classification={
            128: Q.REDUCED_MARGIN,
            192: Q.QUANTUM_RESISTANT,
            256: Q.QUANTUM_RESISTANT,
        },
        standard="FIPS 197",
        notes="Grover-style search offers at most a quadratic speed-up; AES-256 is the "
        "usual choice for long-lived confidentiality.",
    ),
    AlgorithmSpec(
        id="ChaCha20-Poly1305",
        name="ChaCha20-Poly1305",
        family=AlgorithmFamily.STREAM_CIPHER,
        purposes=frozenset({P.SYMMETRIC_ENCRYPTION}),
        key_sizes=(256,),
        default_key_size=256,
        classification={256: Q.QUANTUM_RESISTANT},
        standard="RFC 8439",
    ),
    AlgorithmSpec(
        id="3DES",
        name="Triple DES",
        family=AlgorithmFamily.BLOCK_CIPHER,
        purposes=frozenset({P.SYMMETRIC_ENCRYPTION}),
        key_sizes=(168,),
        default_key_size=168,
        classification={168: Q.CLASSICALLY_DEPRECATED},
        standard="NIST SP 800-67 (withdrawn)",
        notes="Deprecated for classical reasons (64-bit block size).",
    ),
    # --- Hashing -------------------------------------------------------------------
    AlgorithmSpec(
        id="MD5",
        name="MD5",
        family=AlgorithmFamily.HASH_FUNCTION,
        purposes=frozenset({P.HASHING}),
        classification={None: Q.CLASSICALLY_DEPRECATED},
        standard="RFC 1321",
        notes="Practical classical collisions.",
    ),
    AlgorithmSpec(
        id="SHA-1",
        name="SHA-1",
        family=AlgorithmFamily.HASH_FUNCTION,
        purposes=frozenset({P.HASHING}),
        classification={None: Q.CLASSICALLY_DEPRECATED},
        standard="FIPS 180-4",
        notes="Practical classical collisions.",
    ),
    AlgorithmSpec(
        id="SHA-256",
        name="SHA-256",
        family=AlgorithmFamily.HASH_FUNCTION,
        purposes=frozenset({P.HASHING}),
        classification={None: Q.QUANTUM_RESISTANT},
        standard="FIPS 180-4",
    ),
    AlgorithmSpec(
        id="SHA-384",
        name="SHA-384",
        family=AlgorithmFamily.HASH_FUNCTION,
        purposes=frozenset({P.HASHING}),
        classification={None: Q.QUANTUM_RESISTANT},
        standard="FIPS 180-4",
    ),
    AlgorithmSpec(
        id="SHA3-256",
        name="SHA3-256",
        family=AlgorithmFamily.HASH_FUNCTION,
        purposes=frozenset({P.HASHING}),
        classification={None: Q.QUANTUM_RESISTANT},
        standard="FIPS 202",
    ),
    # --- Post-quantum (NIST FIPS 203/204/205) --------------------------------------
    *[
        AlgorithmSpec(
            id=f"ML-KEM-{level}",
            name=f"ML-KEM-{level}",
            family=AlgorithmFamily.LATTICE,
            # ML-KEM is a KEM. For public-key encryption use cases it is modelled as
            # the KEM component of a KEM/DEM (hybrid public-key encryption) design.
            purposes=frozenset({P.KEY_ESTABLISHMENT, P.PUBLIC_KEY_ENCRYPTION}),
            classification={None: Q.POST_QUANTUM},
            standard="FIPS 203",
            notes="Module-lattice KEM. For public-key encryption, used via a KEM/DEM construction.",
        )
        for level in (512, 768, 1024)
    ],
    *[
        AlgorithmSpec(
            id=f"ML-DSA-{level}",
            name=f"ML-DSA-{level}",
            family=AlgorithmFamily.LATTICE,
            purposes=frozenset({P.DIGITAL_SIGNATURE}),
            classification={None: Q.POST_QUANTUM},
            standard="FIPS 204",
            notes="Module-lattice digital signature.",
        )
        for level in (44, 65, 87)
    ],
    *[
        AlgorithmSpec(
            id=f"SLH-DSA-SHA2-{level}s",
            name=f"SLH-DSA-SHA2-{level}s",
            family=AlgorithmFamily.HASH_BASED_SIGNATURE,
            purposes=frozenset({P.DIGITAL_SIGNATURE}),
            classification={None: Q.POST_QUANTUM},
            standard="FIPS 205",
            notes="Stateless hash-based signature; small keys, large signatures, slower signing.",
        )
        for level in (128, 192, 256)
    ],
]

CATALOG: dict[str, AlgorithmSpec] = {a.id: a for a in _ALGORITHMS}

# Suggested default migration targets per purpose (first entry is the default).
RECOMMENDED_TARGETS: dict[CryptoPurpose, list[tuple[str, int | None]]] = {
    P.KEY_ESTABLISHMENT: [("ML-KEM-768", None), ("ML-KEM-1024", None)],
    P.PUBLIC_KEY_ENCRYPTION: [("ML-KEM-768", None), ("ML-KEM-1024", None)],
    P.DIGITAL_SIGNATURE: [
        ("ML-DSA-65", None),
        ("ML-DSA-87", None),
        ("SLH-DSA-SHA2-128s", None),
    ],
    P.SYMMETRIC_ENCRYPTION: [("AES", 256), ("ChaCha20-Poly1305", 256)],
    P.HASHING: [("SHA-384", None), ("SHA3-256", None), ("SHA-256", None)],
}


class UnknownAlgorithmError(ValueError):
    pass


def get_algorithm(algorithm_id: str) -> AlgorithmSpec:
    try:
        return CATALOG[algorithm_id]
    except KeyError:
        raise UnknownAlgorithmError(f"Unknown algorithm: {algorithm_id!r}") from None


def validate_crypto_config(
    algorithm_id: str, purpose: CryptoPurpose, key_size: int | None
) -> QuantumClassification:
    """Validate an (algorithm, purpose, key size) triple and return its classification.

    Raises ``ValueError`` (or ``UnknownAlgorithmError``) with a human-readable message.
    """
    spec = get_algorithm(algorithm_id)
    if purpose not in spec.purposes:
        allowed = ", ".join(sorted(p.value for p in spec.purposes))
        raise ValueError(
            f"{spec.id} cannot be used for {purpose.value}; supported purposes: {allowed}"
        )
    return spec.classify(key_size)
