import { useMemo, useState } from "react";
import { api } from "../api/client";
import type { Assessment, Catalog, Comparison, ItemValidation, MigrationItem, MigrationPlan, Purpose } from "../api/types";
import { type Config, configKey, parseConfigKey, safeTargets } from "../lib/catalog";
import { algorithmLabel, formatDate, humanize } from "../lib/format";
import { downloadJson, slugify } from "../lib/download";
import { ComparisonPanel } from "./ComparisonPanel";
import { Card, ClassBadge, Empty } from "./common";
import type { Act } from "./Inventory";

interface Props {
  orgId: number;
  orgName: string;
  assessment: Assessment;
  catalog: Catalog;
  plans: MigrationPlan[];
  comparison: Comparison | null;
  onComparison: (c: Comparison | null) => void;
  act: Act;
  onError: (msg: string) => void;
}

interface Row {
  usageId: number;
  assetName: string;
  purpose: Purpose;
  algorithm: string;
  keySize: number | null;
  classification: Assessment["assets"][number]["usages"][number]["classification"];
  status: string;
  requires: boolean;
  priority: number;
}

function allConfigs(catalog: Catalog): Config[] {
  return catalog.algorithms.flatMap((a) => (a.key_sizes.length ? a.key_sizes : [null]).map((k) => ({ algorithm: a.id, key_size: k })));
}

