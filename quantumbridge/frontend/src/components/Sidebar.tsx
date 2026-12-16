import { useRef, useState } from "react";
import { api } from "../api/client";
import type { OrganizationSummary, TemplateInfo } from "../api/types";
import { humanize } from "../lib/format";
import type { Act } from "./Inventory";

interface Props {
  orgs: OrganizationSummary[];
  templates: TemplateInfo[];
  selectedId: number | null;
  onSelect: (id: number) => void;
  onCreated: (id: number) => void;
  act: Act;
  onError: (m: string) => void;
}

export function Sidebar({ orgs, templates, selectedId, onSelect, onCreated, act, onError }: Props) {
  const [name, setName] = useState("");
  const [template, setTemplate] = useState("bank");
  const [importName, setImportName] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  const tpl = templates.find((t) => t.id === template);

  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="logo">◈</span> QuantumBridge
        <div className="brand-sub">Post-quantum readiness simulator</div>
      </div>

      <nav className="org-list" aria-label="Organizations">
        <div className="side-heading">Synthetic organizations</div>
        {orgs.length === 0 && <div className="side-empty">None yet — create one below.</div>}
        {orgs.map((o) => (
          <button key={o.id} className={`org-item ${o.id === selectedId ? "active" : ""}`} onClick={() => onSelect(o.id)}>
            <span className="org-name">{o.name}</span>
            <span className="org-meta">
              {humanize(o.template)} · {o.asset_count} assets
            </span>
          </button>
        ))}
      </nav>

      <form
        className="side-form"
        onSubmit={async (e) => {
          e.preventDefault();
          let createdId: number | null = null;
          const ok = await act(async () => {
            const org = await api.createOrganization({ name: name.trim(), template });
            createdId = org.id;
          }, "Organization created");
          if (ok && createdId !== null) {
            setName("");
            onCreated(createdId);
          }
        }}
      >
        <div className="side-heading">New organization</div>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Fictional name" required maxLength={120} />
        <select value={template} onChange={(e) => setTemplate(e.target.value)} aria-label="Template">
          {templates.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
            </option>
          ))}
        </select>
        {tpl && <div className="side-hint">{tpl.description} ({tpl.asset_count} assets)</div>}
        <button className="btn primary" type="submit">Create</button>
      </form>

      <div className="side-form">
        <div className="side-heading">Import JSON</div>
        <input value={importName} onChange={(e) => setImportName(e.target.value)} placeholder="Name override (optional)" maxLength={120} />
        <input
          ref={fileRef}
          type="file"
          accept="application/json,.json"
          aria-label="Import file"
          onChange={async (e) => {
            const file = e.target.files?.[0];
            if (!file) return;
            let doc: unknown;
            try {
              doc = JSON.parse(await file.text());
            } catch {
              onError("Selected file is not valid JSON");
              return;
            }
            let createdId: number | null = null;
            const ok = await act(async () => {
              const org = await api.importOrganization(doc, importName.trim() || undefined);
              createdId = org.id;
            }, "Organization imported");
            if (fileRef.current) fileRef.current.value = "";
            if (ok && createdId !== null) {
              setImportName("");
              onCreated(createdId);
            }
          }}
        />
        <div className="side-hint">Example datasets are in the repository's examples/ folder.</div>
      </div>
    </aside>
  );
}
