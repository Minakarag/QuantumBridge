import pytest

from quantumbridge.domain.catalog import (
    CATALOG,
    RECOMMENDED_TARGETS,
    UnknownAlgorithmError,
    get_algorithm,
    validate_crypto_config,
)
from quantumbridge.domain.enums import CryptoPurpose as P, QuantumClassification as Q


@pytest.mark.parametrize("ks", [2048, 3072, 4096])
def test_rsa_is_quantum_vulnerable_regardless_of_key_size(ks):
    assert get_algorithm("RSA").classify(ks) == Q.QUANTUM_VULNERABLE


def test_rsa_1024_is_classically_deprecated():
    assert get_algorithm("RSA").classify(1024) == Q.CLASSICALLY_DEPRECATED


def test_symmetric_and_hashing_are_not_treated_like_public_key():
    assert get_algorithm("AES").classify(128) == Q.REDUCED_MARGIN
    assert get_algorithm("AES").classify(256) == Q.QUANTUM_RESISTANT
    assert get_algorithm("SHA-256").classify(None) == Q.QUANTUM_RESISTANT
    assert get_algorithm("SHA-1").classify(None) == Q.CLASSICALLY_DEPRECATED
    assert get_algorithm("ECDH").classify(256) == Q.QUANTUM_VULNERABLE


@pytest.mark.parametrize("alg", ["ML-KEM-768", "ML-DSA-65", "SLH-DSA-SHA2-128s"])
def test_pqc_algorithms_are_post_quantum(alg):
    assert get_algorithm(alg).classify(None) == Q.POST_QUANTUM


def test_representative_algorithms_present():
    for alg in ["RSA", "ECDSA", "ECDH", "AES", "ML-KEM-512", "ML-DSA-87", "SLH-DSA-SHA2-256s"]:
        assert alg in CATALOG


def test_purpose_validation():
    assert validate_crypto_config("ML-KEM-768", P.KEY_ESTABLISHMENT, None) == Q.POST_QUANTUM
    with pytest.raises(ValueError, match="cannot be used for digital_signature"):
        validate_crypto_config("ML-KEM-768", P.DIGITAL_SIGNATURE, None)
    with pytest.raises(ValueError, match="cannot be used"):
        validate_crypto_config("AES", P.DIGITAL_SIGNATURE, 256)
    with pytest.raises(ValueError, match="cannot be used"):
        validate_crypto_config("ML-DSA-65", P.KEY_ESTABLISHMENT, None)


def test_key_size_validation():
    with pytest.raises(ValueError, match="not valid"):
        validate_crypto_config("RSA", P.DIGITAL_SIGNATURE, 1234)
    with pytest.raises(ValueError, match="not valid"):
        validate_crypto_config("RSA", P.DIGITAL_SIGNATURE, None)
    with pytest.raises(ValueError, match="not applicable"):
        validate_crypto_config("ML-KEM-768", P.KEY_ESTABLISHMENT, 768)


def test_unknown_algorithm():
    with pytest.raises(UnknownAlgorithmError):
        get_algorithm("ROT13")


def test_recommended_targets_are_valid_and_safe():
    for purpose, targets in RECOMMENDED_TARGETS.items():
        for alg, ks in targets:
            cls = validate_crypto_config(alg, purpose, ks)
            assert cls in (Q.POST_QUANTUM, Q.QUANTUM_RESISTANT)
