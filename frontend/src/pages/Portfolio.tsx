import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Briefcase, Plus, Trash2 } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { formatINR, formatPct, valueColorClass } from '../lib/format';
import {
  EmptyState,
  ErrorNotice,
  LoadingCard,
  PageHeader,
  StatCard,
} from '../components/ui';

export default function Portfolio() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);
  const [watchlist, setWatchlist] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [tab, setTab] = useState<'stocks' | 'mfs' | 'sips' | 'dividends' | 'watchlist'>('stocks');

  // Forms
  const today = new Date().toISOString().slice(0, 10);
  const [stockForm, setStockForm] = useState({
    symbol: '',
    quantity: '',
    avg_buy_price: '',
    purchase_date: today,
    stop_loss: '',
    target_price: '',
    brokerage_paid: '0',
  });
  const [mfForm, setMfForm] = useState({
    scheme_code: '',
    scheme_name: '',
    category: 'Index Fund',
    units: '',
    avg_nav: '',
    purchase_date: today,
    investment_type: 'sip',
  });
  const [sipForm, setSipForm] = useState({
    scheme_code: '',
    scheme_name: '',
    monthly_amount: '',
    sip_day: '5',
    start_date: today,
  });
  const [divForm, setDivForm] = useState({ symbol: '', amount: '', ex_date: today, notes: '' });

  const loadAll = async () => {
    if (!user) return;
    setLoading(true);
    try {
      const [p, w] = await Promise.all([
        apiFetch('/api/portfolio/summary'),
        apiFetch('/api/portfolio/watchlist'),
      ]);
      setData(p);
      setWatchlist(w.items || []);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [user]);

  if (!user) {
    return (
      <div className="space-y-6">
        <PageHeader title="Portfolio & SIP Management" subtitle="Track your stocks, mutual funds, dividends, SIPs, and rebalancing suggestions." />
        <EmptyState
          icon={<Briefcase className="h-6 w-6" />}
          title="Sign in to Manage Your Portfolio"
          description="Your holdings, dividends, SIP plans, and watchlists are securely stored per user account on the backend."
          action={<button onClick={() => navigate('/auth')} className="btn-primary">Sign In / Register</button>}
        />
      </div>
    );
  }

  const addStock = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await apiFetch('/api/portfolio/stocks', {
        method: 'POST',
        body: JSON.stringify({
          symbol: stockForm.symbol,
          quantity: Number(stockForm.quantity),
          avg_buy_price: Number(stockForm.avg_buy_price),
          purchase_date: stockForm.purchase_date,
          stop_loss: stockForm.stop_loss ? Number(stockForm.stop_loss) : null,
          target_price: stockForm.target_price ? Number(stockForm.target_price) : null,
          brokerage_paid: Number(stockForm.brokerage_paid || 0),
        }),
      });
      setStockForm({ symbol: '', quantity: '', avg_buy_price: '', purchase_date: today, stop_loss: '', target_price: '', brokerage_paid: '0' });
      loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const addMF = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await apiFetch('/api/portfolio/mutual-funds', {
        method: 'POST',
        body: JSON.stringify({
          scheme_code: mfForm.scheme_code,
          scheme_name: mfForm.scheme_name || null,
          category: mfForm.category,
          units: Number(mfForm.units),
          avg_nav: Number(mfForm.avg_nav),
          purchase_date: mfForm.purchase_date,
          investment_type: mfForm.investment_type,
        }),
      });
      setMfForm({ scheme_code: '', scheme_name: '', category: 'Index Fund', units: '', avg_nav: '', purchase_date: today, investment_type: 'sip' });
      loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const addSIP = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/portfolio/sips', {
        method: 'POST',
        body: JSON.stringify({
          scheme_code: sipForm.scheme_code,
          scheme_name: sipForm.scheme_name || null,
          monthly_amount: Number(sipForm.monthly_amount),
          sip_day: Number(sipForm.sip_day),
          start_date: sipForm.start_date,
        }),
      });
      setSipForm({ scheme_code: '', scheme_name: '', monthly_amount: '', sip_day: '5', start_date: today });
      loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const addDiv = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/portfolio/dividends', {
        method: 'POST',
        body: JSON.stringify({ ...divForm, amount: Number(divForm.amount) }),
      });
      setDivForm({ symbol: '', amount: '', ex_date: today, notes: '' });
      loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const s = data?.summary || {};

  return (
    <div className="space-y-6">
      <PageHeader
        title="Portfolio & SIP Management"
        subtitle="Manual record-keeping with live NSE/BSE/AMFI valuations. Zero unauthorized automated trades."
      />
      {error && <ErrorNotice message={error} />}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Invested" value={formatINR(s.total_invested || 0, 0)} />
        <StatCard label="Current Value" value={formatINR(s.current_value || 0, 0)} />
        <StatCard
          label="Total P&L"
          value={`${(s.total_profit_loss || 0) >= 0 ? '+' : ''}${formatINR(s.total_profit_loss || 0, 0)}`}
          valueClassName={valueColorClass(s.total_profit_loss)}
          subvalue={formatPct(s.total_return_pct || 0)}
        />
        <StatCard label="Dividends Received" value={formatINR(s.total_dividends || 0, 0)} subvalue={`Active SIPs: ${formatINR(s.active_sip_monthly_total || 0, 0)}/mo`} />
      </div>

      {data?.rebalancing_suggestions?.length > 0 && (
        <div className="card p-4 text-xs space-y-1">
          <div className="font-semibold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
            Portfolio Rebalancing Guidance
          </div>
          {data.rebalancing_suggestions.map((msg: string, i: number) => (
            <div key={i} className="text-slate-600 dark:text-slate-300">• {msg}</div>
          ))}
        </div>
      )}

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          ['stocks', `Stocks (${data?.stock_holdings?.length || 0})`],
          ['mfs', `Mutual Funds (${data?.mf_holdings?.length || 0})`],
          ['sips', `SIP Plans (${data?.sips?.length || 0})`],
          ['dividends', `Dividends (${data?.dividends?.length || 0})`],
          ['watchlist', `Watchlist (${watchlist.length})`],
        ].map(([k, label]) => (
          <button
            key={k}
            onClick={() => setTab(k as any)}
            className={tab === k ? 'btn-primary py-2 text-xs' : 'btn-secondary py-2 text-xs'}
          >
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <LoadingCard lines={6} />
      ) : tab === 'stocks' ? (
        <div className="space-y-4">
          <form onSubmit={addStock} className="card grid grid-cols-2 gap-3 p-4 md:grid-cols-7 md:items-end">
            <label className="text-xs"><span className="text-slate-500">Symbol</span><input required value={stockForm.symbol} onChange={(e) => setStockForm({ ...stockForm, symbol: e.target.value })} placeholder="TCS.NS" className="input-field mt-1" /></label>
            <label className="text-xs"><span className="text-slate-500">Qty</span><input required type="number" step="any" value={stockForm.quantity} onChange={(e) => setStockForm({ ...stockForm, quantity: e.target.value })} className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Buy Price (₹)</span><input required type="number" step="any" value={stockForm.avg_buy_price} onChange={(e) => setStockForm({ ...stockForm, avg_buy_price: e.target.value })} className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Buy Date</span><input required type="date" value={stockForm.purchase_date} onChange={(e) => setStockForm({ ...stockForm, purchase_date: e.target.value })} className="input-field mt-1" /></label>
            <label className="text-xs"><span className="text-slate-500">Stop Loss</span><input type="number" step="any" value={stockForm.stop_loss} onChange={(e) => setStockForm({ ...stockForm, stop_loss: e.target.value })} placeholder="Optional" className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Target</span><input type="number" step="any" value={stockForm.target_price} onChange={(e) => setStockForm({ ...stockForm, target_price: e.target.value })} placeholder="Optional" className="input-field mt-1 font-mono" /></label>
            <button type="submit" className="btn-primary h-[40px] text-xs"><Plus className="h-4 w-4" /> Add</button>
          </form>

          <div className="card overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500 dark:border-slate-800 dark:bg-[#131b2c]">
                <tr>
                  <th className="px-4 py-3">Stock</th>
                  <th className="px-4 py-3">Qty</th>
                  <th className="px-4 py-3">Avg Buy</th>
                  <th className="px-4 py-3">Current</th>
                  <th className="px-4 py-3">Value</th>
                  <th className="px-4 py-3">P&L</th>
                  <th className="px-4 py-3">SL / Target</th>
                  <th className="px-4 py-3"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(data?.stock_holdings || []).length === 0 ? (
                  <tr><td colSpan={8} className="p-8 text-center text-slate-400">No stocks added yet. Record your first NSE/BSE holding above.</td></tr>
                ) : (
                  data.stock_holdings.map((h: any) => (
                    <tr key={h.id}>
                      <td className="px-4 py-3"><div className="font-semibold">{h.symbol}</div><div className="text-[11px] text-slate-400">{h.sector}</div></td>
                      <td className="px-4 py-3 font-mono">{h.quantity}</td>
                      <td className="px-4 py-3 font-mono">{formatINR(h.avg_buy_price)}</td>
                      <td className="px-4 py-3 font-mono">{formatINR(h.current_price)}</td>
                      <td className="px-4 py-3 font-mono">{formatINR(h.current_value, 0)}</td>
                      <td className={`px-4 py-3 font-mono font-semibold ${valueColorClass(h.profit_loss)}`}>
                        {h.profit_loss !== null ? `${h.profit_loss >= 0 ? '+' : ''}${formatINR(h.profit_loss, 0)} (${formatPct(h.profit_loss_pct)})` : '—'}
                      </td>
                      <td className="px-4 py-3 font-mono text-[11px]">
                        {h.stop_loss ? `SL ${formatINR(h.stop_loss, 0)}` : '—'} / {h.target_price ? `T ${formatINR(h.target_price, 0)}` : '—'}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button onClick={async () => { await apiFetch(`/api/portfolio/stocks/${h.id}`, { method: 'DELETE' }); loadAll(); }} className="text-slate-400 hover:text-rose-500">
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : tab === 'mfs' ? (
        <div className="space-y-4">
          <form onSubmit={addMF} className="card grid grid-cols-2 gap-3 p-4 md:grid-cols-6 md:items-end">
            <label className="text-xs"><span className="text-slate-500">AMFI Code</span><input required value={mfForm.scheme_code} onChange={(e) => setMfForm({ ...mfForm, scheme_code: e.target.value })} placeholder="120716" className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Category</span><input value={mfForm.category} onChange={(e) => setMfForm({ ...mfForm, category: e.target.value })} className="input-field mt-1" /></label>
            <label className="text-xs"><span className="text-slate-500">Units</span><input required type="number" step="any" value={mfForm.units} onChange={(e) => setMfForm({ ...mfForm, units: e.target.value })} className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Avg NAV (₹)</span><input required type="number" step="any" value={mfForm.avg_nav} onChange={(e) => setMfForm({ ...mfForm, avg_nav: e.target.value })} className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Date</span><input required type="date" value={mfForm.purchase_date} onChange={(e) => setMfForm({ ...mfForm, purchase_date: e.target.value })} className="input-field mt-1" /></label>
            <button type="submit" className="btn-primary h-[40px] text-xs"><Plus className="h-4 w-4" /> Add MF</button>
          </form>

          <div className="card overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500 dark:border-slate-800 dark:bg-[#131b2c]">
                <tr><th className="px-4 py-3">Scheme</th><th className="px-4 py-3">Units</th><th className="px-4 py-3">Avg NAV</th><th className="px-4 py-3">Curr NAV</th><th className="px-4 py-3">Value</th><th className="px-4 py-3">P&L</th><th className="px-4 py-3"></th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(data?.mf_holdings || []).length === 0 ? (
                  <tr><td colSpan={7} className="p-8 text-center text-slate-400">No mutual fund holdings yet. Add an AMFI scheme code above (e.g. 120716).</td></tr>
                ) : (
                  data.mf_holdings.map((m: any) => (
                    <tr key={m.id}>
                      <td className="px-4 py-3"><div className="font-semibold">{m.scheme_name}</div><div className="text-[11px] text-slate-400">{m.category} · #{m.scheme_code}</div></td>
                      <td className="px-4 py-3 font-mono">{m.units}</td>
                      <td className="px-4 py-3 font-mono">{formatINR(m.avg_nav, 2)}</td>
                      <td className="px-4 py-3 font-mono">{formatINR(m.current_nav, 2)}</td>
                      <td className="px-4 py-3 font-mono">{formatINR(m.current_value, 0)}</td>
                      <td className={`px-4 py-3 font-mono font-semibold ${valueColorClass(m.profit_loss)}`}>
                        {m.profit_loss !== null ? `${m.profit_loss >= 0 ? '+' : ''}${formatINR(m.profit_loss, 0)} (${formatPct(m.profit_loss_pct)})` : '—'}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button onClick={async () => { await apiFetch(`/api/portfolio/mutual-funds/${m.id}`, { method: 'DELETE' }); loadAll(); }} className="text-slate-400 hover:text-rose-500">
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : tab === 'sips' ? (
        <div className="space-y-4">
          <form onSubmit={addSIP} className="card grid grid-cols-2 gap-3 p-4 md:grid-cols-5 md:items-end">
            <label className="text-xs"><span className="text-slate-500">AMFI Code</span><input required value={sipForm.scheme_code} onChange={(e) => setSipForm({ ...sipForm, scheme_code: e.target.value })} placeholder="122639" className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Monthly ₹</span><input required type="number" value={sipForm.monthly_amount} onChange={(e) => setSipForm({ ...sipForm, monthly_amount: e.target.value })} className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Day (1–28)</span><input required type="number" min={1} max={28} value={sipForm.sip_day} onChange={(e) => setSipForm({ ...sipForm, sip_day: e.target.value })} className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Start Date</span><input required type="date" value={sipForm.start_date} onChange={(e) => setSipForm({ ...sipForm, start_date: e.target.value })} className="input-field mt-1" /></label>
            <button type="submit" className="btn-primary h-[40px] text-xs"><Plus className="h-4 w-4" /> Add SIP</button>
          </form>
          <div className="card p-4 space-y-2">
            {(data?.sips || []).length === 0 ? (
              <p className="py-4 text-center text-xs text-slate-400">No active SIP plans tracked yet.</p>
            ) : (
              data.sips.map((sp: any) => (
                <div key={sp.id} className="card-muted flex items-center justify-between p-3 text-xs">
                  <div>
                    <div className="font-semibold">{sp.scheme_name}</div>
                    <div className="text-slate-500">#{sp.scheme_code} · Due day {sp.sip_day} monthly · Started {sp.start_date}</div>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="font-mono text-sm font-bold text-emerald-500">{formatINR(sp.monthly_amount, 0)}/mo</span>
                    <button onClick={async () => { await apiFetch(`/api/portfolio/sips/${sp.id}`, { method: 'DELETE' }); loadAll(); }} className="text-slate-400 hover:text-rose-500"><Trash2 className="h-4 w-4" /></button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      ) : tab === 'dividends' ? (
        <div className="space-y-4">
          <form onSubmit={addDiv} className="card grid grid-cols-2 gap-3 p-4 md:grid-cols-5 md:items-end">
            <label className="text-xs"><span className="text-slate-500">Symbol</span><input required value={divForm.symbol} onChange={(e) => setDivForm({ ...divForm, symbol: e.target.value })} placeholder="ITC.NS" className="input-field mt-1" /></label>
            <label className="text-xs"><span className="text-slate-500">Amount (₹)</span><input required type="number" step="any" value={divForm.amount} onChange={(e) => setDivForm({ ...divForm, amount: e.target.value })} className="input-field mt-1 font-mono" /></label>
            <label className="text-xs"><span className="text-slate-500">Ex-Date</span><input required type="date" value={divForm.ex_date} onChange={(e) => setDivForm({ ...divForm, ex_date: e.target.value })} className="input-field mt-1" /></label>
            <label className="text-xs"><span className="text-slate-500">Notes</span><input value={divForm.notes} onChange={(e) => setDivForm({ ...divForm, notes: e.target.value })} className="input-field mt-1" /></label>
            <button type="submit" className="btn-primary h-[40px] text-xs"><Plus className="h-4 w-4" /> Record</button>
          </form>
          <div className="card p-4 space-y-2">
            {(data?.dividends || []).length === 0 ? (
              <p className="py-4 text-center text-xs text-slate-400">No dividends recorded yet.</p>
            ) : (
              data.dividends.map((d: any) => (
                <div key={d.id} className="card-muted flex items-center justify-between p-3 text-xs">
                  <div><strong>{d.symbol}</strong> · {d.ex_date} {d.notes && `· ${d.notes}`}</div>
                  <span className="font-mono font-bold text-emerald-500">+{formatINR(d.amount)}</span>
                </div>
              ))
            )}
          </div>
        </div>
      ) : (
        <div className="card p-4 space-y-2">
          {watchlist.length === 0 ? (
            <p className="py-6 text-center text-xs text-slate-400">Your watchlist is empty. Add stocks from the Stock Analysis page.</p>
          ) : (
            watchlist.map((w) => (
              <div key={w.id} className="card-muted flex items-center justify-between p-3 text-xs">
                <div>
                  <button onClick={() => navigate(`/advisor?symbol=${encodeURIComponent(w.symbol)}`)} className="font-semibold hover:text-emerald-500">
                    {w.symbol} — {w.name}
                  </button>
                  {w.target_buy_price && <div className="text-slate-500">Target Buy: {formatINR(w.target_buy_price)}</div>}
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right font-mono">
                    <div>{formatINR(w.current_price)}</div>
                    <div className={valueColorClass(w.day_change_pct)}>{formatPct(w.day_change_pct)}</div>
                  </div>
                  <button onClick={async () => { await apiFetch(`/api/portfolio/watchlist/${w.id}`, { method: 'DELETE' }); loadAll(); }} className="text-slate-400 hover:text-rose-500">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
