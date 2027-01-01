import React from 'react';
import { AlertTriangle, Clock, ShieldCheck, Info } from 'lucide-react';
import { formatTimestamp, recBadgeClass } from '../../lib/format';

export function RecBadge({ rec, size = 'sm' }: { rec: string | null | undefined; size?: 'sm' | 'lg' }) {
  if (!rec) return null;
  return (
    <span
      className={`inline-flex items-center rounded-full border font-semibold tracking-wide whitespace-nowrap ${recBadgeClass(rec)} ${
        size === 'lg' ? 'px-4 py-1.5 text-sm' : 'px-2.5 py-0.5 text-[11px]'
      }`}
    >
      {rec}
    </span>
  );
}

export function DataFreshnessBadge({
  status,
  timestamp,
  source,
}: {
  status?: string | null;
  timestamp?: string | null;
  source?: string | null;
}) {
  const isUnavail = status === 'unavailable';
  const isStale = status === 'stale_cache';
  const label = isUnavail
    ? 'Live Data Unavailable'
    : isStale
    ? 'Stale Cached Data'
    : status === 'daily_eod'
    ? 'AMFI Daily NAV'
    : status === 'live'
    ? 'Live Feed'
    : 'Delayed / EOD';

  const color = isUnavail
    ? 'bg-rose-500/10 text-rose-600 border-rose-500/25 dark:text-rose-400'
    : isStale
    ? 'bg-amber-500/10 text-amber-600 border-amber-500/25 dark:text-amber-400'
    : 'bg-sky-500/10 text-sky-700 border-sky-500/25 dark:text-sky-300';

  return (
    <div className="inline-flex flex-wrap items-center gap-2">
      <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${color}`}>
        <Clock className="h-3 w-3" />
        {label}
      </span>
      {timestamp && (
        <span className="text-[11px] text-slate-500 dark:text-slate-400">
          Updated: {formatTimestamp(timestamp)}
          {source ? ` · ${source}` : ''}
        </span>
      )}
    </div>
  );
}

export function StatCard({
  label,
  value,
  subvalue,
  valueClassName = '',
  icon,
}: {
  label: string;
  value: string;
  subvalue?: React.ReactNode;
  valueClassName?: string;
  icon?: React.ReactNode;
}) {
  return (
    <div className="card p-4 transition hover:border-slate-300 dark:hover:border-slate-700">
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {label}
        </span>
        {icon && <div className="text-slate-400">{icon}</div>}
      </div>
      <div className={`mt-2 font-mono text-2xl font-semibold tabular-nums tracking-tight ${valueClassName}`}>
        {value}
      </div>
      {subvalue && <div className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">{subvalue}</div>}
    </div>
  );
}

export function DisclaimerBanner({ text }: { text?: string }) {
  return (
    <div className="flex items-start gap-2.5 rounded-xl border border-amber-500/25 bg-amber-500/5 px-3.5 py-2.5 text-xs text-amber-800 dark:text-amber-300/90">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <p className="leading-relaxed">
        {text ||
          'Decision-support research platform only — NOT SEBI-registered personalized investment advice. No returns are guaranteed. Stock prices and mutual fund NAVs are sourced live from external APIs (never fabricated) and may be delayed/EOD.'}
      </p>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="card flex flex-col items-center justify-center p-10 text-center">
      {icon && <div className="mb-3 rounded-2xl bg-slate-100 p-3 text-slate-500 dark:bg-slate-800 dark:text-slate-400">{icon}</div>}
      <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-slate-500 dark:text-slate-400">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function LoadingCard({ lines = 4 }: { lines?: number }) {
  return (
    <div className="card animate-pulse space-y-3 p-5">
      <div className="h-4 w-1/3 rounded bg-slate-200 dark:bg-slate-800" />
      {Array.from({ length: lines }).map((_, idx) => (
        <div key={idx} className="h-3.5 w-full rounded bg-slate-200/80 dark:bg-slate-800/70" />
      ))}
    </div>
  );
}

export function EvidenceRow({ factor, value, impact, note }: { factor: string; value: string; impact: string; note: string }) {
  const dot =
    impact === 'positive'
      ? 'bg-emerald-500'
      : impact === 'negative'
      ? 'bg-rose-500'
      : 'bg-amber-400';
  return (
    <div className="flex items-start justify-between gap-3 rounded-lg border border-slate-200/70 p-2.5 dark:border-slate-800/70">
      <div className="flex items-start gap-2.5">
        <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${dot}`} />
        <div>
          <div className="text-xs font-semibold text-slate-800 dark:text-slate-100">{factor}</div>
          <div className="text-[11px] text-slate-500 dark:text-slate-400">{note}</div>
        </div>
      </div>
      <span className="font-mono text-xs font-semibold tabular-nums text-slate-800 dark:text-slate-100 shrink-0">
        {value}
      </span>
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  right,
}: {
  title: string;
  subtitle: string;
  right?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">{title}</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{subtitle}</p>
      </div>
      {right && <div className="flex flex-wrap items-center gap-2">{right}</div>}
    </div>
  );
}

export function SectionTitle({ children, icon }: { children: React.ReactNode; icon?: React.ReactNode }) {
  return (
    <h2 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300">
      {icon}
      {children}
    </h2>
  );
}

export function ErrorNotice({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-2.5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-700 dark:text-rose-300">
      <Info className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{message}</span>
    </div>
  );
}

export function GuardrailPill({ label }: { label: string }) {
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/25 bg-emerald-500/10 px-2.5 py-0.5 text-[11px] font-medium text-emerald-700 dark:text-emerald-300">
      <ShieldCheck className="h-3 w-3" />
      {label}
    </span>
  );
}
