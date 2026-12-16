import pytest

from quantumbridge.domain.assessment import assess_organization
from quantumbridge.domain.enums import TemplateId
from quantumbridge.domain.templates import TEMPLATES, get_template, validate_template


@pytest.mark.parametrize("tid", list(TemplateId))
def test_templates_are_valid(tid):
    validate_template(get_template(tid))


def test_required_templates_exist():
    for tid in ("bank", "hospital", "technology_company", "telecommunications"):
        t = get_template(tid)
        assert len(t.assets) >= 5 and t.dependencies


def test_templates_cover_required_asset_kinds():
    kinds = {a.asset_type.value for t in TEMPLATES.values() for a in t.assets}
    assert {"database", "authentication_server", "api", "communication_service",
            "backup_system", "network_gateway"} <= kinds


def test_unknown_template():
    with pytest.raises(ValueError):
        get_template("casino")
