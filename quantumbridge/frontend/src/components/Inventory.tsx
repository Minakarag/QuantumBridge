import { useState } from "react";
import { api } from "../api/client";
import type { Asset, Catalog, MigrationStatus, OrganizationDetail, Purpose, Usage } from "../api/types";
import { algorithmsFor, classify } from "../lib/catalog";
import { humanize } from "../lib/format";
import { Card, ClassBadge, Empty } from "./common";

export type Act = (fn: () => Promise<unknown>, success?: string) => Promise<boolean>;

interface Props {
  org: OrganizationDetail;
  catalog: Catalog;
  act: Act;
  focusAssetId: number | null;
}

export function Inventory({ org, catalog, act, focusAssetId }: Props) {
  return (
    <div className="inventory">
      <NewAssetForm org={org} catalog={catalog} act={act} />
      {org.assets.length === 0 && <Empty>No assets yet. Add one above.</Empty>}
      {org.assets.map((a) => (
        <AssetCard key={a.id} asset={a} catalog={catalog} act={act} highlight={a.id === focusAssetId} />
      ))}
      <Dependencies org={org} act={act} />
    </div>
  );
}

function Select({ value, options, onChange, label }: { value: string; options: string[]; onChange: (v: string) => void; label: string }) {
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} aria-label={label}>
      {options.map((o) => (
        <option key={o} value={o}>
          {humanize(o)}
        </option>
      ))}
    </select>
  );
}

function NewAssetForm({ org, catalog, act }: { org: OrganizationDetail; catalog: Catalog; act: Act }) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [type, setType] = useState(catalog.asset_types[0]);
  const [sens, setSens] = useState("confidential");
  const [crit, setCrit] = useState("high");
  const [desc, setDesc] = useState("");
  if (!open)
    return (
      <div className="toolbar">
        <button className="btn primary" onClick={() => setOpen(true)}>+ Add asset</button>
      </div>
    );
  return (
    <Card title="New asset">
      <form
        className="form-grid"
        onSubmit={async (e) => {
          e.preventDefault();
          const ok = await act(
            () => api.createAsset(org.id, { name, asset_type: type, data_sensitivity: sens, business_criticality: crit, description: desc }),
            `Asset “${name}” created`,
          );
          if (ok) {
            setName("");
            setDesc("");
            setOpen(false);
          }
        }}
      >
        <label>
          Name
          <input value={name} onChange={(e) => setName(e.target.value)} required maxLength={120} />
        </label>
        <label>
          Type
          <Select label="Asset type" value={type} options={catalog.asset_types} onChange={setType} />
        </label>
        <label>
          Data sensitivity
          <Select label="Data sensitivity" value={sens} options={catalog.data_sensitivities} onChange={setSens} />
        </label>
        <label>
          Business criticality
          <Select label="Business criticality" value={crit} options={catalog.business_criticalities} onChange={setCrit} />
        </label>
        <label className="span-2">
          Description
          <input value={desc} onChange={(e) => setDesc(e.target.value)} maxLength={2000} />
        </label>
        <div className="form-actions span-2">
          <button className="btn primary" type="submit">Create</button>
          <button className="btn" type="button" onClick={() => setOpen(false)}>Cancel</button>
        </div>
      </form>
    </Card>
  );
}

