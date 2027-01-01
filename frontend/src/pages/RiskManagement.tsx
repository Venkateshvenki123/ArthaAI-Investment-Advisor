import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, ShieldAlert, ShieldCheck } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { formatINR } from '../lib/format';
import { EmptyState, LoadingCard, PageHeader, StatCard } from '../components/ui';

export default function RiskManagement() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) return;
    setLoading(true);
    apiFetch('/api/risk/analysis')
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [user]);

  if (!user) {
    return (
      <div className="space-y-6">
        <PageHeader title="Risk Management" subtitle="Risk scoring, concentration warnings, sector exposure, correlation matrix, drawdown, and stop-loss monitoring." />
        <EmptyState
          icon={<ShieldAlert className="h-6 w-6" />}
          title="Sign in to Evaluate Portfolio Risk"
          description="Connect your holdings to compute HHI concentration, pairwise stock correlations, drawdown exposure, and stop-loss breaches."
          action={<button onClick={() => navigate('/auth')} className="btn-primary">Sign In</button>}
        />
      </div>
    );
  }

  if (loading) return <LoadingCard lines={8} />;

  if (!data?.has_holdings) {
    return (
      <div className="space-y-6">
        <PageHeader title="Risk Management" subtitle="Real-time portfolio concentration, sector, correlation, and stop-loss engine." />
        <EmptyState
          icon={<ShieldCheck className="h-6 w-6" />}
          title="No Holdings to Analyze Yet"
          description="Add your NSE/BSE stocks or mutual funds in Portfolio Management to activate risk diagnostics."
          action={<button onClick={() => navigate('/portfolio')} className="btn-primary">Add Holdings</button>}
        />
      </div>
    );
  }

  const m = data.metrics;
  const corrSyms: string[] = data.correlation_matrix?.symbols || [];
  const corrMat: number[][] = data.correlation_matrix?.matrix || [];

  const corrColor = (val: number) => {
    if (val >= 0.78) return 'bg-rose-500/35 text-rose-900 dark:text-rose-200';
    if (val >= 0.45) return 'bg-amber-500/25 text-amber-900 dark:text-amber-200';
    if (val <= -0.15) return 'bg-emerald-500/30 text-emerald-900 dark:text-emerald-200';
    return 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300';
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Risk Management & Diagnostics"
        subtitle="Proactive guardrails monitoring concentration, sector bets, stock correlation, drawdowns, and stop-loss triggers."
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Portfolio Risk Score"
          value={`${data.risk_score} / 100`}
          subvalue={`Risk Band: ${data.risk_band}`}
          valueClassName={data.risk_score >= 70 ? 'text-rose-500' : data.risk_score >= 50 ? 'text-amber-500' : 'text-emerald-500'}
        />
        <StatCard label="Diversification Grade (HHI)" value={m.diversification_grade?.split(' ')[0]} subvalue={`HHI: ${m.hhi_index} · <1500 is well diversified`} />
        <StatCard
          label="Weighted Volatility (Ann.)"
          value={m.weighted_annual_volatility_pct !== null ? `${m.weighted_annual_volatility_pct}%` : '—'}
          subvalue={`Equity: ${m.equity_share_pct}% · MF: ${m.mf_share_pct}%`}
        />
        <StatCard
          label="Est. 6M Max Drawdown"
          value={m.estimated_max_drawdown_pct !== null ? `${m.estimated_max_drawdown_pct}%` : '—'}
          valueClassName="text-rose-500"
          subvalue="Computed from historical stock returns"
        />
      </div>

      {/* Warnings */}
      <div className="space-y-2.5">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
          Active Risk Warnings ({data.warnings?.length || 0})
        </h2>
        {(data.warnings || []).length === 0 ? (
          <div className="card flex items-center gap-2.5 p-4 text-sm text-emerald-600 dark:text-emerald-400">
            <ShieldCheck className="h-5 w-5" />
            No concentration, sector, or stop-loss limit breaches detected right now.
          </div>
        ) : (
          data.warnings.map((w: any, i: number) => (
            <div
              key={i}
              className={`flex items-start gap-3 rounded-xl border p-3.5 text-xs ${
                w.severity === 'danger'
                  ? 'border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300'
                  : w.severity === 'warning'
                  ? 'border-amber-500/30 bg-amber-500/10 text-amber-800 dark:text-amber-300'
                  : 'border-sky-500/30 bg-sky-500/10 text-sky-800 dark:text-sky-300'
              }`}
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <div>
                <div className="font-semibold">{w.title}</div>
                <div className="mt-0.5 opacity-90">{w.detail}</div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Sector Exposure & Position Exposure */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-white">Sector Exposure (%)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.sector_exposure} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                <XAxis type="number" tick={{ fontSize: 10 }} unit="%" />
                <YAxis type="category" dataKey="sector" tick={{ fontSize: 10 }} width={125} />
                <Tooltip formatter={(v: any) => `${v}%`} />
                <Bar dataKey="weight_pct" radius={[0, 4, 4, 0]}>
                  {data.sector_exposure.map((entry: any, i: number) => (
                    <Cell key={i} fill={entry.limit_breached ? '#f43f5e' : '#10b981'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Stop-Loss & Target Monitor</h3>
          {(data.stop_loss_monitor || []).length === 0 ? (
            <p className="text-xs text-slate-400">No direct stock holdings configured.</p>
          ) : (
            data.stop_loss_monitor.map((item: any) => (
              <div key={item.symbol} className="card-muted flex items-center justify-between p-3 text-xs">
                <div>
                  <div className="font-semibold">{item.symbol}</div>
                  <div className="text-slate-500">{item.message}</div>
                </div>
                <div className="text-right font-mono">
                  <div>{formatINR(item.current_price)}</div>
                  <span
                    className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                      item.status === 'triggered'
                        ? 'bg-rose-500/20 text-rose-500'
                        : item.status === 'near'
                        ? 'bg-amber-500/20 text-amber-500'
                        : 'bg-emerald-500/20 text-emerald-500'
                    }`}
                  >
                    {item.target_hit ? 'TARGET HIT' : item.status}
                  </span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Correlation Heatmap */}
      {corrSyms.length >= 2 && (
        <div className="card overflow-x-auto p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
            Stock Return Correlation Matrix (6M Daily Returns)
          </h3>
          <p className="text-xs text-slate-500">
            Values close to +1.00 move together (less diversification). Negative or low values cushion drawdowns.
          </p>
          <table className="text-xs font-mono">
            <thead>
              <tr>
                <th className="p-2"></th>
                {corrSyms.map((s) => (
                  <th key={s} className="p-2 text-center">{s.replace('.NS', '')}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {corrSyms.map((rowSym, r) => (
                <tr key={rowSym}>
                  <td className="p-2 font-semibold">{rowSym.replace('.NS', '')}</td>
                  {corrMat[r].map((val, c) => (
                    <td key={c} className={`rounded p-2 text-center font-semibold ${corrColor(val)}`}>
                      {val.toFixed(2)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
