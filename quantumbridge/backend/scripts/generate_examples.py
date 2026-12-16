"""Regenerate the synthetic example datasets in ``../examples``.

The output is deterministic: running this script twice yields byte-identical files.
Usage (from ``backend/``):  uv run python scripts/generate_examples.py
"""

from __future__ import annotations

import json
from pathlib import Path

from quantumbridge.domain.catalog import get_algorithm
from quantumbridge.domain.enums import TemplateId
from quantumbridge.persistence.database import Database
from quantumbridge.services import exchange, inventory, migrations

OUT = Path(__file__).resolve().parents[2] / "examples"

EXAMPLES = [
    ("example-bank.json", "Example Retail Bank (synthetic)", TemplateId.BANK),
    ("example-hospital.json", "Example Regional Hospital (synthetic)", TemplateId.HOSPITAL),
    ("example-tech-company.json", "Example SaaS Company (synthetic)", TemplateId.TECHNOLOGY_COMPANY),
    ("example-telecom.json", "Example Telecom Operator (synthetic)", TemplateId.TELECOMMUNICATIONS),
]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    db = Database("sqlite://")
    with db.session_factory() as session:
        for filename, name, template in EXAMPLES:
            org = inventory.create_organization(session, name, template)
            # Attach one unapplied example plan: recommended targets for the first three
            # vulnerable usages, to demonstrate the plan format.
            items = []
            for a in org.assets:
                for u in a.usages:
                    targets = migrations.targets_for_usage(session, u.id)["recommended"]
                    cls = get_algorithm(u.algorithm).classify(u.key_size)
                    if cls.value in ("quantum_vulnerable", "classically_deprecated") and targets:
                        items.append({"usage_id": u.id, "target_algorithm": targets[0]["algorithm"],
                                      "target_key_size": targets[0]["key_size"]})
            if items:
                migrations.create_plan(session, org.id, "Example phase 1", items[:3],
                                       "Illustrative first migration wave")
            doc = exchange.export_organization(
                session, org.id, include_assessments=False, include_timestamp=False
            )
            (OUT / filename).write_text(json.dumps(doc, indent=2, sort_keys=False) + "\n")
            print(f"wrote {OUT / filename}")


if __name__ == "__main__":
    main()