function AssetCard({ asset, catalog, act, highlight }: { asset: Asset; catalog: Catalog; act: Act; highlight: boolean }) {
  const [adding, setAdding] = useState(false);
  const update = (field: keyof Asset, value: string) =>
    act(() => api.updateAsset(asset.id, { [field]: value }), `Updated ${asset.name}`);
  return (
    <Card
      className={highlight ? "highlight" : ""}
      title={
        <InlineName
          value={asset.name}
          onSave={(v) => update("name", v)}
        />
      }
      actions={
        <button
          className="btn small danger"
          onClick={() => confirm(`Delete asset “${asset.name}” and its dependencies?`) && act(() => api.deleteAsset(asset.id), "Asset deleted")}
        >
          Delete asset
        </button>
      }
    >
      <div className="asset-props">
        <label>
          Type <Select label="Asset type" value={asset.asset_type} options={catalog.asset_types} onChange={(v) => update("asset_type", v)} />
        </label>
        <label>
          Sensitivity <Select label="Data sensitivity" value={asset.data_sensitivity} options={catalog.data_sensitivities} onChange={(v) => update("data_sensitivity", v)} />
        </label>
        <label>
          Criticality <Select label="Business criticality" value={asset.business_criticality} options={catalog.business_criticalities} onChange={(v) => update("business_criticality", v)} />
        </label>
        {asset.description && <span className="muted small">{asset.description}</span>}
      </div>
      <table className="table compact">
        <thead>
          <tr>
            <th>Purpose</th>
            <th>Algorithm</th>
            <th>Key size</th>
            <th>Classification</th>
            <th>Migration status</th>
            <th>Description</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {asset.usages.map((u) => (
            <UsageRow key={u.id} usage={u} catalog={catalog} act={act} />
          ))}
          {adding && <NewUsageRow assetId={asset.id} catalog={catalog} act={act} onDone={() => setAdding(false)} />}
        </tbody>
      </table>
      {!adding && (
        <button className="btn small" onClick={() => setAdding(true)}>
          + Add cryptographic usage
        </button>
      )}
    </Card>
  );
}

function InlineName({ value, onSave }: { value: string; onSave: (v: string) => void }) {
  const [editing, setEditing] = useState(false);
  const [v, setV] = useState(value);
  if (!editing)
    return (
      <span className="inline-name" onClick={() => { setV(value); setEditing(true); }} title="Click to rename">
        {value} <span className="muted small">✎</span>
      </span>
    );
  return (
    <form
      className="inline-form"
      onSubmit={(e) => {
        e.preventDefault();
        setEditing(false);
        if (v.trim() && v !== value) onSave(v.trim());
      }}
    >
      <input autoFocus value={v} onChange={(e) => setV(e.target.value)} onBlur={() => setEditing(false)} maxLength={120} />
    </form>
  );
}

function KeySizeSelect({ catalog, algorithm, value, onChange }: { catalog: Catalog; algorithm: string; value: number | null; onChange: (v: number | null) => void }) {
  const alg = catalog.algorithms.find((a) => a.id === algorithm);
  if (!alg || alg.key_sizes.length === 0) return <span className="muted">n/a</span>;
  return (
    <select value={value ?? ""} onChange={(e) => onChange(Number(e.target.value))} aria-label="Key size">
      {alg.key_sizes.map((k) => (
        <option key={k} value={k}>
          {k}
        </option>
      ))}
    </select>
  );
}

function AlgorithmSelect({ catalog, purpose, value, onChange }: { catalog: Catalog; purpose: Purpose; value: string; onChange: (v: string) => void }) {
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} aria-label="Algorithm">
      {algorithmsFor(catalog, purpose).map((a) => (
        <option key={a.id} value={a.id}>
          {a.name}
        </option>
      ))}
    </select>
  );
}

function UsageRow({ usage, catalog, act }: { usage: Usage; catalog: Catalog; act: Act }) {
  const patch = (body: Partial<Usage>) => act(() => api.updateUsage(usage.id, body));
  return (
    <tr>
      <td>{humanize(usage.purpose)}</td>
      <td>
        <AlgorithmSelect catalog={catalog} purpose={usage.purpose} value={usage.algorithm} onChange={(algorithm) => patch({ algorithm })} />
      </td>
      <td>
        <KeySizeSelect catalog={catalog} algorithm={usage.algorithm} value={usage.key_size} onChange={(key_size) => patch({ key_size })} />
      </td>
      <td>
        <ClassBadge value={usage.classification} />
      </td>
      <td>
        <Select label="Migration status" value={usage.migration_status} options={catalog.migration_statuses} onChange={(v) => patch({ migration_status: v as MigrationStatus })} />
      </td>
      <td className="muted small">{usage.description}</td>
      <td>
        <button className="btn small danger" onClick={() => act(() => api.deleteUsage(usage.id), "Usage removed")} aria-label="Delete usage">
          ✕
        </button>
      </td>
    </tr>
  );
}

