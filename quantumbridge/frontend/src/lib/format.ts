import type { Classification, RiskLevel } from "../api/types";

/** "key_establishment" -> "Key establishment" */
export function humanize(value: string | null | undefined): string {
  if (!value) return "—";
  const s = value.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function algorithmLabel(algorithm: string, keySize: number | null | undefined): string {
  return keySize ? `${algorithm}-${keySize}` : algorithm;
}

export function score(value: number | null | undefined, digits = 1): string {
  return value === null || value === undefined ? "n/a" : value.toFixed(digits);
}

export const RISK_COLORS: Record<RiskLevel, string> = {
  none: "#16a34a",
  low: "#65a30d",
  medium: "#d97706",
  high: "#ea580c",
  critical: "#dc2626",
};

export const CLASSIFICATION_COLORS: Record<Classification, string> = {
  post_quantum: "#7c3aed",
  quantum_resistant: "#16a34a",
  reduced_margin: "#d97706",
  quantum_vulnerable: "#dc2626",
  classically_deprecated: "#7f1d1d",
};

export const CLASSIFICATION_ORDER: Classification[] = [
  "quantum_vulnerable",
  "classically_deprecated",
  "reduced_margin",
  "quantum_resistant",
  "post_quantum",
];

export const CLASSIFICATION_HELP: Record<Classification, string> = {
  quantum_vulnerable:
    "Relies on factoring/discrete logarithms; Shor's algorithm would break it on a large fault-tolerant quantum computer. Key size does not change this.",
  classically_deprecated: "Already considered weak or deprecated against classical attacks today.",
  reduced_margin: "Grover-style search reduces the security margin; usually addressed with larger parameters (e.g. AES-256).",
  quantum_resistant: "Classical construction generally considered to keep an adequate margin.",
  post_quantum: "Standardised post-quantum algorithm (FIPS 203/204/205).",
};

/** Colour on a red→amber→green scale for a 0..100 readiness value. */
export function readinessColor(value: number | null | undefined): string {
  if (value === null || value === undefined) return "#94a3b8";
  if (value >= 85) return "#16a34a";
  if (value >= 65) return "#65a30d";
  if (value >= 40) return "#d97706";
  return "#dc2626";
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}
