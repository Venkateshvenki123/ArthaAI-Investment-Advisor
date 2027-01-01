import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { CheckCircle2, Search, ShieldAlert, Target } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { formatINR, formatNumber, formatPct, valueColorClass } from '../lib/format';
import {
  DataFreshnessBadge,
  DisclaimerBanner,
  ErrorNotice,
  EvidenceRow,
  LoadingCard,
  PageHeader,
  RecBadge,
} from '../components/ui';

export default function BuySellAdvisor() {
  const [params, setParams] = useSearchParams();
  const [symbol, setSymbol] = useState(params.get('symbol') || 'RELIANCE.NS');
  const [inputSym, setInputSym] = useState(params.get('symbol') || 'RELIANCE.NS');
  const [amount, setAmount] = useState<number>(10000);
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchPlan = async (sym: string, invAmt: number) => {
    setLoading(true);
    setError('');
    setParams({ symbol: sym });
    try {
      const res = await apiFetch(
        `/api/market/stocks/${encodeURIComponent(sym)}/analyze?investment_amount=${invAmt || 10000}`
      );
      setData(res);
    } catch (e: any) {
      setError(e.message);
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPlan(symbol, amount);
  }, [symbol]);

  const plan = data?.trade_plan;
  const an = data?.analysis;
  const sizing = plan?.position_sizing;

  // Price ladder positioning %
  const ladderMin = plan ? Math.min(plan.stop_loss, plan.current_price) * 0.985 : 0;
  const ladderMax = plan ? Math.max(plan.target_price, plan.current_price) * 1.015 : 100;
  const pctPos = (p: number) =>
    ladderMax > ladderMin ? Math.max(2, Math.min(98, ((p - ladderMin) / (ladderMax - ladderMin)) * 100)) : 50;

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Buy & Sell Advisor"
        subtitle="Entry range, target price, stop-loss, risk-to-reward ratio, holding period, exit conditions, and rupee position sizing."
      />

      {/* Query Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (inputSym.trim()) {
            const norm = inputSym.trim().toUpperCase();
            setSymbol(norm);
            fetchPlan(norm, amount);
          }
        }}
        className="card flex flex-col gap-3 p-4 md:flex-row md:items-end"
      >
        <div className="flex-1">
          <label className="mb-1 block text-xs font-medium text-slate-500">NSE / BSE Stock Symbol</label>
          <div className="relative">
            <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <input
              value={inputSym}
              onChange={(e) => setInputSym(e.target.value)}
              placeholder="e.g. RELIANCE.NS, TCS.NS, HDFCBANK.NS, INFY.NS"
              className="input-field pl-9"
            />
          </div>
        </div>
        <div className="w-full md:w-52">
          <label className="mb-1 block text-xs font-medium text-slate-500">Investment Amount (₹)</label>
          <input
            type="number"
            min={500}
            step={500}
            value={amount}
            onChange={(e) => setAmount(Number(e.target.value))}
            className="input-field font-mono"
          />
        </div>
        <button type="submit" disabled={loading} className="btn-primary h-[42px]">
          <Target className="h-4 w-4" />
          Generate Trade Plan
        </button>
      </form>

      {/* Quick chips */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-slate-500">Quick select:</span>
        {['RELIANCE.NS', 'HDFCBANK.NS', 'TCS.NS', 'INFY.NS', 'ICICIBANK.NS', 'ITC.NS', 'LT.NS', 'SUNPHARMA.NS'].map((s) => (
          <button
            key={s}
            onClick={() => {
              setInputSym(s);
              setSymbol(s);
            }}
            className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
              symbol === s
                ? 'border-emerald-500 bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                : 'border-slate-200 text-slate-600 hover:border-slate-400 dark:border-slate-700 dark:text-slate-300'
            }`}
          >
            {s.replace('.NS', '')}
          </button>
        ))}
      </div>

      {error && <ErrorNotice message={error} />}
      {loading && <LoadingCard lines={8} />}

      {!loading && data && !plan && (
        <ErrorNotice message={data.error || 'No verified live market price is available; trade plan was intentionally NOT generated.'} />
      )}

      {!loading && data && plan && an && (
        <div className="space-y-5">
          {/* Primary Trade Plan Card */}
          <div className="card p-6">
            <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
              <div>
                <div className="flex flex-wrap items-center gap-3">
                  <h2 className="text-2xl font-bold text-slate-900 dark:text-white">{data.company_name}</h2>
                  <span className="rounded-lg bg-slate-100 px-2.5 py-0.5 font-mono text-xs font-semibold dark:bg-slate-800">
                    {data.symbol}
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
              <div className="flex flex-col items-start gap-1.5 md:items-end">
                <RecBadge rec={plan.recommendation} size="lg" />
                <div className="text-xs text-slate-500">
                  Confidence: <strong>{an.confidence_level}</strong> · Risk: <strong>{an.risk_level}</strong> · Score:{' '}
                  <strong className="font-mono">{an.composite_score}/100</strong>
                </div>
              </div>
            </div>

            {/* Key Levels Grid */}
            <div className="mt-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
              <div className="card-muted p-4">
                <div className="text-[11px] uppercase tracking-wider text-slate-500">Current Market Price</div>
                <div className="mt-1 font-mono text-2xl font-bold tabular-nums">{formatINR(plan.current_price)}</div>
                <div className={`text-xs font-mono ${valueColorClass(data.day_change_pct)}`}>
                  {formatPct(data.day_change_pct)} today
                </div>
              </div>
              <div className="card-muted border-sky-500/30 p-4">
                <div className="text-[11px] uppercase tracking-wider text-sky-600 dark:text-sky-400">Suggested Entry Range</div>
                <div className="mt-1 font-mono text-xl font-bold tabular-nums">
                  ₹{formatNumber(plan.entry_range_low, 0)} – ₹{formatNumber(plan.entry_range_high, 0)}
                </div>
                <div className="text-xs text-slate-500">Ref Entry: {formatINR(plan.recommended_entry_price)}</div>
              </div>
              <div className="card-muted border-emerald-500/30 p-4">
                <div className="text-[11px] uppercase tracking-wider text-emerald-600 dark:text-emerald-400">Target Price</div>
                <div className="mt-1 font-mono text-2xl font-bold text-emerald-600 dark:text-emerald-400 tabular-nums">
                  {formatINR(plan.target_price)}
                </div>
                <div className={`text-xs font-mono ${valueColorClass(plan.potential_upside_pct)}`}>
                  Potential Upside: {formatPct(plan.potential_upside_pct)}
                </div>
              </div>
              <div className="card-muted border-rose-500/30 p-4">
                <div className="text-[11px] uppercase tracking-wider text-rose-600 dark:text-rose-400">Stop-Loss Price</div>
                <div className="mt-1 font-mono text-2xl font-bold text-rose-600 dark:text-rose-400 tabular-nums">
                  {formatINR(plan.stop_loss)}
                </div>
                <div className="text-xs font-mono text-rose-500">
                  Max Downside: -{Math.abs(plan.potential_downside_pct).toFixed(2)}%
                </div>
              </div>
            </div>

            {/* Visual Price Ladder */}
            <div className="mt-6 rounded-xl bg-slate-50 p-4 dark:bg-[#131b2c]">
              <div className="mb-3 flex flex-wrap items-center justify-between text-xs text-slate-500">
                <span>Visual Trade Setup Ladder</span>
                <span>
                  Risk : Reward <strong className="font-mono text-slate-900 dark:text-white">{plan.risk_to_reward_ratio}</strong> · Holding:{' '}
                  <strong>{plan.expected_holding_period}</strong>
                </span>
              </div>
              <div className="relative h-3 w-full rounded-full bg-gradient-to-r from-rose-500/40 via-amber-400/30 to-emerald-500/40">
                {[
                  { label: `SL ₹${formatNumber(plan.stop_loss, 0)}`, pos: pctPos(plan.stop_loss), color: 'bg-rose-500' },
                  { label: `CMP ₹${formatNumber(plan.current_price, 0)}`, pos: pctPos(plan.current_price), color: 'bg-sky-400' },
                  { label: `Target ₹${formatNumber(plan.target_price, 0)}`, pos: pctPos(plan.target_price), color: 'bg-emerald-500' },
                ].map((m) => (
                  <div
                    key={m.label}
                    style={{ left: `${m.pos}%` }}
                    className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2"
                  >
                    <div className={`h-5 w-5 rounded-full border-2 border-white shadow dark:border-slate-900 ${m.color}`} />
                    <div className="mt-2 whitespace-nowrap text-center font-mono text-[10px] font-semibold text-slate-700 dark:text-slate-200 -translate-x-1/2 relative left-1/2">
                      {m.label}
                    </div>
                  </div>
                ))}
              </div>
              <div className="h-5" />
            </div>
          </div>

          {/* Position Sizing + Exit Conditions */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <div className="card p-5 space-y-3">
              <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
                Position Sizing ({formatINR(sizing.requested_amount, 0)} Budget)
              </h3>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div className="card-muted p-3">
                  <div className="text-[11px] text-slate-500">Estimated Shares</div>
                  <div className="font-mono text-lg font-bold">{sizing.estimated_shares}</div>
                </div>
                <div className="card-muted p-3">
                  <div className="text-[11px] text-slate-500">Capital Deployed</div>
                  <div className="font-mono text-lg font-bold">{formatINR(sizing.estimated_capital_used)}</div>
                </div>
                <div className="card-muted p-3">
                  <div className="text-[11px] text-slate-500">Potential Gain at Target</div>
                  <div className="font-mono text-lg font-bold text-emerald-500">
                    +{formatINR(sizing.potential_gain_at_target)}
                  </div>
                </div>
                <div className="card-muted p-3">
                  <div className="text-[11px] text-slate-500">Max Loss at Stop-Loss</div>
                  <div className="font-mono text-lg font-bold text-rose-500">
                    -{formatINR(sizing.max_loss_at_stop_loss)}
                  </div>
                </div>
              </div>
              <p className="text-xs text-slate-500">
                Unallocated cash: <strong className="font-mono">{formatINR(sizing.unallocated_cash)}</strong> · Est. NSE round-trip statutory charges (STT/stamp/GST):{' '}
                <strong className="font-mono">{formatINR(sizing.estimated_roundtrip_charges)}</strong>.
              </p>
            </div>

            <div className="card p-5 space-y-3">
              <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
                Suggested Exit Conditions
              </h3>
              <ul className="space-y-2.5">
                {plan.exit_conditions.map((cond: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-2.5 text-sm text-slate-700 dark:text-slate-300">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                    <span>{cond}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Reasoning & Risk Explanation */}
          <div className="card p-5 space-y-4">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
              <ShieldAlert className="h-4 w-4 text-amber-500" />
              Recommendation Reasoning & Risk Disclosure
            </h3>
            <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-300">{an.reasoning}</p>
            <DisclaimerBanner text={an.risk_explanation} />
            <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
              {[...(an.fundamental_evidence || []), ...(an.technical_evidence || [])].map((e: any, i: number) => (
                <EvidenceRow key={i} {...e} />
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
