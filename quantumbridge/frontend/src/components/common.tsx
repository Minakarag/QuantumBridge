import type { ReactNode } from "react";
import type { Classification, RiskLevel } from "../api/types";
import { CLASSIFICATION_COLORS, CLASSIFICATION_HELP, RISK_COLORS, humanize, readinessColor, score } from "../lib/format";

export function RiskBadge({ level }: { level: RiskLevel }) {
  return (
    <span className="badge" style={{ background: RISK_COLORS[level] }}>
      {humanize(level)}
    </span>
  );
}

export function ClassBadge({ value }: { value: Classification }) {
  return (
    <span className="badge" title={CLASSIFICATION_HELP[value]} style={{ background: CLASSIFICATION_COLORS[value] }}>
      {humanize(value)}
    </span>
  );
}

export function Card({ title, children, actions, className }: { title?: ReactNode; children: ReactNode; actions?: ReactNode; className?: string }) {
  return (
    <section className={`card ${className ?? ""}`}>
      {(title || actions) && (
        <header className="card-header">
          <h3>{title}</h3>
          <div className="card-actions">{actions}</div>
        </header>
      )}
      {children}
    </section>
  );
}

export function Stat({ label, value, hint, color }: { label: string; value: ReactNode; hint?: string; color?: string }) {
  return (
    <div className="stat">
      <div className="stat-value" style={color ? { color } : undefined}>
        {value}
      </div>
      <div className="stat-label">{label}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  );
}

export function ReadinessGauge({ value, band, size = 170 }: { value: number | null; band: string | null; size?: number }) {
  const r = size / 2 - 14;
  const c = 2 * Math.PI * r;
  const pct = value ?? 0;
  const color = readinessColor(value);
  return (
    <div className="gauge" style={{ width: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`Illustrative readiness ${score(value)}`}>
        <circle cx={size / 2} cy={size / 2} r={r} stroke="#e2e8f0" strokeWidth={14} fill="none" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          stroke={color}
          strokeWidth={14}
          fill="none"
          strokeDasharray={`${(pct / 100) * c} ${c}`}
          strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
        <text x="50%" y="48%" textAnchor="middle" fontSize={size / 5} fontWeight={700} fill="#0f172a">
          {score(value, 0)}
        </text>
        <text x="50%" y="64%" textAnchor="middle" fontSize={12} fill="#64748b">
          {band ? humanize(band) : "no inventory"}
        </text>
      </svg>
      <div className="gauge-caption">Illustrative readiness (0–100)</div>
    </div>
  );
}

export function ProgressBar({ value, color = "#2563eb" }: { value: number | null; color?: string }) {
  return (
    <div className="progress" title={value === null ? "n/a" : `${value.toFixed(1)}%`}>
      <div className="progress-fill" style={{ width: `${Math.max(0, Math.min(100, value ?? 0))}%`, background: color }} />
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty">{children}</div>;
}

export function Disclaimer({ text }: { text: string }) {
  return (
    <div className="disclaimer" role="note">
      <strong>Simulation only.</strong> {text}
    </div>
  );
}
