import React, { useState } from 'react';
import { GitCompare, Plus, X } from 'lucide-react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch } from '../lib/api';
import { formatINR, formatINRCompact, formatPct } from '../lib/format';
import { DisclaimerBanner, ErrorNotice, LoadingCard, PageHeader, RecBadge } from '../components/ui';

const COLORS = ['#10b981', '#3b82f6', '#f59e0b', '#f43f5e', '#a855f7'];

export default function StockCompare() {
  const [symbols, setSymbols] = useState<string[]>(['TCS.NS', 'INFY.NS', 'HDFCBANK.NS']);
  const [newSym, setNewSym] = useState('');
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const addSymbol = () => {
    const clean = newSym.trim().toUpperCase();
    if (clean && !symbols.includes(clean) && symbols.length < 5) {
      setSymbols([...symbols, clean]);
      setNewSym('');
    }
  };

  const runCompare = async () => {
    if (symbols.length < 2) return;
    setLoading(true);
    setError('');
    try {
      const res = await apiFetch('/api/market/stocks/compare', {
        method: 'POST',
        body: JSON.stringify({ symbols }),
      });
      setData(res.stocks || []);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  // Build normalized (base 100) performance chart across compared stocks
  const chartData: any[] = [];
  if (data.length > 0) {
    const dateMap: Record<string, any> = {};
    data.forEach((stock) => {
      const series = stock.chart_series || [];
      if (!series.length) return;
      const base = series[0].close || 1;
      series.forEach((pt: any) => {
        if (!dateMap[pt.date]) dateMap[pt.date] = { date: pt.date };
        dateMap[pt.date][stock.symbol] = Number(((pt.close / base) * 100).toFixed(2));
      });
    });
    Object.values(dateMap)
      .sort((a: any, b: any) => a.date.localeCompare(b.date))
      .forEach((row) => chartData.push(row));
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Stock Comparison"
        subtitle="Compare fundamentals, technicals, AI composite scores, and normalized 90-session price returns side-by-side."
      />
      <DisclaimerBanner />

      <div className="card p-4 space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          {symbols.map((s) => (
            <span
              key={s}
              className="inline-flex items-center gap-1.5 rounded-full border border-slate-300 bg-slate-100 px-3 py-1 font-mono text-xs font-semibold dark:border-slate-700 dark:bg-slate-800"
            >
              {s}
              <button onClick={() => setSymbols(symbols.filter((x) => x !== s))} className="text-slate-400 hover:text-rose-500">
                <X className="h-3.5 w-3.5" />
              </button>
            </span>
          ))}
          {symbols.length < 5 && (
            <div className="flex gap-2">
              <input
                value={newSym}
                onChange={(e) => setNewSym(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addSymbol())}
                placeholder="Add symbol (e.g. LT.NS)"
                className="input-field w-44 py-1.5 text-xs"
              />
              <button onClick={addSymbol} className="btn-secondary py-1.5 text-xs">
                <Plus className="h-3.5 w-3.5" /> Add
              </button>
            </div>
          )}
          <button onClick={runCompare} disabled={loading || symbols.length < 2} className="btn-primary ml-auto">
            <GitCompare className="h-4 w-4" />
            {loading ? 'Comparing...' : 'Compare Stocks'}
          </button>
        </div>
      </div>

      {error && <ErrorNotice message={error} />}
      {loading && <LoadingCard lines={8} />}

      {!loading && data.length > 0 && (
        <>
          {chartData.length > 5 && (
            <div className="card p-5">
              <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-white">
                Normalized Performance (Indexed to 100)
              </h3>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={25} />
                    <YAxis domain={['auto', 'auto']} tick={{ fontSize: 10 }} width={45} />
                    <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155', fontSize: 12 }} />
                    <Legend />
                    {data.map((s, idx) => (
                      <Line
                        key={s.symbol}
                        type="monotone"
                        dataKey={s.symbol}
                        stroke={COLORS[idx % COLORS.length]}
                        dot={false}
                        strokeWidth={2}
                      />
                    ))}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          <div className="card overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500 dark:border-slate-800 dark:bg-[#131b2c]">
                <tr>
                  <th className="px-4 py-3">Metric</th>
                  {data.map((s) => (
                    <th key={s.symbol} className="px-4 py-3 font-mono text-slate-900 dark:text-white">
                      {s.symbol}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {[
                  ['Recommendation', (s: any) => <RecBadge rec={s.analysis?.recommendation} />],
                  ['Composite Score', (s: any) => <span className="font-mono font-semibold">{s.analysis?.composite_score ?? '—'}/100</span>],
                  ['Current Price', (s: any) => <span className="font-mono">{formatINR(s.current_price)}</span>],
                  ['Market Cap', (s: any) => <span className="font-mono">{formatINRCompact(s.fundamentals?.market_cap)}</span>],
                  ['P/E Ratio', (s: any) => <span className="font-mono">{s.fundamentals?.pe_ratio ? `${s.fundamentals.pe_ratio.toFixed(1)}x` : '—'}</span>],
                  ['ROE', (s: any) => <span className="font-mono">{formatPct(s.fundamentals?.roe_pct, false)}</span>],
                  ['Debt/Equity', (s: any) => <span className="font-mono">{s.fundamentals?.debt_to_equity !== null && s.fundamentals?.debt_to_equity !== undefined ? `${s.fundamentals.debt_to_equity.toFixed(2)}x` : '—'}</span>],
                  ['Revenue Growth', (s: any) => <span className="font-mono">{formatPct(s.fundamentals?.revenue_growth_pct)}</span>],
                  ['Dividend Yield', (s: any) => <span className="font-mono">{formatPct(s.fundamentals?.dividend_yield_pct, false)}</span>],
                  ['RSI (14)', (s: any) => <span className="font-mono">{s.indicators?.rsi_14 ?? '—'}</span>],
                  ['1Y Return', (s: any) => <span className="font-mono">{formatPct(s.indicators?.return_1y_pct)}</span>],
                  ['Max Drawdown', (s: any) => <span className="font-mono">{s.indicators?.max_drawdown_pct ? `${s.indicators.max_drawdown_pct}%` : '—'}</span>],
                  ['Target Price', (s: any) => <span className="font-mono text-emerald-500">{formatINR(s.trade_plan?.target_price)}</span>],
                  ['Stop Loss', (s: any) => <span className="font-mono text-rose-500">{formatINR(s.trade_plan?.stop_loss)}</span>],
                ].map(([label, render]) => (
                  <tr key={label as string}>
                    <td className="px-4 py-2.5 text-xs font-medium text-slate-500">{label as string}</td>
                    {data.map((s) => (
                      <td key={s.symbol} className="px-4 py-2.5">
                        {(render as any)(s)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
