import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Lock, Save } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import { ErrorNotice, PageHeader } from '../components/ui';

export default function Auth() {
  const { user, login, register, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [form, setForm] = useState({ full_name: '', email: '', password: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  // Profile editor when logged in
  const [profile, setProfile] = useState({
    available_balance: 0,
    monthly_income: 0,
    monthly_expenses: 0,
    emergency_savings: 0,
    risk_tolerance: 'moderate',
    investment_horizon_years: 5,
    max_single_stock_pct: 15,
    max_sector_pct: 30,
  });
  const [savedMsg, setSavedMsg] = useState('');

  useEffect(() => {
    if (user?.profile) {
      setProfile({ ...user.profile });
    }
  }, [user]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      if (mode === 'login') await login(form.email, form.password);
      else await register(form.full_name, form.email, form.password);
      navigate('/');
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg('');
    try {
      await apiFetch('/api/auth/profile', {
        method: 'PUT',
        body: JSON.stringify(profile),
      });
      await refreshUser();
      setSavedMsg('Investor profile & risk limits saved.');
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (user) {
    return (
      <div className="mx-auto max-w-2xl space-y-6">
        <PageHeader
          title="Investor Profile & Risk Limits"
          subtitle={`Signed in as ${user.email}. These limits power portfolio allocation, risk warnings, and cash balance tracking.`}
        />
        {error && <ErrorNotice message={error} />}
        {savedMsg && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-600 dark:text-emerald-300">
            <CheckCircle2 className="h-4 w-4" />
            {savedMsg}
          </div>
        )}
        <form onSubmit={handleSaveProfile} className="card space-y-4 p-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {[
              ['Available Investment Balance (₹)', 'available_balance'],
              ['Monthly Income (₹)', 'monthly_income'],
              ['Monthly Expenses (₹)', 'monthly_expenses'],
              ['Emergency Savings (₹)', 'emergency_savings'],
              ['Investment Horizon (Years)', 'investment_horizon_years'],
              ['Max Single Stock Limit (%)', 'max_single_stock_pct'],
              ['Max Sector Exposure Limit (%)', 'max_sector_pct'],
            ].map(([label, key]) => (
              <label key={key} className="text-xs">
                <span className="mb-1 block text-slate-500">{label}</span>
                <input
                  type="number"
                  step="any"
                  value={(profile as any)[key]}
                  onChange={(e) => setProfile({ ...profile, [key]: Number(e.target.value) })}
                  className="input-field font-mono"
                />
              </label>
            ))}
            <label className="text-xs">
              <span className="mb-1 block text-slate-500">Risk Tolerance</span>
              <select
                value={profile.risk_tolerance}
                onChange={(e) => setProfile({ ...profile, risk_tolerance: e.target.value as any })}
                className="input-field"
              >
                <option value="conservative">Conservative</option>
                <option value="moderate">Moderate</option>
                <option value="aggressive">Aggressive</option>
              </select>
            </label>
          </div>
          <button type="submit" className="btn-primary">
            <Save className="h-4 w-4" /> Save Profile & Limits
          </button>
        </form>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-md space-y-6 pt-8">
      <div className="text-center">
        <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-600 text-white">
          <Lock className="h-6 w-6" />
        </div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          {mode === 'login' ? 'Sign In to ArthaAI' : 'Create Investor Account'}
        </h1>
        <p className="mt-1 text-sm text-slate-500">Secure JWT authentication · Personal portfolio & alerts stay private.</p>
      </div>

      {error && <ErrorNotice message={error} />}

      <form onSubmit={handleSubmit} className="card space-y-4 p-6">
        {mode === 'register' && (
          <label className="block text-xs">
            <span className="mb-1 block text-slate-500">Full Name</span>
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="input-field" placeholder="Rahul Sharma" />
          </label>
        )}
        <label className="block text-xs">
          <span className="mb-1 block text-slate-500">Email Address</span>
          <input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="input-field" placeholder="investor@example.com" />
        </label>
        <label className="block text-xs">
          <span className="mb-1 block text-slate-500">Password</span>
          <input required type="password" minLength={6} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="input-field" placeholder="••••••••" />
        </label>
        <button type="submit" disabled={busy} className="btn-primary w-full">
          {busy ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
        </button>
        <div className="text-center text-xs text-slate-500">
          {mode === 'login' ? (
            <>New here? <button type="button" onClick={() => setMode('register')} className="font-semibold text-emerald-500 hover:underline">Create an account</button></>
          ) : (
            <>Already have an account? <button type="button" onClick={() => setMode('login')} className="font-semibold text-emerald-500 hover:underline">Sign in</button></>
          )}
        </div>
      </form>
    </div>
  );
}
