export function formatINR(value: number | null | undefined, decimals = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
}

export function formatINRCompact(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  const abs = Math.abs(value);
  const sign = value < 0 ? '-' : '';
  if (abs >= 1e12) return `${sign}₹${(abs / 1e12).toFixed(2)} Lakh Cr`;
  if (abs >= 1e7) return `${sign}₹${(abs / 1e7).toFixed(2)} Cr`;
  if (abs >= 1e5) return `${sign}₹${(abs / 1e5).toFixed(2)} L`;
  if (abs >= 1e3) return `${sign}₹${(abs / 1e3).toFixed(1)} K`;
  return formatINR(value);
}

export function formatPct(value: number | null | undefined, showPlus = true): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  const prefix = showPlus && value > 0 ? '+' : '';
  return `${prefix}${value.toFixed(2)}%`;
}

export function formatNumber(value: number | null | undefined, decimals = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  return new Intl.NumberFormat('en-IN', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
}

export function formatTimestamp(ts: string | null | undefined): string {
  if (!ts) return 'Unavailable';
  try {
    const d = new Date(ts);
    if (Number.isNaN(d.getTime())) return ts;
    return d.toLocaleString('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
    });
  } catch {
    return ts;
  }
}

export function recBadgeClass(rec: string | null | undefined): string {
  const r = (rec || '').toUpperCase();
  if (r === 'STRONG BUY' || r === 'INVEST' || r === 'START SIP') {
    return 'bg-emerald-500/15 text-emerald-700 border-emerald-500/30 dark:text-emerald-300';
  }
  if (r === 'BUY' || r === 'CONTINUE SIP') {
    return 'bg-teal-500/15 text-teal-700 border-teal-500/30 dark:text-teal-300';
  }
  if (r === 'HOLD') {
    return 'bg-amber-500/15 text-amber-700 border-amber-500/30 dark:text-amber-300';
  }
  if (r === 'SELL' || r === 'STOP SIP') {
    return 'bg-orange-500/15 text-orange-700 border-orange-500/30 dark:text-orange-300';
  }
  if (r === 'STRONG SELL' || r === 'AVOID' || r === 'CONSIDER REDEMPTION') {
    return 'bg-rose-500/15 text-rose-700 border-rose-500/30 dark:text-rose-300';
  }
  return 'bg-slate-500/15 text-slate-700 border-slate-500/30 dark:text-slate-300';
}

export function valueColorClass(val: number | null | undefined): string {
  if (val === null || val === undefined) return 'text-slate-500';
  if (val > 0) return 'text-emerald-600 dark:text-emerald-400';
  if (val < 0) return 'text-rose-600 dark:text-rose-400';
  return 'text-slate-500';
}