export function Migration({ orgId, orgName, assessment, catalog, plans, comparison, onComparison, act, onError }: Props) {
  const [onlyRequired, setOnlyRequired] = useState(true);
  const [showAll, setShowAll] = useState(false);
  const [selected, setSelected] = useState<Record<number, string>>({});
  const [validation, setValidation] = useState<Record<number, ItemValidation>>({});
  const [planName, setPlanName] = useState("");
  const [busy, setBusy] = useState(false);

  const rows: Row[] = useMemo(
    () =>
      assessment.assets
        .flatMap((a) =>
          a.usages.map((u) => ({
            usageId: u.usage_id,
            assetName: a.asset_name,
            purpose: u.purpose,
            algorithm: u.algorithm,
            keySize: u.key_size,
            classification: u.classification,
            status: u.migration_status,
            requires: u.requires_migration,
            priority: a.migration_priority,
          })),
        )
        .sort((x, y) => y.priority - x.priority || x.usageId - y.usageId),
    [assessment],
  );
  const visible = rows.filter((r) => !onlyRequired || r.requires);
  const items: MigrationItem[] = Object.entries(selected).map(([id, key]) => {
    const c = parseConfigKey(key);
    return { usage_id: Number(id), target_algorithm: c.algorithm, target_key_size: c.key_size };
  });

  const recommended = (r: Row): string | undefined => {
    const rec = catalog.recommended_targets[r.purpose]?.find((t) => !(t.algorithm === r.algorithm && t.key_size === r.keySize));
    return rec ? configKey(rec) : undefined;
  };
  const toggle = (r: Row) =>
    setSelected((s) => {
      const next = { ...s };
      if (next[r.usageId]) delete next[r.usageId];
      else {
        const rec = recommended(r);
        if (rec) next[r.usageId] = rec;
      }
      return next;
    });
  const selectRecommended = () => {
    const next: Record<number, string> = {};
    for (const r of rows.filter((x) => x.requires)) {
      const rec = recommended(r);
      if (rec) next[r.usageId] = rec;
    }
    setSelected(next);
    setValidation({});
  };

  const run = async <T,>(fn: () => Promise<T>): Promise<T | null> => {
    setBusy(true);
    try {
      return await fn();
    } catch (e) {
      const err = e as { message: string; details?: ItemValidation[] };
      if (Array.isArray(err.details) && err.details.length && "usage_id" in (err.details[0] as object)) {
        setValidation(Object.fromEntries(err.details.map((d) => [d.usage_id, d])));
      }
      onError(err.message);
      return null;
    } finally {
      setBusy(false);
    }
  };

  const validate = async () => {
    const res = await run(() => api.validateMigration(orgId, items));
    if (res) setValidation(Object.fromEntries(res.items.map((v) => [v.usage_id, v])));
  };
  const simulate = async () => {
    const res = await run(() => api.simulateMigration(orgId, items));
    if (res) {
      onComparison(res);
      setValidation(Object.fromEntries(res.validations.map((v) => [v.usage_id, v])));
    }
  };

  return (
    <div className="migration">
      <Card
        title="1 · Select usages and migration targets"
        actions={
          <>
            <label className="check">
              <input type="checkbox" checked={onlyRequired} onChange={(e) => setOnlyRequired(e.target.checked)} /> Only usages requiring migration
            </label>
            <label className="check" title="Offer every catalogue configuration, including incompatible ones, to see server-side validation">
              <input type="checkbox" checked={showAll} onChange={(e) => setShowAll(e.target.checked)} /> Show all algorithms
            </label>
            <button className="btn small" onClick={selectRecommended}>Select all (recommended)</button>
            <button className="btn small" onClick={() => { setSelected({}); setValidation({}); }}>Clear</button>
          </>
        }
      >
        {visible.length === 0 ? (
          <Empty>No usages to show.</Empty>
        ) : (
          <table className="table compact">
            <thead>
              <tr>
                <th />
                <th>Asset</th>
                <th>Purpose</th>
                <th>Current</th>
                <th>Classification</th>
                <th>Status</th>
                <th>Target</th>
                <th>Validation</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((r) => {
                const options = showAll ? allConfigs(catalog) : safeTargets(catalog, r.purpose);
                const v = validation[r.usageId];
                return (
                  <tr key={r.usageId} className={selected[r.usageId] ? "selected" : ""}>
                    <td>
                      <input type="checkbox" checked={!!selected[r.usageId]} onChange={() => toggle(r)} aria-label="Select usage" />
                    </td>
                    <td>{r.assetName}</td>
                    <td>{humanize(r.purpose)}</td>
                    <td>{algorithmLabel(r.algorithm, r.keySize)}</td>
                    <td>
                      <ClassBadge value={r.classification} />
                    </td>
                    <td className="small">{humanize(r.status)}</td>
                    <td>
                      <select
                        value={selected[r.usageId] ?? ""}
                        onChange={(e) => {
                          const val = e.target.value;
                          setSelected((s) => {
                            const next = { ...s };
                            if (val) next[r.usageId] = val;
                            else delete next[r.usageId];
                            return next;
                          });
                        }}
                        aria-label="Target algorithm"
                      >
                        <option value="">— none —</option>
                        {options.map((c) => (
                          <option key={configKey(c)} value={configKey(c)}>
                            {algorithmLabel(c.algorithm, c.key_size)}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="small">
                      {v && !v.valid && <span className="error-text">{v.errors.join("; ")}</span>}
                      {v && v.valid && <span className="ok-text">✓ {v.warnings.join("; ")}</span>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
        <div className="form-actions">
          <span className="muted">{items.length} selected</span>
          <button className="btn" disabled={!items.length || busy} onClick={validate}>Validate</button>
          <button className="btn primary" disabled={!items.length || busy} onClick={simulate}>Simulate before / after</button>
          <input value={planName} onChange={(e) => setPlanName(e.target.value)} placeholder="Plan name" maxLength={120} />
          <button
            className="btn"
            disabled={!items.length || !planName.trim() || busy}
            onClick={async () => {
              const ok = await act(() => api.createPlan(orgId, { name: planName.trim(), items }), `Plan “${planName}” saved`);
              if (ok) setPlanName("");
            }}
          >
            Save as plan
          </button>
        </div>
      </Card>

      <Card title="2 · Hypothetical before / after comparison" actions={comparison && <button className="btn small" onClick={() => onComparison(null)}>Clear</button>}>
        {comparison ? <ComparisonPanel comparison={comparison} /> : <Empty>Select targets and click “Simulate” to compare readiness before and after a hypothetical migration. Simulation never changes your inventory.</Empty>}
      </Card>

      <Card title={`3 · Saved migration plans (${plans.length})`}>
        {plans.length === 0 ? (
          <Empty>No saved plans.</Empty>
        ) : (
          <table className="table compact">
            <thead>
              <tr>
                <th>Name</th>
                <th>Items</th>
                <th>Created</th>
                <th>Applied</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {plans.map((p) => (
                <tr key={p.id}>
                  <td>
                    <strong>{p.name}</strong>
                    {p.description && <div className="muted small">{p.description}</div>}
                    <div className="muted small">{p.items.map((i) => algorithmLabel(i.target_algorithm, i.target_key_size)).join(", ")}</div>
                  </td>
                  <td>{p.items.length}</td>
                  <td className="small">{formatDate(p.created_at)}</td>
                  <td className="small">{p.applied_at ? formatDate(p.applied_at) : "—"}</td>
                  <td className="nowrap">
                    <button className="btn small" disabled={busy || !!p.applied_at} onClick={async () => { const c = await run(() => api.simulatePlan(p.id)); if (c) onComparison(c); }}>Simulate</button>
                    <button
                      className="btn small primary"
                      disabled={busy || !!p.applied_at}
                      onClick={() =>
                        confirm(`Apply “${p.name}”? This updates the inventory: ${p.items.length} usage(s) will take their target algorithm and be marked migrated.`) &&
                        act(() => api.applyPlan(p.id), "Plan applied to inventory")
                      }
                    >
                      Apply
                    </button>
                    <button className="btn small" onClick={() => downloadJson(`${slugify(orgName)}-plan-${slugify(p.name)}.json`, p)}>JSON</button>
                    <button className="btn small danger" onClick={() => confirm(`Delete plan “${p.name}”?`) && act(() => api.deletePlan(p.id), "Plan deleted")}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}