function NewUsageRow({ assetId, catalog, act, onDone }: { assetId: number; catalog: Catalog; act: Act; onDone: () => void }) {
  const [purpose, setPurpose] = useState<Purpose>("key_establishment");
  const first = (p: Purpose) => algorithmsFor(catalog, p)[0];
  const [algorithm, setAlgorithm] = useState(first("key_establishment").id);
  const [keySize, setKeySize] = useState<number | null>(first("key_establishment").default_key_size);
  const [status, setStatus] = useState<MigrationStatus>("not_started");
  const [desc, setDesc] = useState("");
  const alg = catalog.algorithms.find((a) => a.id === algorithm);
  const cls = alg ? classify(alg, keySize) : undefined;

  const pickAlgorithm = (id: string) => {
    setAlgorithm(id);
    setKeySize(catalog.algorithms.find((a) => a.id === id)?.default_key_size ?? null);
  };
  return (
    <tr className="new-row">
      <td>
        <Select
          label="Purpose"
          value={purpose}
          options={catalog.purposes}
          onChange={(v) => {
            setPurpose(v as Purpose);
            pickAlgorithm(first(v as Purpose).id);
          }}
        />
      </td>
      <td>
        <AlgorithmSelect catalog={catalog} purpose={purpose} value={algorithm} onChange={pickAlgorithm} />
      </td>
      <td>
        <KeySizeSelect catalog={catalog} algorithm={algorithm} value={keySize} onChange={setKeySize} />
      </td>
      <td>{cls && <ClassBadge value={cls} />}</td>
      <td>
        <Select label="Migration status" value={status} options={catalog.migration_statuses} onChange={(v) => setStatus(v as MigrationStatus)} />
      </td>
      <td>
        <input value={desc} onChange={(e) => setDesc(e.target.value)} placeholder="e.g. TLS key exchange" maxLength={2000} />
      </td>
      <td className="nowrap">
        <button
          className="btn small primary"
          onClick={async () => {
            const ok = await act(
              () => api.createUsage(assetId, { purpose, algorithm, key_size: keySize, migration_status: status, description: desc }),
              "Usage added",
            );
            if (ok) onDone();
          }}
        >
          Add
        </button>
        <button className="btn small" onClick={onDone}>Cancel</button>
      </td>
    </tr>
  );
}

function Dependencies({ org, act }: { org: OrganizationDetail; act: Act }) {
  const nameOf = (id: number) => org.assets.find((a) => a.id === id)?.name ?? `#${id}`;
  const [source, setSource] = useState<number | "">("");
  const [target, setTarget] = useState<number | "">("");
  const [desc, setDesc] = useState("");
  return (
    <Card title={`Dependencies (${org.dependencies.length})`}>
      <form
        className="inline-form dep-form"
        onSubmit={async (e) => {
          e.preventDefault();
          if (source === "" || target === "") return;
          const ok = await act(
            () => api.createDependency(org.id, { source_asset_id: source, target_asset_id: target, description: desc }),
            "Dependency added",
          );
          if (ok) setDesc("");
        }}
      >
        <select value={source} onChange={(e) => setSource(e.target.value ? Number(e.target.value) : "")} aria-label="Dependent asset" required>
          <option value="">Asset…</option>
          {org.assets.map((a) => (
            <option key={a.id} value={a.id}>{a.name}</option>
          ))}
        </select>
        <span>depends on</span>
        <select value={target} onChange={(e) => setTarget(e.target.value ? Number(e.target.value) : "")} aria-label="Dependency asset" required>
          <option value="">Asset…</option>
          {org.assets.map((a) => (
            <option key={a.id} value={a.id}>{a.name}</option>
          ))}
        </select>
        <input value={desc} onChange={(e) => setDesc(e.target.value)} placeholder="Description (optional)" maxLength={2000} />
        <button className="btn primary small" type="submit">Add dependency</button>
      </form>
      {org.dependencies.length === 0 ? (
        <Empty>No dependencies.</Empty>
      ) : (
        <table className="table compact">
          <thead>
            <tr>
              <th>Asset</th>
              <th />
              <th>Depends on</th>
              <th>Description</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {org.dependencies.map((d) => (
              <tr key={d.id}>
                <td>{nameOf(d.source_asset_id)}</td>
                <td className="muted">→</td>
                <td>{nameOf(d.target_asset_id)}</td>
                <td className="muted small">{d.description}</td>
                <td>
                  <button className="btn small danger" onClick={() => act(() => api.deleteDependency(d.id), "Dependency removed")} aria-label="Delete dependency">
                    ✕
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </Card>
  );
}
