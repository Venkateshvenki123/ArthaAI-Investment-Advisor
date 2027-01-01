import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowUpRight,
  Briefcase,
  IndianRupee,
  RefreshCw,
  TrendingDown,
  TrendingUp,
  Wallet,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import { apiFetch } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import {
  formatINR,
  formatNumber,
  formatPct,
  valueColorClass,
} from '../lib/format';
import {
  DataFreshnessBadge,
  DisclaimerBanner,
  EmptyState,
  LoadingCard,
  PageHeader,
  RecBadge,
  SectionTitle,
  StatCard,
} from '../components/ui';

const PIE_COLORS = ['#10b981', '#3b82f6', '#64748b'];

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [indices, setIndices] = useState<any[]>([]);
  const [opps, setOpps] = useState<any[]>([]);
  const [portfolio, setPortfolio] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [oppsLoading, setOppsLoading] = useState(true);

  const loadAll = async () => {
    setLoading(true);
    setOppsLoading(true);
    try {
      const idxRes = await apiFetch('/api/market/indices');
      setIndices(idxRes.indices || []);
    } catch {
      setIndices([]);
    }
    if (user) {
      try {
        const pRes = await apiFetch('/api/portfolio/summary');
        setPortfolio(pRes);
      } catch {
        setPortfolio(null);
      }
    } else {
      setPortfolio(null);
    }
    setLoading(false);

    try {
      const oRes = await apiFetch('/api/market/opportunities?limit=6');
      setOpps(oRes.opportunities || []);
    } catch {
      setOpps([]);
    } finally {
      setOppsLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [user]);

  const summary = portfolio?.summary;
  const allocData = summary
    ? [
        { name: 'Stocks', value: summary.stock_value || 0 },
        { name: 'Mutual Funds', value: summary.mf_value || 0 },
        { name: 'Available Cash', value: summary.available_balance || 0 },
      ].filter((d) => d.value > 0)
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title={user ? `Welcome back, ${user.full_name.split(' ')[0]}` : 'Market & Portfolio Dashboard'}
        subtitle="Real-time/delayed NSE, BSE & AMFI data paired with explainable AI buy, hold, and sell intelligence."
        right={
          <button onClick={loadAll} className="btn-secondary">
            <RefreshCw className="h-4 w-4" />
            Refresh Data
          </button>
        }
      />

      <DisclaimerBanner />

      {/* Market Overview */}
      <section className="space-y-3">
        <SectionTitle icon={<TrendingUp className="h-4 w-4 text-emerald-500" />}>
          Indian Market Overview
        </SectionTitle>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {loading && indices.length === 0
            ? Array.from({ length: 4 }).map((_, i) => <LoadingCard key={i} lines={2} />)
            : indices.map((idx) => {
                const up = (idx.change_pct ?? 0) >= 0;
                return (
                  <div key={idx.symbol} className="card p-4">
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                          {idx.display_symbol}
                        </div>
                        <div className="text-[11px] text-slate-400">{idx.exchange}</div>
                      </div>
                      <span className={`font-mono text-xs font-semibold tabular-nums ${valueColorClass(idx.change_pct)}`}>
                        {idx.change_pct !== null && idx.change_pct !== undefined ? formatPct(idx.change_pct) : '—'}
                      </span>
                    </div>
                    <div className="mt-2 flex items-end justify-between gap-2">
                      <div>
                        <div className="font-mono text-xl font-bold tabular-nums text-slate-900 dark:text-white">
                          {idx.price !== null && idx.price !== undefined ? formatNumber(idx.price, 2) : 'Unavailable'}
                        </div>
                        <div className={`text-[11px] font-mono tabular-nums ${valueColorClass(idx.change)}`}>
                          {idx.change !== null && idx.change !== undefined
                            ? `${idx.change >= 0 ? '+' : ''}${formatNumber(idx.change, 2)} pts`
                            : idx.error
                            ? 'Feed offline'
                            : '—'}
                        </div>
                      </div>
                      {idx.sparkline?.length > 2 && (
                        <div className="h-12 w-24">
                          <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={idx.sparkline}>
                              <Area
                                type="monotone"
                                dataKey="close"
                                stroke={up ? '#10b981' : '#f43f5e'}
                                strokeWidth={2}
                                fill={up ? '#10b981' : '#f43f5e'}
                                fillOpacity={0.12}
                                dot={false}
                              />
                            </AreaChart>
                          </ResponsiveContainer>
                        </div>
                      )}
                    </div>
                    <div className="mt-2 border-t border-slate-100 pt-2 dark:border-slate-800/80">
                      <DataFreshnessBadge status={idx.data_status} timestamp={idx.last_updated} />
                    </div>
                  </div>
                );
              })}
        </div>
      </section>

      {/* Portfolio KPIs */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <SectionTitle icon={<Briefcase className="h-4 w-4 text-sky-500" />}>
            Portfolio Summary
          </SectionTitle>
          {user && (
            <Link to="/portfolio" className="text-xs font-medium text-emerald-600 hover:underline dark:text-emerald-400">
              Manage Holdings →
            </Link>
          )}
        </div>

        {!user ? (
          <EmptyState
            icon={<Briefcase className="h-6 w-6" />}
            title="Track Your Real Portfolio"
            description="Sign in to add your NSE/BSE stocks, mutual funds, dividends, and SIPs. ArthaAI tracks live P&L, allocation, drawdown, and risk limits without fabricating holdings."
            action={
              <button onClick={() => navigate('/auth')} className="btn-primary">
                Sign In / Create Account
              </button>
            }
          />
        ) : loading ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => <LoadingCard key={i} lines={1} />)}
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
              <StatCard
                label="Total Invested"
                value={formatINR(summary?.total_invested || 0, 0)}
                subvalue={`Stocks: ${formatINR(summary?.stock_invested || 0, 0)} · MFs: ${formatINR(summary?.mf_invested || 0, 0)}`}
                icon={<IndianRupee className="h-4 w-4" />}
              />
              <StatCard
                label="Current Portfolio Value"
                value={formatINR(summary?.current_value || 0, 0)}
                subvalue={summary?.any_price_unavailable ? 'Some live quotes unavailable' : 'Valued using latest verified quotes/NAVs'}
                icon={<Briefcase className="h-4 w-4" />}
              />
              <StatCard
                label="Total Profit / Loss"
                value={`${(summary?.total_profit_loss || 0) >= 0 ? '+' : ''}${formatINR(summary?.total_profit_loss || 0, 0)}`}
                valueClassName={valueColorClass(summary?.total_profit_loss)}
                subvalue={`Overall Return: ${formatPct(summary?.total_return_pct || 0)} · Dividends: ${formatINR(summary?.total_dividends || 0, 0)}`}
                icon={(summary?.total_profit_loss || 0) >= 0 ? <TrendingUp className="h-4 w-4 text-emerald-500" /> : <TrendingDown className="h-4 w-4 text-rose-500" />}
              />
              <StatCard
                label="Daily Profit / Loss"
                value={`${(summary?.daily_profit_loss || 0) >= 0 ? '+' : ''}${formatINR(summary?.daily_profit_loss || 0, 0)}`}
                valueClassName={valueColorClass(summary?.daily_profit_loss)}
                subvalue="Based on latest session stock change"
              />
              <StatCard
                label="Available Investment Balance"
                value={formatINR(summary?.available_balance || 0, 0)}
                subvalue={`Monthly Active SIPs: ${formatINR(summary?.active_sip_monthly_total || 0, 0)}`}
                icon={<Wallet className="h-4 w-4" />}
              />
              <StatCard
                label="Portfolio Risk Score"
                value={`${portfolio?.risk_score || 0} / 100`}
                subvalue={`Band: ${portfolio?.risk_band || 'None'} · Click Risk Management for breakdown`}
              />
            </div>

            {portfolio?.has_holdings && (
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
                {/* Allocation Donut */}
                <div className="card p-5">
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Portfolio Allocation</h3>
                  <div className="mt-2 h-52">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={allocData}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={52}
                          outerRadius={80}
                          paddingAngle={3}
                        >
                          {allocData.map((_, idx) => (
                            <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip formatter={(v: any) => formatINR(Number(v), 0)} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="mt-2 grid grid-cols-3 gap-2 text-center text-xs">
                    <div>
                      <div className="text-slate-400">Stocks</div>
                      <div className="font-mono font-semibold text-emerald-500">{summary?.stock_allocation_pct}%</div>
                    </div>
                    <div>
                      <div className="text-slate-400">Mutual Funds</div>
                      <div className="font-mono font-semibold text-blue-500">{summary?.mf_allocation_pct}%</div>
                    </div>
                    <div>
                      <div className="text-slate-400">Cash</div>
                      <div className="font-mono font-semibold text-slate-400">{summary?.cash_allocation_pct}%</div>
                    </div>
                  </div>
                </div>

                {/* Best Performers */}
                <div className="card p-5">
                  <h3 className="text-sm font-semibold text-emerald-600 dark:text-emerald-400">Best Performers</h3>
                  <div className="mt-3 space-y-2.5">
                    {(portfolio.best_performers || []).length === 0 ? (
                      <p className="text-xs text-slate-400">No priced holdings yet.</p>
                    ) : (
                      portfolio.best_performers.map((p: any) => (
                        <div key={`${p.asset_type}-${p.symbol}`} className="card-muted flex items-center justify-between p-3">
                          <div className="min-w-0 pr-2">
                            <div className="truncate text-sm font-semibold">{p.symbol}</div>
                            <div className="truncate text-[11px] text-slate-400">{p.name}</div>
                          </div>
                          <div className="text-right font-mono tabular-nums">
                            <div className={`text-sm font-semibold ${valueColorClass(p.profit_loss_pct)}`}>
                              {formatPct(p.profit_loss_pct)}
                            </div>
                            <div className="text-[11px] text-slate-400">{formatINR(p.profit_loss, 0)}</div>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                {/* Worst Performers */}
                <div className="card p-5">
                  <h3 className="text-sm font-semibold text-rose-600 dark:text-rose-400">Worst Performers</h3>
                  <div className="mt-3 space-y-2.5">
                    {(portfolio.worst_performers || []).length === 0 ? (
                      <p className="text-xs text-slate-400">No priced holdings yet.</p>
                    ) : (
                      portfolio.worst_performers.map((p: any) => (
                        <div key={`${p.asset_type}-${p.symbol}`} className="card-muted flex items-center justify-between p-3">
                          <div className="min-w-0 pr-2">
                            <div className="truncate text-sm font-semibold">{p.symbol}</div>
                            <div className="truncate text-[11px] text-slate-400">{p.name}</div>
                          </div>
                          <div className="text-right font-mono tabular-nums">
                            <div className={`text-sm font-semibold ${valueColorClass(p.profit_loss_pct)}`}>
                              {formatPct(p.profit_loss_pct)}
                            </div>
                            <div className="text-[11px] text-slate-400">{formatINR(p.profit_loss, 0)}</div>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </section>

      {/* Upcoming Investment Opportunities */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <SectionTitle icon={<ArrowUpRight className="h-4 w-4 text-emerald-500" />}>
            Live Research Scan — Opportunities to Research
          </SectionTitle>
          <Link to="/advisor" className="text-xs font-medium text-emerald-600 hover:underline dark:text-emerald-400">
            Open Buy & Sell Advisor →
          </Link>
        </div>

        {oppsLoading ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
            {Array.from({ length: 3 }).map((_, i) => <LoadingCard key={i} lines={4} />)}
          </div>
        ) : opps.length === 0 ? (
          <EmptyState
            title="Live Market Scan Currently Unavailable"
            description="We never display fabricated prices or mock trade signals. Ensure internet connectivity or configure an Indian broker API key (Upstox / Zerodha / Angel One) in backend .env."
          />
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
            {opps.map((o) => (
              <div key={o.symbol} className="card flex flex-col justify-between p-4 transition hover:border-emerald-500/40">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="text-base font-bold text-slate-900 dark:text-white">{o.ticker}</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">{o.company_name} · {o.sector}</div>
                    </div>
                    <RecBadge rec={o.recommendation} />
                  </div>
                  <div className="mt-3 flex items-baseline justify-between">
                    <span className="font-mono text-xl font-bold tabular-nums">{formatINR(o.current_price)}</span>
                    <span className={`font-mono text-xs font-semibold tabular-nums ${valueColorClass(o.day_change_pct)}`}>
                      {formatPct(o.day_change_pct)}
                    </span>
                  </div>
                  <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-2.5 text-xs dark:bg-[#131b2c]">
                    <div>
                      <div className="text-[10px] uppercase text-slate-400">Entry</div>
                      <div className="font-mono font-medium tabular-nums">₹{formatNumber(o.entry_range_low, 0)}–{formatNumber(o.entry_range_high, 0)}</div>
                    </div>
                    <div>
                      <div className="text-[10px] uppercase text-slate-400">Target</div>
                      <div className="font-mono font-medium text-emerald-500 tabular-nums">{formatINR(o.target_price, 0)}</div>
                    </div>
                    <div>
                      <div className="text-[10px] uppercase text-slate-400">Stop Loss</div>
                      <div className="font-mono font-medium text-rose-500 tabular-nums">{formatINR(o.stop_loss, 0)}</div>
                    </div>
                  </div>
                </div>
                <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-3 dark:border-slate-800/80">
                  <span className="text-[11px] text-slate-500">
                    Score <strong className="font-mono text-slate-800 dark:text-slate-100">{o.composite_score}</strong> · R:R {o.risk_to_reward_ratio}
                  </span>
                  <button
                    onClick={() => navigate(`/advisor?symbol=${encodeURIComponent(o.symbol)}`)}
                    className="text-xs font-semibold text-emerald-600 hover:underline dark:text-emerald-400"
                  >
                    Full Plan →
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
