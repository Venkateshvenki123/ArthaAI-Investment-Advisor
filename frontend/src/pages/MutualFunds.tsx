import React, { useEffect, useState } from 'react';
import { GitCompare, Info, PieChart, Search } from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch } from '../lib/api';
import { formatINR, formatPct } from '../lib/format';
import {
  DataFreshnessBadge,
  DisclaimerBanner,
  ErrorNotice,
  EvidenceRow,
  LoadingCard,
  PageHeader,
  RecBadge,
} from '../components/ui';

export default function MutualFunds() {
  const [categories, setCategories] = useState<string[]>(['All']);
  const [activeCat, setActiveCat] = useState('All');
  const [curated, setCurated] = useState<any[]>([]);
  const [searchQ, setSearchQ] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [selectedCode, setSelectedCode] = useState('120716');
  const [horizon, setHorizon] = useState(5);
  const [isExisting, setIsExisting] = useState(false);
  const [detail, setDetail] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Comparison
  const [compareList, setCompareList] = useState<string[]>([]);
  const [compareResults, setCompareResults] = useState<any[]>([]);
  const [compareLoading, setCompareLoading] = useState(false);

  useEffect(() => {
    apiFetch(`/api/mutual-funds/curated?category=${encodeURIComponent(activeCat)}`)
      .then((res) => {
        setCurated(res.funds || []);
        setCategories(res.categories || ['All']);
      })
      .catch(() => {});
  }, [activeCat]);

  const loadFund = async (code: string, h = horizon, ex = isExisting) => {
    setLoading(true);
    setError('');
    try {
      const res = await apiFetch(
        `/api/mutual-funds/${encodeURIComponent(code)}/analyze?horizon_years=${h}&existing=${ex}`
      );
      setDetail(res);
    } catch (e: any) {
      setError(e.message);
      setDetail(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFund(selectedCode, horizon, isExisting);
  }, [selectedCode, horizon, isExisting]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQ.trim().length < 2) return;
    try {
      const res = await apiFetch(`/api/mutual-funds/search?q=${encodeURIComponent(searchQ)}`);
      setSearchResults(res.results || []);
    } catch {
      setSearchResults([]);
    }
  };

  const toggleCompare = (code: string) => {
    setCompareList((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : prev.length < 4 ? [...prev, code] : prev
    );
  };

  const runCompare = async () => {
    if (compareList.length < 2) return;
    setCompareLoading(true);
    try {
      const res = await apiFetch('/api/mutual-funds/compare', {
        method: 'POST',
        body: JSON.stringify({ scheme_codes: compareList }),
      });
      setCompareResults(res.funds || []);
    } finally {
      setCompareLoading(false);
    }
  };

  const m = detail?.metrics || {};
  const an = detail?.analysis;
  const tax = detail?.tax_and_exit;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Mutual Fund Analysis (AMFI / MFAPI.in)"
        subtitle="Evaluate Index, Large/Mid/Small/Flexi-Cap, Hybrid, Debt & ELSS funds with Sharpe, Beta, consistency, exit load, and tax rules."
        right={
          compareList.length >= 2 ? (
            <button onClick={runCompare} disabled={compareLoading} className="btn-primary text-xs">
              <GitCompare className="h-4 w-4" />
              {compareLoading ? 'Comparing...' : `Compare (${compareList.length})`}
            </button>
          ) : null
        }
      />

      {/* Category Pills */}
      <div className="flex flex-wrap gap-2">
        {categories.map((cat) => (
          <button
            key={cat}
            onClick={() => setActiveCat(cat)}
            className={`rounded-full border px-3.5 py-1.5 text-xs font-medium transition ${
              activeCat === cat
                ? 'border-emerald-500 bg-emerald-600 text-white'
                : 'border-slate-200 bg-white text-slate-600 hover:border-slate-400 dark:border-slate-800 dark:bg-[#0f1624] dark:text-slate-300'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left Directory */}
        <aside className="card lg:col-span-4 flex flex-col p-4 space-y-3 lg:max-h-[82vh]">
          <form onSubmit={handleSearch} className="flex gap-2">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder="Search any AMFI scheme..."
                className="input-field pl-9 py-2 text-xs"
              />
            </div>
            <button type="submit" className="btn-secondary py-2 text-xs">Search</button>
          </form>

          <div className="flex-1 overflow-y-auto space-y-1.5 pr-1">
            {searchResults.length > 0 && (
              <div className="mb-2 border-b border-slate-200 pb-2 dark:border-slate-800">
                <div className="mb-1 text-[10px] font-semibold uppercase text-emerald-500">Live AMFI Search Results</div>
                {searchResults.map((f) => (
                  <button
                    key={f.scheme_code}
                    onClick={() => setSelectedCode(f.scheme_code)}
                    className={`w-full rounded-xl p-2 text-left text-xs transition ${
                      selectedCode === f.scheme_code
                        ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                        : 'hover:bg-slate-100 dark:hover:bg-slate-800'
                    }`}
                  >
                    <div className="font-medium leading-snug">{f.scheme_name}</div>
                    <div className="text-[10px] text-slate-400 font-mono">AMFI #{f.scheme_code}</div>
                  </button>
                ))}
              </div>
            )}

            <div className="text-[10px] font-semibold uppercase text-slate-400">Curated Indian Schemes</div>
            {curated.map((f) => (
              <div
                key={f.scheme_code}
                className={`flex items-start justify-between gap-2 rounded-xl p-2.5 transition ${
                  selectedCode === f.scheme_code
                    ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                    : 'hover:bg-slate-100 dark:hover:bg-slate-800/70'
                }`}
              >
                <button onClick={() => setSelectedCode(f.scheme_code)} className="flex-1 text-left">
                  <div className="text-xs font-semibold leading-snug">{f.short_name}</div>
                  <div className="mt-0.5 text-[10px] text-slate-500">
                    {f.category} · #{f.scheme_code}
                  </div>
                </button>
                <input
                  type="checkbox"
                  checked={compareList.includes(f.scheme_code)}
                  onChange={() => toggleCompare(f.scheme_code)}
                  title="Select for comparison"
                  className="mt-1 h-4 w-4 rounded accent-emerald-600"
                />
              </div>
            ))}
          </div>
        </aside>

        {/* Right Detail Panel */}
        <div className="space-y-5 lg:col-span-8">
          {/* Evaluation Context Controls */}
          <div className="card flex flex-wrap items-center gap-4 p-4 text-xs">
            <label className="flex items-center gap-2">
              <span className="text-slate-500">Your Horizon:</span>
              <select
                value={horizon}
                onChange={(e) => setHorizon(Number(e.target.value))}
                className="input-field w-28 py-1.5 text-xs"
              >
                {[1, 2, 3, 5, 7, 10, 15].map((y) => (
                  <option key={y} value={y}>{y} {y === 1 ? 'Year' : 'Years'}</option>
                ))}
              </select>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={isExisting}
                onChange={(e) => setIsExisting(e.target.checked)}
                className="h-4 w-4 accent-emerald-600"
              />
              <span>Evaluate as an existing holding (CONTINUE / STOP SIP / REDEEM)</span>
            </label>
          </div>

          {error && <ErrorNotice message={error} />}
          {loading ? (
            <LoadingCard lines={8} />
          ) : detail ? (
            <>
              <div className="card p-5">
                <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-lg bg-blue-500/10 px-2 py-0.5 text-[11px] font-semibold text-blue-600 dark:text-blue-300">
                        {detail.category}
                      </span>
                      <span className="font-mono text-[11px] text-slate-400">AMFI #{detail.scheme_code}</span>
                    </div>
                    <h2 className="mt-1 text-xl font-bold text-slate-900 dark:text-white">{detail.scheme_name}</h2>
                    {detail.fund_house && <div className="text-xs text-slate-500">{detail.fund_house} · {detail.scheme_category}</div>}
                    <div className="mt-3 flex flex-wrap items-baseline gap-3">
                      <span className="font-mono text-3xl font-bold tabular-nums">
                        {detail.current_nav ? `₹${detail.current_nav.toFixed(4)}` : 'Unavailable'}
                      </span>
                      {detail.nav_change_pct !== null && detail.nav_change_pct !== undefined && (
                        <span className={`font-mono text-sm font-semibold ${detail.nav_change_pct >= 0 ? 'text-emerald-500' : 'text-rose-500'}`}>
                          {formatPct(detail.nav_change_pct)} (1D NAV)
                        </span>
                      )}
                    </div>
                    <div className="mt-2">
                      <DataFreshnessBadge status={detail.data_status} timestamp={detail.last_updated} source={detail.data_source} />
                    </div>
                  </div>
                  {an && (
                    <div className="flex flex-col items-start gap-1.5 md:items-end">
                      <RecBadge rec={an.recommendation} size="lg" />
                      <span className="text-xs text-slate-500">
                        Score: <strong className="font-mono">{an.score}/100</strong> · {an.confidence_level} confidence
                      </span>
                    </div>
                  )}
                </div>
                {detail.error && <div className="mt-3"><ErrorNotice message={detail.error} /></div>}
              </div>

              {an && (
                <>
                  {/* Returns & Risk Ratios */}
                  <div className="card p-5">
                    <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500">
                      Historical Returns & Risk Metrics
                    </h3>
                    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                      {[
                        ['1-Year Return', formatPct(m.return_1y_pct)],
                        ['3-Year CAGR', formatPct(m.return_3y_cagr_pct)],
                        ['5-Year CAGR', formatPct(m.return_5y_cagr_pct)],
                        ['Benchmark (1Y Proxy)', formatPct(m.benchmark_1y_pct)],
                        ['Std Deviation (Vol.)', m.std_dev_pct !== null && m.std_dev_pct !== undefined ? `${m.std_dev_pct}%` : '—'],
                        ['Sharpe Ratio', m.sharpe_ratio ?? '—'],
                        ['Beta vs Benchmark', m.beta ?? '—'],
                        ['1Y Rolling Consistency', m.consistency_positive_1y_pct !== null && m.consistency_positive_1y_pct !== undefined ? `${m.consistency_positive_1y_pct}%` : '—'],
                        ['Max Drawdown (3Y)', m.max_drawdown_pct !== null && m.max_drawdown_pct !== undefined ? `${m.max_drawdown_pct}%` : '—'],
                        ['Inception (NAV Feed)', m.inception_date || '—'],
                        ['Expense Ratio', detail.expense_ratio_pct ?? 'Licensed feed req.'],
                        ['AUM / Fund Manager', detail.aum_crore ?? 'Licensed feed req.'],
                      ].map(([k, v]) => (
                        <div key={k as string} className="card-muted p-3">
                          <div className="text-[11px] text-slate-500">{k}</div>
                          <div className="mt-0.5 font-mono text-sm font-semibold tabular-nums">{v}</div>
                        </div>
                      ))}
                    </div>
                    {detail.metadata_disclosure && (
                      <div className="mt-3 flex items-start gap-2 rounded-lg bg-sky-500/5 p-2.5 text-[11px] text-sky-700 dark:text-sky-300">
                        <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                        <span>{detail.metadata_disclosure}</span>
                      </div>
                    )}
                  </div>

                  {/* NAV History Chart */}
                  {detail.nav_history_chart?.length > 5 && (
                    <div className="card p-5">
                      <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                        <PieChart className="h-4 w-4 text-emerald-500" />
                        Historical NAV Curve (AMFI Official Daily Data)
                      </h3>
                      <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                          <AreaChart data={detail.nav_history_chart}>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                            <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={35} />
                            <YAxis domain={['auto', 'auto']} tick={{ fontSize: 10 }} width={52} />
                            <Tooltip
                              contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155', fontSize: 12 }}
                              formatter={(v: any) => formatINR(Number(v), 4)}
                            />
                            <Area type="monotone" dataKey="nav" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.12} strokeWidth={2} name="NAV" />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}

                  {/* Recommendation Reasoning, Exit Load & Tax */}
                  <div className="card p-5 space-y-3">
                    <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                      Why {an.recommendation}?
                    </h3>
                    <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-300">{an.reasoning}</p>
                    <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
                      {(an.evidence || []).map((e: any, i: number) => <EvidenceRow key={i} {...e} />)}
                    </div>
                    {tax && (
                      <div className="card-muted space-y-1.5 p-3.5 text-xs">
                        <div className="font-semibold text-slate-800 dark:text-slate-100">
                          Exit Load, Lock-in & Indian Taxation Check
                        </div>
                        <p className="text-slate-600 dark:text-slate-300">{tax.tax_summary}</p>
                        <p className="text-slate-500">{tax.redemption_caution}</p>
                      </div>
                    )}
                    <DisclaimerBanner text={an.risk_explanation} />
                  </div>
                </>
              )}
            </>
          ) : null}

          {/* Comparison Table */}
          {compareResults.length > 0 && (
            <div className="card overflow-x-auto p-5 space-y-3">
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Mutual Fund Comparison</h3>
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <tr>
                    <th className="py-2 pr-3">Fund</th>
                    <th className="py-2 px-2">Rec</th>
                    <th className="py-2 px-2">NAV</th>
                    <th className="py-2 px-2">1Y</th>
                    <th className="py-2 px-2">3Y CAGR</th>
                    <th className="py-2 px-2">5Y CAGR</th>
                    <th className="py-2 px-2">Sharpe</th>
                    <th className="py-2 px-2">Std Dev</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {compareResults.map((f) => (
                    <tr key={f.scheme_code}>
                      <td className="py-2.5 pr-3 font-medium max-w-[220px] truncate">{f.scheme_name}</td>
                      <td className="py-2.5 px-2"><RecBadge rec={f.analysis?.recommendation} /></td>
                      <td className="py-2.5 px-2 font-mono">{f.current_nav ? `₹${f.current_nav.toFixed(2)}` : '—'}</td>
                      <td className="py-2.5 px-2 font-mono">{formatPct(f.metrics?.return_1y_pct)}</td>
                      <td className="py-2.5 px-2 font-mono">{formatPct(f.metrics?.return_3y_cagr_pct)}</td>
                      <td className="py-2.5 px-2 font-mono">{formatPct(f.metrics?.return_5y_cagr_pct)}</td>
                      <td className="py-2.5 px-2 font-mono">{f.metrics?.sharpe_ratio ?? '—'}</td>
                      <td className="py-2.5 px-2 font-mono">{f.metrics?.std_dev_pct ? `${f.metrics.std_dev_pct}%` : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
