import { useCallback, useEffect, useState } from "react";
import { ApiError, api } from "./api/client";
import type {
  Assessment,
  Catalog,
  Comparison,
  GraphView,
  MigrationPlan,
  OrganizationDetail,
  OrganizationSummary,
  SavedAssessment,
  TemplateInfo,
} from "./api/types";
import { Dashboard } from "./components/Dashboard";
import { GraphPage } from "./components/GraphPage";
import { History } from "./components/History";
import { Inventory } from "./components/Inventory";
import { Migration } from "./components/Migration";
import { Sidebar } from "./components/Sidebar";
import { Disclaimer, Empty } from "./components/common";
import { humanize } from "./lib/format";

type Tab = "dashboard" | "inventory" | "graph" | "migration" | "history";
const TABS: [Tab, string][] = [
  ["dashboard", "Dashboard"],
  ["inventory", "Inventory"],
  ["graph", "Dependency graph"],
  ["migration", "Migration planning"],
  ["history", "Assessments & export"],
];

interface OrgState {
  detail: OrganizationDetail;
  assessment: Assessment;
  graph: GraphView;
  plans: MigrationPlan[];
  saved: SavedAssessment[];
}

export default function App() {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [templates, setTemplates] = useState<TemplateInfo[]>([]);
  const [orgs, setOrgs] = useState<OrganizationSummary[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [state, setState] = useState<OrgState | null>(null);
  const [tab, setTab] = useState<Tab>("dashboard");
  const [focusAsset, setFocusAsset] = useState<number | null>(null);
  const [comparison, setComparison] = useState<Comparison | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [bootError, setBootError] = useState<string | null>(null);

  const loadOrgs = useCallback(async () => {
    const list = await api.listOrganizations();
    setOrgs(list);
    return list;
  }, []);

  const loadOrg = useCallback(async (id: number) => {
    const [detail, assessment, graph, plans, saved] = await Promise.all([
      api.getOrganization(id),
      api.assessment(id),
      api.graph(id),
      api.listPlans(id),
      api.listAssessments(id),
    ]);
    setState({ detail, assessment, graph, plans, saved });
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const [c, t, list] = await Promise.all([api.catalog(), api.templates(), api.listOrganizations()]);
        setCatalog(c);
        setTemplates(t);
        setOrgs(list);
        if (list.length) setSelectedId(list[0].id);
      } catch (e) {
        setBootError((e as Error).message);
      }
    })();
  }, []);

  useEffect(() => {
    if (selectedId === null) {
      setState(null);
      return;
    }
    setComparison(null);
    setFocusAsset(null);
    loadOrg(selectedId).catch((e) => setError((e as Error).message));
  }, [selectedId, loadOrg]);

  useEffect(() => {
    if (!notice) return;
    const t = setTimeout(() => setNotice(null), 2500);
    return () => clearTimeout(t);
  }, [notice]);

  /** Run a mutating API call, surface errors, then refresh. Returns success. */
  const act = useCallback(
    async (fn: () => Promise<unknown>, success?: string) => {
      setError(null);
      try {
        await fn();
        if (success) setNotice(success);
        return true;
      } catch (e) {
        setError(e instanceof ApiError ? e.message : String(e));
        return false;
      } finally {
        try {
          const list = await loadOrgs();
          if (selectedId !== null && list.some((o) => o.id === selectedId)) await loadOrg(selectedId);
          else if (selectedId !== null) setSelectedId(list[0]?.id ?? null);
        } catch (e) {
          setError((e as Error).message);
        }
      }
    },
    [loadOrgs, loadOrg, selectedId],
  );

  if (bootError)
    return (
      <div className="boot-error">
        <h2>QuantumBridge could not start</h2>
        <p>{bootError}</p>
        <p className="muted">Start the backend with <code>make backend</code> (or <code>cd backend && uv run uvicorn quantumbridge.main:app</code>) and reload.</p>
      </div>
    );
  if (!catalog) return <div className="loading">Loading…</div>;

  const detail = state?.detail;

  return (
    <div className="layout">
      <Sidebar
        orgs={orgs}
        templates={templates}
        selectedId={selectedId}
        onSelect={setSelectedId}
        onCreated={(id) => {
          setSelectedId(id);
          setTab("dashboard");
        }}
        act={act}
        onError={setError}
      />
      <main className="main">
        {error && (
          <div className="alert error" role="alert">
            {error}
            <button className="btn small" onClick={() => setError(null)}>Dismiss</button>
          </div>
        )}
        {notice && <div className="alert ok">{notice}</div>}

        {!state || !detail ? (
          <Empty>Create a synthetic organization from a template, or import an example dataset, to begin.</Empty>
        ) : (
          <>
            <header className="page-header">
              <div>
                <h1>{detail.name}</h1>
                <div className="muted">
                  {humanize(detail.template)} template · {detail.asset_count} assets · {detail.usage_count} cryptographic usages · {detail.dependency_count} dependencies
                </div>
              </div>
              <div className="header-actions">
                <button
                  className="btn"
                  onClick={() => {
                    const name = prompt("Rename organization", detail.name);
                    if (name && name.trim() && name !== detail.name) act(() => api.updateOrganization(detail.id, { name: name.trim() }), "Renamed");
                  }}
                >
                  Rename
                </button>
                <button
                  className="btn danger"
                  onClick={() => confirm(`Delete “${detail.name}” and all of its data?`) && act(() => api.deleteOrganization(detail.id), "Organization deleted")}
                >
                  Delete
                </button>
              </div>
            </header>
            <Disclaimer text={state.assessment.disclaimer} />
            <nav className="tabs" role="tablist">
              {TABS.map(([id, label]) => (
                <button key={id} role="tab" aria-selected={tab === id} className={`tab ${tab === id ? "active" : ""}`} onClick={() => setTab(id)}>
                  {label}
                </button>
              ))}
            </nav>

            {tab === "dashboard" && (
              <Dashboard
                assessment={state.assessment}
                graph={state.graph}
                comparison={comparison}
                saved={state.saved}
                onOpenAsset={(id) => {
                  setFocusAsset(id);
                  setTab("graph");
                }}
                onGoto={setTab}
              />
            )}
            {tab === "inventory" && <Inventory org={detail} catalog={catalog} act={act} focusAssetId={focusAsset} />}
            {tab === "graph" && <GraphPage graph={state.graph} assessment={state.assessment} selectedId={focusAsset} onSelect={setFocusAsset} />}
            {tab === "migration" && (
              <Migration
                orgId={detail.id}
                orgName={detail.name}
                assessment={state.assessment}
                catalog={catalog}
                plans={state.plans}
                comparison={comparison}
                onComparison={setComparison}
                act={act}
                onError={setError}
              />
            )}
            {tab === "history" && (
              <History orgId={detail.id} orgName={detail.name} assessment={state.assessment} saved={state.saved} catalog={catalog} act={act} onError={setError} />
            )}
          </>
        )}
      </main>
    </div>
  );
}
