import type {
  Asset,
  Assessment,
  Catalog,
  Comparison,
  DependencyEdge,
  GraphView,
  ItemValidation,
  MigrationItem,
  MigrationPlan,
  OrganizationDetail,
  OrganizationSummary,
  SavedAssessment,
  TemplateInfo,
  Usage,
} from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public details: unknown[] = [],
  ) {
    super(message);
  }
}

const BASE = "/api";

function describeValidation(detail: unknown): string {
  if (Array.isArray(detail)) {
    return detail
      .map((d: { loc?: unknown[]; msg?: string }) =>
        `${(d.loc ?? []).filter((x) => x !== "body").join(".")}: ${d.msg ?? ""}`.trim(),
      )
      .join("; ");
  }
  return String(detail);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      headers: { "Content-Type": "application/json" },
      ...init,
    });
  } catch {
    throw new ApiError(0, "Cannot reach the QuantumBridge API. Is the backend running on port 8000?");
  }
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    if (body?.error) throw new ApiError(res.status, body.error.message, body.error.details);
    if (body?.detail) throw new ApiError(res.status, describeValidation(body.detail));
    throw new ApiError(res.status, `Request failed (${res.status})`);
  }
  return body as T;
}

const json = (method: string, body?: unknown): RequestInit => ({
  method,
  body: body === undefined ? undefined : JSON.stringify(body),
});

export const api = {
  catalog: () => request<Catalog>("/catalog"),
  templates: () => request<TemplateInfo[]>("/templates"),

  listOrganizations: () => request<OrganizationSummary[]>("/organizations"),
  getOrganization: (id: number) => request<OrganizationDetail>(`/organizations/${id}`),
  createOrganization: (body: { name: string; template: string; description?: string }) =>
    request<OrganizationDetail>("/organizations", json("POST", body)),
  updateOrganization: (id: number, body: { name?: string; description?: string }) =>
    request<OrganizationDetail>(`/organizations/${id}`, json("PATCH", body)),
  deleteOrganization: (id: number) => request<void>(`/organizations/${id}`, json("DELETE")),
  exportOrganization: (id: number) => request<unknown>(`/organizations/${id}/export`),
  importOrganization: (doc: unknown, name?: string) =>
    request<OrganizationDetail>(
      `/organizations/import${name ? `?name=${encodeURIComponent(name)}` : ""}`,
      json("POST", doc),
    ),

  createAsset: (orgId: number, body: Partial<Asset> & { usages?: unknown[] }) =>
    request<Asset>(`/organizations/${orgId}/assets`, json("POST", body)),
  updateAsset: (id: number, body: Partial<Asset>) => request<Asset>(`/assets/${id}`, json("PATCH", body)),
  deleteAsset: (id: number) => request<void>(`/assets/${id}`, json("DELETE")),

  createUsage: (assetId: number, body: Partial<Usage>) =>
    request<Usage>(`/assets/${assetId}/usages`, json("POST", body)),
  updateUsage: (id: number, body: Partial<Usage>) => request<Usage>(`/usages/${id}`, json("PATCH", body)),
  deleteUsage: (id: number) => request<void>(`/usages/${id}`, json("DELETE")),
  usageTargets: (id: number) =>
    request<{
      usage_id: number;
      purpose: string;
      recommended: { algorithm: string; key_size: number | null }[];
      compatible: { algorithm: string; key_size: number | null }[];
    }>(`/usages/${id}/targets`),

  createDependency: (orgId: number, body: { source_asset_id: number; target_asset_id: number; description?: string }) =>
    request<DependencyEdge>(`/organizations/${orgId}/dependencies`, json("POST", body)),
  deleteDependency: (id: number) => request<void>(`/dependencies/${id}`, json("DELETE")),

  assessment: (orgId: number) => request<Assessment>(`/organizations/${orgId}/assessment`),
  graph: (orgId: number) => request<GraphView>(`/organizations/${orgId}/graph`),
  saveAssessment: (orgId: number, label: string) =>
    request<SavedAssessment>(`/organizations/${orgId}/assessments`, json("POST", { label })),
  listAssessments: (orgId: number) => request<SavedAssessment[]>(`/organizations/${orgId}/assessments`),
  getAssessment: (id: number) => request<SavedAssessment>(`/assessments/${id}`),
  deleteAssessment: (id: number) => request<void>(`/assessments/${id}`, json("DELETE")),

  validateMigration: (orgId: number, items: MigrationItem[]) =>
    request<{ valid: boolean; items: ItemValidation[] }>(
      `/organizations/${orgId}/migration/validate`,
      json("POST", { items }),
    ),
  simulateMigration: (orgId: number, items: MigrationItem[]) =>
    request<Comparison>(`/organizations/${orgId}/migration/simulate`, json("POST", { items })),
  listPlans: (orgId: number) => request<MigrationPlan[]>(`/organizations/${orgId}/migration-plans`),
  createPlan: (orgId: number, body: { name: string; description?: string; items: MigrationItem[] }) =>
    request<MigrationPlan>(`/organizations/${orgId}/migration-plans`, json("POST", body)),
  deletePlan: (id: number) => request<void>(`/migration-plans/${id}`, json("DELETE")),
  simulatePlan: (id: number) => request<Comparison>(`/migration-plans/${id}/simulate`, json("POST")),
  applyPlan: (id: number) => request<MigrationPlan>(`/migration-plans/${id}/apply`, json("POST")),
};
