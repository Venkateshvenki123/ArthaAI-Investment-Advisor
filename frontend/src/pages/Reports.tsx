import React, { useEffect, useState } from 'react';
import { FileText, History, RefreshCw } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { formatINR, formatPct, formatTimestamp } from '../lib/format';
import { DisclaimerBanner, ErrorNotice, LoadingCard, PageHeader, RecBadge } from '../components/ui';

export default function Reports() {
  const [tab, setTab] = useState<'report' | 'audit'>('report');
  const [report, setReport] = useState<any>(null);
  const [audit, setAudit] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  const loadLatest = async () => {
    setLoading(true);
    try {
      const [rep, aud] = await Promise.all([
        apiFetch('/api/reports/daily/latest'),
        apiFetch('/api/reports/audit-trail?limit=60'),
      ]);
      setReport(rep.report || null);
      setAudit(aud.entries || []);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLatest();
  }, []);

  const generateNew = async () => {
    setGenerating(true);
    setError('');
    try {
      const res = await apiFetch('/api/reports/daily/generate', { method: 'POST' });
      setReport(res);
      const aud = await apiFetch('/api/reports/audit-trail?limit=60');
      setAudit(aud.entries || []);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setGenerating(false);
    }
  };

  const sec = report?.sections;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Daily AI Investment Report & Audit Trail"
        subtitle="9-section daily market research brief with confidence scores, timestamps, risk notes, and immutable recommendation logs."
        right={
          <button onClick={generateNew} disabled={generating} className="btn-primary">
            <RefreshCw className={`h-4 w-4 ${generating ? 'animate-spin' : ''}`} />
            {generating ? 'Scanning Live Markets...' : "Generate Today's Report"}
          </button>
        }
      />

      <div className="flex gap-2">
        <button onClick={() => setTab('report')} className={tab === 'report' ? 'btn-primary' : 'btn-secondary'}>
          <FileText className="h-4 w-4" /> Daily Report
        </button>
        <button onClick={() => setTab('audit')} className={tab === 'audit' ? 'btn-primary' : 'btn-secondary'}>
          <History className="h-4 w-4" /> Recommendation Audit Trail ({audit.length})
        </button>
      </div>

      {error && <ErrorNotice message={error} />}

      {loading ? (
        <LoadingCard lines={8} />
      ) : tab === 'report' ? (
        !report ? (
          <div className="card p-10 text-center space-y-3">
            <p className="text-sm text-slate-500">
              No daily investment report has been generated yet. Click <strong>Generate Today&apos;s Report</strong> to run a live scan across NSE benchmarks, flagship stocks, curated AMFI mutual funds, and Indian market news.
            </p>
          </div>
        ) : (
          <div className="space-y-5">
            <DisclaimerBanner text={report.disclaimer} />

            {/* 1. Market Summary */}
            <div className="card p-5 space-y-2">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold">1. Market Summary ({report.report_date})</h2>
                <span className="text-[11px] text-slate-400">Generated: {formatTimestamp(report.generated_at)}</span>
              </div>
              <p className="text-sm text-slate-700 dark:text-slate-300">{sec.market_summary.text}</p>
            </div>

            {/* 2. Top 5 Stocks */}
            <div className="card p-5 space-y-3">
              <h2 className="text-base font-bold">2. Top Five Stocks Worth Researching</h2>
              {(sec.top_five_stocks_to_research || []).length === 0 ? (
                <p className="text-xs text-slate-400">No verified stock quotes available during scan.</p>
              ) : (
                <div className="space-y-2.5">
                  {sec.top_five_stocks_to_research.map((s: any) => (
                    <div key={s.symbol} className="card-muted flex flex-col gap-2 p-3.5 md:flex-row md:items-center md:justify-between">
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <strong className="font-mono">{s.symbol}</strong>
                          <span className="text-xs text-slate-500">{s.company_name}</span>
                          <RecBadge rec={s.recommendation} />
                        </div>
                        <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{s.reasoning}</p>
                        <p className="mt-0.5 text-[10px] text-slate-400">Confidence: {s.confidence_level} · Risk: {s.risk_level} · Updated: {formatTimestamp(s.last_updated)}</p>
                      </div>
                      <div className="text-right font-mono shrink-0">
                        <div className="text-base font-bold">{formatINR(s.current_price)}</div>
                        <div className="text-[11px] text-slate-500">Score {s.score}/100</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* 3. Stocks Showing Weakness */}
            <div className="card p-5 space-y-2.5">
              <h2 className="text-base font-bold">3. Stocks Showing Potential Weakness</h2>
              {(sec.stocks_showing_weakness || []).length === 0 ? (
                <p className="text-xs text-slate-400">None flagged below weakness threshold in this scan.</p>
              ) : (
                sec.stocks_showing_weakness.map((s: any) => (
                  <div key={s.symbol} className="card-muted flex items-center justify-between p-3 text-xs">
                    <div><strong className="font-mono">{s.symbol}</strong> · {s.reasoning}</div>
                    <RecBadge rec={s.recommendation} />
                  </div>
                ))
              )}
            </div>

            {/* 4. Mutual Funds */}
            <div className="card p-5 space-y-2.5">
              <h2 className="text-base font-bold">4. Mutual Funds Worth Researching</h2>
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                {(sec.mutual_funds_to_research || []).map((m: any) => (
                  <div key={m.scheme_code} className="card-muted p-3.5 space-y-1.5 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <strong>{m.scheme_name}</strong>
                      <RecBadge rec={m.recommendation} />
                    </div>
                    <div className="font-mono text-slate-500">
                      NAV ₹{m.current_nav} · 1Y: {formatPct(m.return_1y_pct)} · 3Y CAGR: {formatPct(m.return_3y_cagr_pct)} · Sharpe: {m.sharpe_ratio ?? '—'}
                    </div>
                    <p className="text-slate-600 dark:text-slate-300">{m.reasoning}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* 5, 6, 7, 8, 9 */}
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="card p-5 space-y-2 text-xs">
                <h2 className="text-sm font-bold">5. Portfolio Performance</h2>
                {sec.portfolio_performance?.has_holdings ? (
                  <div className="space-y-1 font-mono">
                    <div>Invested: {formatINR(sec.portfolio_performance.total_invested, 0)}</div>
                    <div>Current: {formatINR(sec.portfolio_performance.current_value, 0)}</div>
                    <div>P&L: {formatINR(sec.portfolio_performance.total_profit_loss, 0)} ({formatPct(sec.portfolio_performance.total_return_pct)})</div>
                  </div>
                ) : (
                  <p className="text-slate-500">{sec.portfolio_performance?.note || 'No portfolio holdings attached.'}</p>
                )}
              </div>
              <div className="card p-5 space-y-2 text-xs">
                <h2 className="text-sm font-bold">6 & 7. Buy / Sell Signals Count</h2>
                <div>Buy Opportunities: <strong className="font-mono text-emerald-500">{sec.buy_opportunities?.length || 0}</strong></div>
                <div>Sell / Avoid Alerts: <strong className="font-mono text-rose-500">{sec.sell_opportunities?.length || 0}</strong></div>
              </div>
              <div className="card p-5 space-y-2 text-xs">
                <h2 className="text-sm font-bold">8. Risk Warnings</h2>
                <ul className="space-y-1 text-slate-600 dark:text-slate-300">
                  {(sec.risk_warnings || []).map((w: string, i: number) => <li key={i}>• {w}</li>)}
                </ul>
              </div>
              <div className="card p-5 space-y-1.5 text-xs">
                <h2 className="text-sm font-bold">9. Allocation Suggestions</h2>
                <p className="text-slate-600 dark:text-slate-300">{sec.allocation_suggestions?.core_note}</p>
                <div className="text-slate-500">Conservative: {sec.allocation_suggestions?.conservative_guide}</div>
                <div className="text-slate-500">Moderate: {sec.allocation_suggestions?.moderate_guide}</div>
                <div className="text-slate-500">Aggressive: {sec.allocation_suggestions?.aggressive_guide}</div>
              </div>
            </div>
          </div>
        )
      ) : (
        <div className="card overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500 dark:border-slate-800 dark:bg-[#131b2c]">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Asset</th>
                <th className="px-4 py-3">Recommendation</th>
                <th className="px-4 py-3">Ref Price/NAV</th>
                <th className="px-4 py-3">Confidence</th>
                <th className="px-4 py-3">Source / Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {audit.length === 0 ? (
                <tr><td colSpan={6} className="p-8 text-center text-slate-400">No recommendation audits logged yet. Analyze a stock or mutual fund to start the immutable audit trail.</td></tr>
              ) : (
                audit.map((a) => (
                  <tr key={a.id}>
                    <td className="px-4 py-2.5 text-slate-500">{formatTimestamp(a.created_at)}</td>
                    <td className="px-4 py-2.5 font-mono font-semibold">{a.symbol} <span className="text-[10px] text-slate-400 uppercase">({a.asset_type})</span></td>
                    <td className="px-4 py-2.5"><RecBadge rec={a.recommendation} /></td>
                    <td className="px-4 py-2.5 font-mono">{a.reference_price ? formatINR(a.reference_price) : '—'}</td>
                    <td className="px-4 py-2.5">{a.confidence_level}</td>
                    <td className="px-4 py-2.5 text-slate-500">{a.data_source} ({a.data_status})</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
