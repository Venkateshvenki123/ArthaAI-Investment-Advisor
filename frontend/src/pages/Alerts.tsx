import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bell, CheckCheck, Play, Plus, Trash2 } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { formatTimestamp } from '../lib/format';
import { EmptyState, PageHeader } from '../components/ui';

export default function Alerts() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [rules, setRules] = useState<any[]>([]);
  const [emailConfigured, setEmailConfigured] = useState(false);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [evalMsg, setEvalMsg] = useState('');
  const [form, setForm] = useState({
    asset_type: 'stock',
    symbol: '',
    rule_type: 'price_below',
    threshold_value: '',
    channel: 'in_app',
  });

  const load = async () => {
    if (!user) return;
    const [r, n] = await Promise.all([
      apiFetch('/api/alerts/rules'),
      apiFetch('/api/alerts/notifications'),
    ]);
    setRules(r.rules || []);
    setEmailConfigured(Boolean(r.email_delivery_configured));
    setNotifications(n.notifications || []);
  };

  useEffect(() => {
    load();
  }, [user]);

  if (!user) {
    return (
      <div className="space-y-6">
        <PageHeader title="Alerts & Notifications" subtitle="Price triggers, stop-loss alerts, target hits, SIP reminders, and email/in-app notifications." />
        <EmptyState
          icon={<Bell className="h-6 w-6" />}
          title="Sign in to Configure Alerts"
          description="Create custom price, target, and stop-loss alert rules and receive in-app or SMTP email notifications."
          action={<button onClick={() => navigate('/auth')} className="btn-primary">Sign In</button>}
        />
      </div>
    );
  }

  const addRule = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/api/alerts/rules', {
      method: 'POST',
      body: JSON.stringify({
        ...form,
        threshold_value: form.threshold_value ? Number(form.threshold_value) : null,
      }),
    });
    setForm({ asset_type: 'stock', symbol: '', rule_type: 'price_below', threshold_value: '', channel: 'in_app' });
    load();
  };

  const evaluate = async () => {
    const res = await apiFetch('/api/alerts/evaluate', { method: 'POST' });
    setEvalMsg(`Evaluated rules: ${res.triggered_count} new alert(s) triggered.`);
    load();
  };

  const markAllRead = async () => {
    await apiFetch('/api/alerts/notifications/read-all', { method: 'POST' });
    load();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Alerts & Notifications"
        subtitle={`Channel status: In-App Active · Email SMTP ${emailConfigured ? 'Configured' : 'Not configured (set SMTP_* in .env)'}`}
        right={
          <button onClick={evaluate} className="btn-primary text-xs">
            <Play className="h-4 w-4" /> Run Alert Check Now
          </button>
        }
      />

      {evalMsg && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-700 dark:text-emerald-300">
          {evalMsg}
        </div>
      )}

      {/* Create Rule */}
      <form onSubmit={addRule} className="card grid grid-cols-2 gap-3 p-4 md:grid-cols-6 md:items-end">
        <label className="text-xs">
          <span className="text-slate-500">Symbol</span>
          <input required value={form.symbol} onChange={(e) => setForm({ ...form, symbol: e.target.value })} placeholder="TCS.NS" className="input-field mt-1" />
        </label>
        <label className="text-xs">
          <span className="text-slate-500">Condition</span>
          <select value={form.rule_type} onChange={(e) => setForm({ ...form, rule_type: e.target.value })} className="input-field mt-1">
            <option value="price_below">Price Below (Buy Opp)</option>
            <option value="price_above">Price Above (Breakout)</option>
            <option value="stop_loss">Stop-Loss Trigger</option>
            <option value="target_hit">Target Price Hit</option>
            <option value="sip_reminder">SIP Reminder</option>
          </select>
        </label>
        <label className="text-xs">
          <span className="text-slate-500">Threshold (₹)</span>
          <input type="number" step="any" value={form.threshold_value} onChange={(e) => setForm({ ...form, threshold_value: e.target.value })} className="input-field mt-1 font-mono" />
        </label>
        <label className="text-xs">
          <span className="text-slate-500">Channel</span>
          <select value={form.channel} onChange={(e) => setForm({ ...form, channel: e.target.value })} className="input-field mt-1">
            <option value="in_app">In-App</option>
            <option value="email">Email</option>
            <option value="both">In-App + Email</option>
          </select>
        </label>
        <button type="submit" className="btn-primary h-[40px] text-xs md:col-span-2">
          <Plus className="h-4 w-4" /> Create Alert Rule
        </button>
      </form>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="card p-5 space-y-3">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500">Active Rules ({rules.length})</h2>
          {rules.length === 0 ? (
            <p className="text-xs text-slate-400">No alert rules created yet.</p>
          ) : (
            rules.map((r) => (
              <div key={r.id} className="card-muted flex items-center justify-between p-3 text-xs">
                <div>
                  <strong className="font-mono">{r.symbol}</strong> · {r.rule_type.replace('_', ' ')} {r.threshold_value ? `₹${r.threshold_value}` : ''}
                  <div className="text-[10px] text-slate-400">Channel: {r.channel}</div>
                </div>
                <button onClick={async () => { await apiFetch(`/api/alerts/rules/${r.id}`, { method: 'DELETE' }); load(); }} className="text-slate-400 hover:text-rose-500">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))
          )}
        </div>

        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500">Notifications ({notifications.length})</h2>
            {notifications.length > 0 && (
              <button onClick={markAllRead} className="text-xs font-medium text-emerald-500 hover:underline inline-flex items-center gap-1">
                <CheckCheck className="h-3.5 w-3.5" /> Mark all read
              </button>
            )}
          </div>
          {notifications.length === 0 ? (
            <p className="text-xs text-slate-400">No notifications yet. Click &ldquo;Run Alert Check Now&rdquo; to evaluate holdings & rules.</p>
          ) : (
            notifications.map((n) => (
              <div key={n.id} className={`card-muted p-3 text-xs space-y-1 ${n.is_read ? 'opacity-65' : 'border-emerald-500/30'}`}>
                <div className="flex items-center justify-between">
                  <strong className={n.severity === 'danger' ? 'text-rose-500' : n.severity === 'success' ? 'text-emerald-500' : ''}>{n.title}</strong>
                  <span className="text-[10px] text-slate-400">{formatTimestamp(n.created_at)}</span>
                </div>
                <p className="text-slate-600 dark:text-slate-300">{n.message}</p>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
