// Types mirroring the QuantumBridge API responses.

export type Purpose =
  | "public_key_encryption"
  | "digital_signature"
  | "key_establishment"
  | "symmetric_encryption"
  | "hashing";

export type Classification =
  | "quantum_vulnerable"
  | "classically_deprecated"
  | "reduced_margin"
  | "quantum_resistant"
  | "post_quantum";

export type MigrationStatus = "not_started" | "planned" | "in_progress" | "migrated" | "not_required";
export type RiskLevel = "none" | "low" | "medium" | "high" | "critical";

export interface AlgorithmInfo {
  id: string;
  name: string;
  family: string;
  purposes: Purpose[];
  key_sizes: number[];
  default_key_size: number | null;
  classification: Record<string, Classification>;
  standard: string;
  notes: string;
}

export interface Catalog {
  algorithms: AlgorithmInfo[];
  purposes: Purpose[];
  asset_types: string[];
  data_sensitivities: string[];
  business_criticalities: string[];
  migration_statuses: MigrationStatus[];
  classifications: Classification[];
  recommended_targets: Record<Purpose, { algorithm: string; key_size: number | null }[]>;
  methodology: Methodology;
}

export interface Methodology {
  engine_version: string;
  classification_exposure: Record<string, number>;
  status_factor: Record<string, number>;
  sensitivity_weight: Record<string, number>;
  criticality_weight: Record<string, number>;
  risk_thresholds: [number, string][];
  readiness_bands: [number, string][];
  formulas: Record<string, string>;
  disclaimer: string;
}

export interface TemplateInfo {
  id: string;
  name: string;
  description: string;
  asset_count: number;
  dependency_count: number;
}

export interface Usage {
  id: number;
  asset_id: number;
  purpose: Purpose;
  algorithm: string;
  algorithm_name: string;
  key_size: number | null;
  migration_status: MigrationStatus;
  classification: Classification;
  description: string;
}

export interface Asset {
  id: number;
  organization_id: number;
  name: string;
  asset_type: string;
  data_sensitivity: string;
  business_criticality: string;
  description: string;
  usages: Usage[];
}

export interface DependencyEdge {
  id: number;
  organization_id: number;
  source_asset_id: number;
  target_asset_id: number;
  description: string;
}

export interface OrganizationSummary {
  id: number;
  name: string;
  description: string;
  template: string;
  created_at: string;
  updated_at: string;
  asset_count: number;
  usage_count: number;
  dependency_count: number;
}

export interface OrganizationDetail extends OrganizationSummary {
  assets: Asset[];
  dependencies: DependencyEdge[];
}

export interface UsageAssessment {
  usage_id: number;
  purpose: Purpose;
  algorithm: string;
  key_size: number | null;
  migration_status: MigrationStatus;
  classification: Classification;
  base_exposure: number;
  status_factor: number;
  exposure: number;
  requires_migration: boolean;
  rationale: string;
}

export interface AssetAssessment {
  asset_id: number;
  asset_name: string;
  asset_type: string;
  data_sensitivity: string;
  business_criticality: string;
  impact: number;
  exposure: number;
  readiness: number | null;
  risk_score: number;
  risk_level: RiskLevel;
  requires_migration: boolean;
  transitive_dependents: number;
  migration_priority: number;
  usages: UsageAssessment[];
  findings: string[];
}

export interface Assessment {
  engine_version: string;
  disclaimer: string;
  organization_id: number;
  organization_name: string;
  overall_readiness: number | null;
  readiness_band: string | null;
  asset_count: number;
  usage_count: number;
  assets_requiring_migration: number;
  usages_requiring_migration: number;
  risk_level_counts: Record<RiskLevel, number>;
  classification_counts: Record<Classification, number>;
  inventory_matrix: Partial<Record<Purpose, Record<Classification, number>>>;
  migration_progress: {
    tracked_usages: number;
    migrated: number;
    in_progress: number;
    planned: number;
    not_started: number;
    percent_complete: number | null;
  };
  assets: AssetAssessment[];
  findings: string[];
  methodology: Methodology;
}

export interface GraphNode {
  id: number;
  name: string;
  asset_type: string;
  data_sensitivity: string;
  business_criticality: string;
  column: number;
  layer: number;
  risk_level: RiskLevel;
  risk_score: number;
  readiness: number | null;
  requires_migration: boolean;
  transitive_dependents: number;
  direct_dependencies: number[];
  direct_dependents: number[];
  usages: (UsageAssessment & { algorithm_name: string })[];
}

export interface GraphView {
  organization_id: number;
  nodes: GraphNode[];
  edges: { id: number; source: number; target: number; description: string }[];
  summary: {
    node_count: number;
    edge_count: number;
    is_acyclic: boolean;
    cycles: number[][];
    entry_points: number[];
    foundations: number[];
    isolated: number[];
    most_depended_on: { asset_id: number; dependents: number }[];
  };
}

export interface MigrationItem {
  usage_id: number;
  target_algorithm: string;
  target_key_size: number | null;
}

export interface ItemValidation {
  usage_id: number;
  valid: boolean;
  errors: string[];
  warnings: string[];
}

export interface Comparison {
  before: Assessment;
  after: Assessment;
  readiness_delta: number | null;
  assets_requiring_migration_delta: number;
  asset_deltas: {
    asset_id: number;
    asset_name: string;
    readiness_before: number | null;
    readiness_after: number | null;
    risk_before: number;
    risk_after: number;
    risk_level_before: RiskLevel;
    risk_level_after: RiskLevel;
  }[];
  validations: ItemValidation[];
}

export interface MigrationPlan {
  id: number;
  organization_id: number;
  name: string;
  description: string;
  created_at: string;
  applied_at: string | null;
  items: (MigrationItem & { id: number })[];
}

export interface SavedAssessment {
  id: number;
  organization_id: number;
  label: string;
  created_at: string;
  engine_version: string;
  overall_readiness: number | null;
  result?: Assessment;
}
