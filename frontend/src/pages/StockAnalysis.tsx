import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Activity,
  Bookmark,
  ExternalLink,
  Newspaper,
  Search,
  Send,
  Sparkles,
  Target,
} from 'lucide-react';
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import {
  formatINR,
  formatINRCompact,
  formatNumber,
  formatPct,
  formatTimestamp,
  valueColorClass,
} from '../lib/format';
import {
  DataFreshnessBadge,
  DisclaimerBanner,
  ErrorNotice,
  EvidenceRow,
  LoadingCard,
  PageHeader,
  RecBadge,
} from '../components/ui';

export default function StockAnalysis() {
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [query, setQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [exchangeFilter, setExchangeFilter] = useState('ALL');
  const [selectedSymbol, setSelectedSymbol] = useState(params.get('symbol') || 'HDFCBANK.NS');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [watchMsg, setWatchMsg] = useState('');

  // Ask AI state
  const [question, setQuestion] = useState('');
  const [aiReply, setAiReply] = useState<any>(null);
  const [aiLoading, setAiLoading] = useState(false);

  // Per-stock live news
  const [stockNews, setStockNews] = useState<any[]>([]);
  const [newsLoading, setNewsLoading] = useState(false);

  useEffect(() => {
    apiFetch(`/api/market/search?q=${encodeURIComponent(query)}&exchange=${exchangeFilter}`)
      .then((res) => setSearchResults(res.results || []))
      .catch(() => setSearchResults([]));
  }, [query, exchangeFilter]);

  const loadStock = async (sym: string) => {
    setLoading(true);
    setError('');
    setWatchMsg('');
    setAiReply(null);
    setStockNews([]);
    setNewsLoading(true);
    setParams({ symbol: sym });
    apiFetch(`/api/intelligence/stock/${encodeURIComponent(sym)}/news?limit=8`)
      .then((nRes) => setStockNews(nRes.articles || []))
      .catch(() => setStockNews([]))
      .finally(() => setNewsLoading(false));
    try {
      const res = await apiFetch(`/api/market/stocks/${encodeURIComponent(sym)}/analyze`);
      setData(res);
    } catch (e: any) {
      setError(e.message);
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStock(selectedSymbol);
  }, [selectedSymbol]);

  const handleWatchlist = async () => {
    if (!user) {
      navigate('/auth');
      return;
    }
    try {
      await apiFetch('/api/portfolio/watchlist', {
        method: 'POST',
        body: JSON.stringify({
          asset_type: 'stock',
          symbol: data.symbol,
          name: data.company_name,
          target_buy_price: data.trade_plan?.recommended_entry_price || null,
        }),
      });
      setWatchMsg('Saved to watchlist');
    } catch (e: any) {
      setWatchMsg(e.message);
    }
  };

  const handleAskAI = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || !data) return;
    setAiLoading(true);
    try {
      const trimmedContext = { ...data, history: undefined, technicals: { ...data.technicals, chart_series: undefined } };
      const res = await apiFetch('/api/market/ask-ai', {
        method: 'POST',
        body: JSON.stringify({ question, symbol: data.symbol, context: trimmedContext }),
      });
      setAiReply(res);
    } catch (err: any) {
      setAiReply({ answer: err.message, mode: 'error' });
    } finally {
      setAiLoading(false);
    }
  };

  const fund = data?.fundamentals || {};
  const tech = data?.technicals || {};
  const ind = tech?.indicators || {};
  const analysis = data?.analysis;
  const chart = tech?.chart_series || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Stock Analysis (NSE / BSE)"
        subtitle="Deep fundamental ratios, RSI, MACD, moving averages (20/50/100/200), support/resistance, and explainable ratings."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Searchable Stock Directory */}
        <aside className="card lg:col-span-3 flex flex-col p-4 lg:max-h-[82vh]">
          <div className="relative">
            <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search TCS, Reliance, Bank..."
              className="input-field pl-9"
            />
          </div>
          <div className="mt-2.5 flex gap-1.5">
            {['ALL', 'NSE', 'BSE'].map((ex) => (
              <button
                key={ex}
                onClick={() => setExchangeFilter(ex)}
                className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                  exchangeFilter === ex
                    ? 'bg-emerald-600 text-white'
                    : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {ex}
              </button>
            ))}
          </div>
          <div className="mt-3 flex-1 space-y-1 overflow-y-auto pr-1">
            {searchResults.map((s) => (
              <button
                key={s.symbol}
                onClick={() => setSelectedSymbol(s.symbol)}
                className={`w-full rounded-xl p-2.5 text-left transition ${
                  selectedSymbol === s.symbol
                    ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                    : 'hover:bg-slate-100 dark:hover:bg-slate-800/70'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold">{s.ticker}</span>
                  <span className="text-[10px] font-medium text-slate-400">{s.exchange}</span>
                </div>
                <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">{s.name}</div>
              </button>
            ))}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (query.trim()) setSelectedSymbol(query.trim().toUpperCase());
            }}
            className="mt-3 border-t border-slate-200 pt-3 dark:border-slate-800"
          >
            <button type="submit" className="btn-secondary w-full text-xs">
              Analyze Custom Symbol ({query ? query.toUpperCase() : 'e.g. ZOMATO.NS'})
            </button>
          </form>
        </aside>

        {/* Main Analysis Panel */}
        <div className="space-y-5 lg:col-span-9">
          {error && <ErrorNotice message={error} />}
          {loading ? (
            <>
              <LoadingCard lines={4} />
              <LoadingCard lines={8} />
            </>
          ) : data ? (
            <>
              {/* Header Card */}
              <div className="card p-5">
                <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                  <div>
                    <div className="flex flex-wrap items-center gap-2.5">
                      <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                        {data.company_name}
                      </h2>
                      <span className="rounded-lg bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                        {data.symbol}
                      </span>
                      <span className="text-xs text-slate-400">{data.sector}</span>
                    </div>
                    <div className="mt-2 flex flex-wrap items-baseline gap-3">
                      <span className="font-mono text-3xl font-bold tabular-nums text-slate-900 dark:text-white">
                        {formatINR(data.current_price)}
                      </span>
                      <span className={`font-mono text-sm font-semibold tabular-nums ${valueColorClass(data.day_change_pct)}`}>
                        {data.day_change !== null && data.day_change !== undefined
                          ? `${data.day_change >= 0 ? '+' : ''}${formatNumber(data.day_change)} (${formatPct(data.day_change_pct)})`
                          : '—'}
                      </span>
                    </div>
                    <div className="mt-2">
                      <DataFreshnessBadge
                        status={data.data_status}
                        timestamp={data.last_updated}
                        source={data.data_source}
                      />
                    </div>
                  </div>

                  <div className="flex flex-col items-start gap-2.5 md:items-end">
                    {analysis && <RecBadge rec={analysis.recommendation} size="lg" />}
                    {analysis && (
                      <div className="text-xs text-slate-500">
                        Score: <strong className="font-mono text-slate-900 dark:text-white">{analysis.composite_score}/100</strong> · Confidence: <strong>{analysis.confidence_level}</strong>
                      </div>
                    )}
                    <div className="flex flex-wrap gap-2">
                      <button onClick={handleWatchlist} className="btn-secondary text-xs">
                        <Bookmark className="h-3.5 w-3.5" />
                        {watchMsg || 'Add to Watchlist'}
                      </button>
                      <button
                        onClick={() => navigate(`/advisor?symbol=${encodeURIComponent(data.symbol)}`)}
                        className="btn-primary text-xs"
                      >
                        <Target className="h-3.5 w-3.5" />
                        Buy/Sell Plan
                      </button>
                    </div>
                  </div>
                </div>

                {data.error && (
                  <div className="mt-4">
                    <ErrorNotice message={data.error} />
                  </div>
                )}
              </div>

              {analysis && (
                <>
                  {/* Explanation & Risk */}
                  <div className="card p-5 space-y-3">
                    <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                      <Activity className="h-4 w-4 text-emerald-500" />
                      Why {analysis.recommendation}? (Fundamental {analysis.fundamental_score} · Technical {analysis.technical_score})
                    </div>
                    <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-300">
                      {analysis.reasoning}
                    </p>
                    <DisclaimerBanner text={analysis.risk_explanation} />
                  </div>

                  {/* Fundamental Metrics Grid */}
                  <div className="card p-5">
                    <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500">
                      Fundamental & Valuation Snapshot
                    </h3>
                    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-5">
                      {[
                        ['Market Cap', formatINRCompact(fund.market_cap)],
                        ['52W High', formatINR(fund.fifty_two_week_high)],
                        ['52W Low', formatINR(fund.fifty_two_week_low)],
                        ['P/E Ratio', fund.pe_ratio !== null && fund.pe_ratio !== undefined ? `${fund.pe_ratio.toFixed(2)}x` : '—'],
                        ['EPS (TTM)', formatINR(fund.eps)],
                        ['ROE', formatPct(fund.roe_pct, false)],
                        ['ROCE (Est.)', formatPct(fund.roce_pct, false)],
                        ['Debt / Equity', fund.debt_to_equity !== null && fund.debt_to_equity !== undefined ? `${fund.debt_to_equity.toFixed(2)}x` : '—'],
                        ['Revenue Growth', formatPct(fund.revenue_growth_pct)],
                        ['Profit Growth', formatPct(fund.profit_growth_pct)],
                        ['Dividend Yield', formatPct(fund.dividend_yield_pct, false)],
                        ['P/B Ratio', fund.pb_ratio !== null && fund.pb_ratio !== undefined ? `${fund.pb_ratio.toFixed(2)}x` : '—'],
                        ['Beta', fund.beta !== null && fund.beta !== undefined ? fund.beta.toFixed(2) : '—'],
                        ['Volume', data.volume ? formatNumber(data.volume, 0) : '—'],
                        ['20D Avg Vol', ind.avg_volume_20d ? formatNumber(ind.avg_volume_20d, 0) : '—'],
                      ].map(([label, val]) => (
                        <div key={label as string} className="card-muted p-3">
                          <div className="text-[11px] text-slate-500">{label}</div>
                          <div className="mt-0.5 font-mono text-sm font-semibold tabular-nums">{val}</div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Interactive Price + Moving Averages Chart */}
                  {chart.length > 0 && (
                    <div className="card p-5 space-y-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                          Price Action & Moving Averages (20 / 50 / 200 DMA)
                        </h3>
                        <div className="flex gap-3 text-[11px] text-slate-500">
                          <span className="text-emerald-500">● Close</span>
                          <span className="text-sky-500">● SMA 20</span>
                          <span className="text-amber-500">● SMA 50</span>
                          <span className="text-rose-500">● SMA 200</span>
                        </div>
                      </div>
                      <div className="h-72">
                        <ResponsiveContainer width="100%" height="100%">
                          <ComposedChart data={chart}>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                            <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={30} />
                            <YAxis domain={['auto', 'auto']} tick={{ fontSize: 10 }} width={60} />
                            <Tooltip
                              contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: 12, fontSize: 12 }}
                              formatter={(val: any) => (typeof val === 'number' ? formatINR(val) : val)}
                            />
                            <Area type="monotone" dataKey="close" stroke="#10b981" fill="#10b981" fillOpacity={0.08} strokeWidth={2} name="Close" />
                            <Line type="monotone" dataKey="sma_20" stroke="#0ea5e9" dot={false} strokeWidth={1.4} name="SMA 20" />
                            <Line type="monotone" dataKey="sma_50" stroke="#f59e0b" dot={false} strokeWidth={1.4} name="SMA 50" />
                            <Line type="monotone" dataKey="sma_200" stroke="#f43f5e" dot={false} strokeWidth={1.4} name="SMA 200" />
                          </ComposedChart>
                        </ResponsiveContainer>
                      </div>

                      {/* RSI & MACD Subcharts */}
                      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                        <div>
                          <div className="mb-1 text-xs font-medium text-slate-500">
                            RSI (14): <strong className="font-mono">{ind.rsi_14}</strong> — {ind.rsi_label}
                          </div>
                          <div className="h-40">
                            <ResponsiveContainer width="100%" height="100%">
                              <LineChart data={chart.slice(-90)}>
                                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                                <XAxis dataKey="date" tick={{ fontSize: 9 }} minTickGap={25} />
                                <YAxis domain={[0, 100]} tick={{ fontSize: 9 }} width={32} />
                                <ReferenceLine y={70} stroke="#f43f5e" strokeDasharray="3 3" />
                                <ReferenceLine y={30} stroke="#10b981" strokeDasharray="3 3" />
                                <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155', fontSize: 11 }} />
                                <Line type="monotone" dataKey="rsi_14" stroke="#8b5cf6" dot={false} strokeWidth={2} name="RSI(14)" />
                              </LineChart>
                            </ResponsiveContainer>
                          </div>
                        </div>

                        <div>
                          <div className="mb-1 text-xs font-medium text-slate-500">
                            MACD (12,26,9): <strong className="font-mono">{ind.macd}</strong> — {ind.macd_label}
                          </div>
                          <div className="h-40">
                            <ResponsiveContainer width="100%" height="100%">
                              <ComposedChart data={chart.slice(-90)}>
                                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                                <XAxis dataKey="date" tick={{ fontSize: 9 }} minTickGap={25} />
                                <YAxis tick={{ fontSize: 9 }} width={40} />
                                <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155', fontSize: 11 }} />
                                <Bar dataKey="macd_hist" fill="#64748b" name="Histogram" />
                                <Line type="monotone" dataKey="macd" stroke="#10b981" dot={false} strokeWidth={1.6} name="MACD" />
                                <Line type="monotone" dataKey="macd_signal" stroke="#f59e0b" dot={false} strokeWidth={1.6} name="Signal" />
                              </ComposedChart>
                            </ResponsiveContainer>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Technical Levels Table */}
                  <div className="card p-5">
                    <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500">
                      Technical Levels & Moving Averages
                    </h3>
                    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                      {[
                        ['Trend Regime', tech.trend],
                        ['SMA 20', formatINR(ind.sma_20)],
                        ['SMA 50', formatINR(ind.sma_50)],
                        ['SMA 100', formatINR(ind.sma_100)],
                        ['SMA 200', formatINR(ind.sma_200)],
                        ['Support 1 / 2', `${formatINR(ind.support_1, 0)} / ${formatINR(ind.support_2, 0)}`],
                        ['Resistance 1 / 2', `${formatINR(ind.resistance_1, 0)} / ${formatINR(ind.resistance_2, 0)}`],
                        ['1Y Max Drawdown', ind.max_drawdown_pct !== null ? `${ind.max_drawdown_pct}%` : '—'],
                      ].map(([k, v]) => (
                        <div key={k as string} className="card-muted p-3">
                          <div className="text-[11px] text-slate-500">{k}</div>
                          <div className="mt-0.5 font-mono text-sm font-semibold tabular-nums">{v}</div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Supporting Evidence */}
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div className="card p-5 space-y-2.5">
                      <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Fundamental Evidence</h3>
                      {(analysis.fundamental_evidence || []).length === 0 ? (
                        <p className="text-xs text-slate-400">Partial fundamental feed for this symbol.</p>
                      ) : (
                        analysis.fundamental_evidence.map((e: any, i: number) => <EvidenceRow key={i} {...e} />)
                      )}
                    </div>
                    <div className="card p-5 space-y-2.5">
                      <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Technical Evidence</h3>
                      {(analysis.technical_evidence || []).map((e: any, i: number) => <EvidenceRow key={i} {...e} />)}
                    </div>
                  </div>

                  {/* Latest Company News */}
                  <div className="card p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                        <Newspaper className="h-4 w-4 text-sky-500" />
                        Latest News for {data.ticker}
                      </h3>
                      <span className="text-[11px] text-slate-400">Primary publisher links · Automated sentiment cue</span>
                    </div>
                    {newsLoading ? (
                      <p className="text-xs text-slate-400">Fetching live headlines...</p>
                    ) : stockNews.length === 0 ? (
                      <p className="text-xs text-slate-400">No recent verified headlines returned for {data.ticker}.</p>
                    ) : (
                      <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
                        {stockNews.map((art, i) => (
                          <div key={i} className="card-muted flex flex-col justify-between p-3 text-xs space-y-1.5">
                            <div className="flex items-center justify-between gap-2 text-[10px]">
                              <span className="font-semibold text-sky-600 dark:text-sky-400 truncate">{art.source}</span>
                              <span
                                className={`shrink-0 rounded px-1.5 py-0.5 font-semibold ${
                                  art.sentiment === 'potentially_positive'
                                    ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300'
                                    : art.sentiment === 'potentially_negative'
                                    ? 'bg-rose-500/15 text-rose-600 dark:text-rose-300'
                                    : 'bg-slate-500/15 text-slate-500'
                                }`}
                              >
                                {art.sentiment.replace('potentially_', '').toUpperCase()}
                              </span>
                            </div>
                            <div className="font-medium leading-snug text-slate-800 dark:text-slate-100">{art.title}</div>
                            <div className="flex items-center justify-between text-[10px] text-slate-400 pt-1">
                              <span>{formatTimestamp(art.published_at)}</span>
                              {art.url && (
                                <a href={art.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-medium text-emerald-600 hover:underline dark:text-emerald-400">
                                  Read <ExternalLink className="h-3 w-3" />
                                </a>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Ask AI About This Stock */}
                  <div className="card p-5 space-y-3">
                    <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                      <Sparkles className="h-4 w-4 text-emerald-500" />
                      Ask AI Research Assistant about {data.ticker}
                    </div>
                    <form onSubmit={handleAskAI} className="flex gap-2">
                      <input
                        value={question}
                        onChange={(e) => setQuestion(e.target.value)}
                        placeholder={`e.g. Is ${data.ticker} risky for a 3-year horizon?`}
                        className="input-field flex-1"
                      />
                      <button type="submit" disabled={aiLoading} className="btn-primary">
                        <Send className="h-4 w-4" />
                        {aiLoading ? 'Thinking...' : 'Ask'}
                      </button>
                    </form>
                    {aiReply && (
                      <div className="card-muted space-y-1.5 p-4 text-sm whitespace-pre-wrap text-slate-700 dark:text-slate-200">
                        <div>{aiReply.answer}</div>
                        <div className="text-[11px] text-slate-400">
                          Engine: {aiReply.mode} ({aiReply.model}) · {aiReply.disclaimer}
                        </div>
                      </div>
                    )}
                  </div>
                </>
              )}
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
}
