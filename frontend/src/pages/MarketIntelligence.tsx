import React, { useEffect, useState } from 'react';
import { ExternalLink, Newspaper, RefreshCw, TrendingDown, TrendingUp } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { formatTimestamp } from '../lib/format';
import { DisclaimerBanner, LoadingCard, PageHeader } from '../components/ui';

export default function MarketIntelligence() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<'all' | 'positive' | 'negative' | 'macro' | 'earnings'>('all');

  const load = async () => {
    setLoading(true);
    try {
      const res = await apiFetch('/api/intelligence/overview');
      setData(res);
    } catch {
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const articles: any[] = data?.all_articles || [];
  const filtered = articles.filter((a) => {
    if (filter === 'positive') return a.sentiment === 'potentially_positive';
    if (filter === 'negative') return a.sentiment === 'potentially_negative';
    if (filter === 'macro') return a.event_type === 'Macro / Policy / RBI';
    if (filter === 'earnings') return a.event_type === 'Earnings / Corporate';
    return true;
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Market Intelligence"
        subtitle="Live Indian financial news, RBI/macro policy updates, earnings cues, and event impact classification with primary source links."
        right={
          <button onClick={load} className="btn-secondary">
            <RefreshCw className="h-4 w-4" /> Refresh News
          </button>
        }
      />

      <DisclaimerBanner text={data?.disclaimer || 'Headlines are sourced directly from original publishers. Automated sentiment tags are cues — NOT verified facts or investment advice.'} />

      {loading ? (
        <LoadingCard lines={6} />
      ) : !data || articles.length === 0 ? (
        <div className="card p-10 text-center text-sm text-slate-500">
          Live financial news feeds are currently unreachable. Check internet connectivity or configure <code>NEWS_API_KEY</code> in backend <code>.env</code>.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <div className="card p-4">
              <div className="text-xs text-slate-500">Headline Tone</div>
              <div className="mt-1 text-base font-bold text-slate-900 dark:text-white">{data.summary.overall_tone}</div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Potentially Positive</div>
              <div className="mt-1 flex items-center gap-1.5 font-mono text-2xl font-bold text-emerald-500">
                <TrendingUp className="h-5 w-5" />
                {data.summary.potentially_positive}
              </div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Potentially Negative</div>
              <div className="mt-1 flex items-center gap-1.5 font-mono text-2xl font-bold text-rose-500">
                <TrendingDown className="h-5 w-5" />
                {data.summary.potentially_negative}
              </div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Verified Sources</div>
              <div className="mt-1 font-mono text-2xl font-bold">{data.sources?.length || 0}</div>
              <div className="text-[10px] text-slate-400 truncate">{(data.sources || []).join(', ')}</div>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            {[
              ['all', 'All Headlines'],
              ['positive', 'Potentially Positive'],
              ['negative', 'Potentially Negative'],
              ['macro', 'RBI / Macro / Policy'],
              ['earnings', 'Earnings & Corporate'],
            ].map(([k, label]) => (
              <button
                key={k}
                onClick={() => setFilter(k as any)}
                className={`rounded-full border px-3.5 py-1.5 text-xs font-medium ${
                  filter === k
                    ? 'border-emerald-500 bg-emerald-600 text-white'
                    : 'border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-[#0f1624] dark:text-slate-300'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {filtered.map((art, i) => (
              <article key={i} className="card flex flex-col justify-between p-4 transition hover:border-slate-400 dark:hover:border-slate-700">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                    <span className="inline-flex items-center gap-1 font-semibold text-sky-600 dark:text-sky-400">
                      <Newspaper className="h-3.5 w-3.5" />
                      {art.source}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-500 dark:bg-slate-800">
                        {art.event_type}
                      </span>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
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
                  </div>
                  <h3 className="text-sm font-semibold leading-snug text-slate-900 dark:text-white">
                    {art.title}
                  </h3>
                  {art.summary && <p className="text-xs leading-relaxed text-slate-500 dark:text-slate-400 line-clamp-3">{art.summary}</p>}
                </div>
                <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2.5 text-[11px] text-slate-400 dark:border-slate-800">
                  <span>{formatTimestamp(art.published_at)}</span>
                  {art.url && (
                    <a
                      href={art.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-medium text-emerald-600 hover:underline dark:text-emerald-400"
                    >
                      Source <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
