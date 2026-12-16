import { useState } from "react";
import { api } from "../api/client";
import type { Assessment, Catalog, SavedAssessment } from "../api/types";
import { formatDate, humanize, readinessColor, score } from "../lib/format";
import { downloadJson, slugify } from "../lib/download";
import { Card, Empty } from "./common";
import type { Act } from "./Inventory";

interface Props {
  orgId: number;
  orgName: string;
  assessment: Assessment;
  saved: SavedAssessment[];
  catalog: Catalog;
  act: Act;
  onError: (m: string) => void;
}

export function History({ orgId, orgName, assessment, saved, catalog, act, onError }: Props) {
  const [label, setLabel] = useState("");
  const slug = slugify(orgName);
  const m = catalog.methodology;

  const download = async (fn: () => Promise<unknown>, filename: string) => {
    try {
      downloadJson(filename, await fn());
    } catch (e) {
      onError((e as Error).message);
    }
  };

  return (
    <div className="history">
      <Card title="Export">
        <div className="form-actions">
          <button className="btn primary" onClick={() => download(() => api.exportOrganization(orgId), `${slug}-configuration.json`)}>
            Export infrastructure configuration (JSON)
          </button>
          <button className="btn" onClick={() => downloadJson(`${slug}-assessment-current.json`, assessment)}>
            Export current assessment (JSON)
          </button>
        </div>
        <p className="muted small">
          The configuration export includes assets, cryptographic usages, dependencies, migration plans and saved assessments. It can be re-imported from the sidebar.
        </p>
      </Card>

      <Card title="Saved assessments">
        <form
          className="inline-form"
          onSubmit={async (e) => {
            e.preventDefault();
            if (await act(() => api.saveAssessment(orgId, label), "Assessment saved")) setLabel("");
          }}
        >
          <input value={label} onChange={(e) => setLabel(e.target.value)} placeholder="Label, e.g. Q1 baseline" maxLength={120} />
          <button className="btn primary small" type="submit">Save current assessment</button>
        </form>
        {saved.length === 0 ? (
          <Empty>No saved assessments yet.</Empty>
        ) : (
          <table className="table compact">
            <thead>
              <tr>
                <th>Label</th>
                <th>Created</th>
                <th>Engine</th>
                <th>Readiness</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {saved.map((s) => (
                <tr key={s.id}>
                  <td>{s.label || <span className="muted">(unlabelled)</span>}</td>
                  <td className="small">{formatDate(s.created_at)}</td>
                  <td className="small">{s.engine_version}</td>
                  <td style={{ color: readinessColor(s.overall_readiness), fontWeight: 600 }}>{score(s.overall_readiness)}</td>
                  <td className="nowrap">
                    <button className="btn small" onClick={() => download(async () => (await api.getAssessment(s.id)).result, `${slug}-assessment-${s.id}.json`)}>JSON</button>
                    <button className="btn small danger" onClick={() => confirm("Delete this saved assessment?") && act(() => api.deleteAssessment(s.id), "Assessment deleted")}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      <Card title={`Scoring methodology (${m.engine_version})`}>
        <p className="muted">{m.disclaimer}</p>
        <div className="grid-2">
          <div>
            <h4>Formulas</h4>
            <table className="table compact">
              <tbody>
                {Object.entries(m.formulas).map(([k, v]) => (
                  <tr key={k}>
                    <td>{humanize(k)}</td>
                    <td><code>{v}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div>
            <h4>Rule tables</h4>
            <WeightTable title="Classification exposure" data={m.classification_exposure} />
            <WeightTable title="Migration status factor" data={m.status_factor} />
            <WeightTable title="Sensitivity weight" data={m.sensitivity_weight} />
            <WeightTable title="Criticality weight" data={m.criticality_weight} />
            <p className="small muted">
              Risk levels: {m.risk_thresholds.map(([t, l]) => `${humanize(l)} ≥ ${t < 1 ? ">0" : t}`).join(", ")}
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
}

function WeightTable({ title, data }: { title: string; data: Record<string, number> }) {
  return (
    <div className="weights">
      <strong className="small">{title}</strong>
      <div className="chips">
        {Object.entries(data).map(([k, v]) => (
          <span key={k} className="chip static">
            {humanize(k)}: {v}
          </span>
        ))}
      </div>
    </div>
  );
}
