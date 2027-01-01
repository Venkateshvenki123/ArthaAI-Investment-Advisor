import React, { useState } from 'react';
import { AlertTriangle, Calculator, CheckCircle2, ShieldCheck } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch } from '../lib/api';
import { formatINR } from '../lib/format';
import { DisclaimerBanner, GuardrailPill, PageHeader } from '../components/ui';

const ALLOC_COLORS = ['#10b981', '#3b82f6', '#64748b'];

export default function Calculators() {
  const [tab, setTab] = useState<'budget' | 'sip'>('budget');

  // Investment Budget Calculator state
  const [bForm, setBForm] = useState({
    available_capital: 100000,
    monthly_income: 85000,
    monthly_expenses: 40000,
    existing_investments: 50000,
    emergency_savings: 250000,
    investment_duration_years: 7,
    risk_tolerance: 'moderate',
    investment_objective: 'wealth_creation',
    includes_borrowed_money: false,
  });
  const [bResult, setBResult] = useState<any>(null);

  // SIP Calculator state
  const [sForm, setSForm] = useState({
    monthly_sip: 10000,
    expected_annual_return_pct: 12,
    duration_years: 10,
    step_up_pct: 5,
    monthly_income: 85000,
    monthly_expenses: 40000,
    risk_tolerance: 'moderate',
  });
  const [sResult, setSResult] = useState<any>(null);

  const calcBudget = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch('/api/calculators/investment-amount', {
      method: 'POST',
      body: JSON.stringify(bForm),
    });
    setBResult(res);
  };

  const calcSIP = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch('/api/calculators/sip', {
      method: 'POST',
      body: JSON.stringify(sForm),
    });
    setSResult(res);
  };

  const allocPie = bResult
    ? [
        { name: 'Direct Stocks', value: bResult.allocation.stock_budget },
        { name: 'Mutual Funds', value: bResult.allocation.mutual_fund_budget },
        { name: 'Cash & Safety Reserve', value: bResult.allocation.cash_reserve },
      ].filter((d) => d.value > 0)
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Investment Amount & SIP Calculators"
        subtitle="Dynamic, rule-based capital allocation and SIP compounding projections — strictly protecting emergency funds."
        right={<GuardrailPill label="Blocks Emergency & Borrowed Money" />}
      />

      <div className="flex gap-2">
        <button
          onClick={() => setTab('budget')}
          className={tab === 'budget' ? 'btn-primary' : 'btn-secondary'}
        >
          <Calculator className="h-4 w-4" />
          Investment Amount Calculator
        </button>
        <button
          onClick={() => setTab('sip')}
          className={tab === 'sip' ? 'btn-primary' : 'btn-secondary'}
        >
          SIP Projection Calculator
        </button>
      </div>

      {tab === 'budget' ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form onSubmit={calcBudget} className="card space-y-4 p-5 lg:col-span-5">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
              Your Financial Profile
            </h2>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {[
                ['Available Capital (₹)', 'available_capital'],
                ['Monthly Income (₹)', 'monthly_income'],
                ['Monthly Expenses (₹)', 'monthly_expenses'],
                ['Existing Investments (₹)', 'existing_investments'],
                ['Emergency Savings (₹)', 'emergency_savings'],
                ['Investment Duration (Yrs)', 'investment_duration_years'],
              ].map(([label, key]) => (
                <label key={key} className="block text-xs">
                  <span className="mb-1 block text-slate-500">{label}</span>
                  <input
                    type="number"
                    min={0}
                    value={(bForm as any)[key]}
                    onChange={(e) => setBForm({ ...bForm, [key]: Number(e.target.value) })}
                    className="input-field font-mono"
                  />
                </label>
              ))}
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <label className="block text-xs">
                <span className="mb-1 block text-slate-500">Risk Tolerance</span>
                <select
                  value={bForm.risk_tolerance}
                  onChange={(e) => setBForm({ ...bForm, risk_tolerance: e.target.value })}
                  className="input-field"
                >
                  <option value="conservative">Conservative</option>
                  <option value="moderate">Moderate</option>
                  <option value="aggressive">Aggressive</option>
                </select>
              </label>
              <label className="block text-xs">
                <span className="mb-1 block text-slate-500">Objective</span>
                <select
                  value={bForm.investment_objective}
                  onChange={(e) => setBForm({ ...bForm, investment_objective: e.target.value })}
                  className="input-field"
                >
                  <option value="wealth_creation">Wealth Creation</option>
                  <option value="balanced_growth">Balanced Growth</option>
                  <option value="capital_preservation">Capital Preservation</option>
                  <option value="income">Income Generation</option>
                  <option value="tax_saving">Tax Saving (ELSS)</option>
                  <option value="retirement">Retirement</option>
                </select>
              </label>
            </div>
            <label className="flex items-center gap-2 rounded-xl border border-rose-500/20 bg-rose-500/5 p-3 text-xs cursor-pointer">
              <input
                type="checkbox"
                checked={bForm.includes_borrowed_money}
                onChange={(e) => setBForm({ ...bForm, includes_borrowed_money: e.target.checked })}
                className="h-4 w-4 accent-rose-600"
              />
              <span>Does this capital include borrowed money / personal loan / margin?</span>
            </label>
            <button type="submit" className="btn-primary w-full">
              Calculate Optimal Allocation
            </button>
          </form>

          <div className="space-y-4 lg:col-span-7">
            {!bResult ? (
              <div className="card p-10 text-center text-sm text-slate-500">
                Enter your financial numbers and click <strong>Calculate Optimal Allocation</strong> to receive personalized rupee limits dynamically calculated for your risk profile.
              </div>
            ) : (
              <>
                {bResult.warnings?.map((w: string, i: number) => (
                  <div key={i} className="flex items-start gap-2.5 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-800 dark:text-amber-200">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{w}</span>
                  </div>
                ))}

                <div className="card grid grid-cols-1 gap-4 p-5 md:grid-cols-2">
                  <div className="space-y-3">
                    <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                      Suggested Capital Split
                    </h3>
                    {[
                      ['Stock Investments', bResult.allocation.stock_budget, `${bResult.allocation.stock_pct_of_investable}% of investable`, 'text-emerald-500'],
                      ['Mutual Funds', bResult.allocation.mutual_fund_budget, `${bResult.allocation.mutual_fund_pct_of_investable}% of investable`, 'text-blue-500'],
                      ['Cash / Safety Reserve', bResult.allocation.cash_reserve, `${bResult.allocation.cash_pct_of_total}% of total`, 'text-slate-400'],
                    ].map(([label, val, sub, cls]) => (
                      <div key={label as string} className="card-muted flex items-center justify-between p-3">
                        <div>
                          <div className="text-xs font-semibold">{label}</div>
                          <div className="text-[11px] text-slate-500">{sub}</div>
                        </div>
                        <div className={`font-mono text-lg font-bold tabular-nums ${cls}`}>
                          {formatINR(val as number, 0)}
                        </div>
                      </div>
                    ))}
                  </div>
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={allocPie} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={50} outerRadius={80} paddingAngle={3}>
                          {allocPie.map((_, i) => <Cell key={i} fill={ALLOC_COLORS[i % ALLOC_COLORS.length]} />)}
                        </Pie>
                        <Tooltip formatter={(v: any) => formatINR(Number(v), 0)} />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="card p-5">
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500">
                    Position Limits & Diversification Guardrails
                  </h3>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                    {[
                      ['Amount / Stock', formatINR(bResult.sizing_and_limits.suggested_amount_per_stock, 0)],
                      ['Amount / Mutual Fund', formatINR(bResult.sizing_and_limits.suggested_amount_per_mf, 0)],
                      ['Max / Company', `${formatINR(bResult.sizing_and_limits.max_allocation_per_company_inr, 0)} (${bResult.sizing_and_limits.max_allocation_per_company_pct}%)`],
                      ['Stocks to Hold', bResult.sizing_and_limits.recommended_number_of_stocks],
                      ['Max Acceptable Loss', `${formatINR(bResult.sizing_and_limits.max_acceptable_portfolio_loss_inr, 0)} (${bResult.sizing_and_limits.max_acceptable_portfolio_loss_pct}%)`],
                      ['Suggested Monthly SIP', formatINR(bResult.sizing_and_limits.suggested_monthly_sip, 0)],
                    ].map(([k, v]) => (
                      <div key={k as string} className="card-muted p-3">
                        <div className="text-[11px] text-slate-500">{k}</div>
                        <div className="mt-0.5 font-mono text-sm font-bold">{v}</div>
                      </div>
                    ))}
                  </div>
                  <ul className="mt-4 space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
                    {bResult.diversification_plan.rules.map((r: string, i: number) => (
                      <li key={i} className="flex items-start gap-2">
                        <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                        <span>{r}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <DisclaimerBanner text={bResult.disclaimer} />
              </>
            )}
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <form onSubmit={calcSIP} className="card space-y-4 p-5 lg:col-span-4">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
              SIP Assumptions (Estimate Only)
            </h2>
            {[
              ['Monthly SIP Amount (₹)', 'monthly_sip', 500],
              ['Expected Annual Return (% p.a.)', 'expected_annual_return_pct', 0.5],
              ['Investment Duration (Years)', 'duration_years', 1],
              ['Annual Step-Up (%)', 'step_up_pct', 1],
              ['Monthly Income (Optional, ₹)', 'monthly_income', 1000],
              ['Monthly Expenses (Optional, ₹)', 'monthly_expenses', 1000],
            ].map(([label, key, step]) => (
              <label key={key as string} className="block text-xs">
                <span className="mb-1 block text-slate-500">{label}</span>
                <input
                  type="number"
                  step={step as number}
                  value={(sForm as any)[key as string]}
                  onChange={(e) => setSForm({ ...sForm, [key as string]: Number(e.target.value) })}
                  className="input-field font-mono"
                />
              </label>
            ))}
            <button type="submit" className="btn-primary w-full">
              Calculate SIP Estimate
            </button>
          </form>

          <div className="space-y-4 lg:col-span-8">
            {!sResult ? (
              <div className="card p-10 text-center text-sm text-slate-500">
                Enter your monthly SIP amount, expected return assumption, and horizon to generate an estimated compounding breakdown.
              </div>
            ) : (
              <>
                <DisclaimerBanner text={sResult.disclaimer} />
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div className="card p-4">
                    <div className="text-xs text-slate-500">Total Invested</div>
                    <div className="mt-1 font-mono text-2xl font-bold">{formatINR(sResult.summary.total_invested, 0)}</div>
                  </div>
                  <div className="card p-4">
                    <div className="text-xs text-slate-500">Estimated Wealth Gain</div>
                    <div className="mt-1 font-mono text-2xl font-bold text-emerald-500">
                      +{formatINR(sResult.summary.estimated_returns, 0)}
                    </div>
                  </div>
                  <div className="card p-4 border-emerald-500/30">
                    <div className="text-xs text-slate-500">Projected Maturity Value (Est.)</div>
                    <div className="mt-1 font-mono text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                      {formatINR(sResult.summary.estimated_maturity_value, 0)}
                    </div>
                    <div className="text-[11px] text-slate-500">Multiplier: {sResult.summary.wealth_multiplier}x</div>
                  </div>
                </div>

                {sResult.budget_recommendation && (
                  <div className="card-muted flex items-start gap-2.5 p-4 text-xs">
                    <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                    <div>
                      <strong>Budget Check:</strong> {sResult.budget_recommendation.note} Suggested sustainable SIP from your surplus ({formatINR(sResult.budget_recommendation.monthly_surplus, 0)}):{' '}
                      <strong className="font-mono">{formatINR(sResult.budget_recommendation.recommended_sip, 0)}/mo</strong>.
                    </div>
                  </div>
                )}

                <div className="card p-5">
                  <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-white">
                    Year-by-Year Growth Projection (Estimate — Not Guaranteed)
                  </h3>
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={sResult.yearly_breakdown}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                        <XAxis dataKey="year" tick={{ fontSize: 10 }} tickFormatter={(v) => `Y${v}`} />
                        <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `₹${(v / 100000).toFixed(0)}L`} width={50} />
                        <Tooltip
                          contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155', fontSize: 12 }}
                          formatter={(v: any) => formatINR(Number(v), 0)}
                        />
                        <Legend />
                        <Bar dataKey="invested" stackId="a" fill="#3b82f6" name="Invested Principal" />
                        <Bar dataKey="estimated_returns" stackId="a" fill="#10b981" name="Estimated Returns" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  {sResult.scenarios.map((sc: any) => (
                    <div key={sc.label} className="card p-4 text-center">
                      <div className="text-xs text-slate-500">{sc.label} ({sc.rate_pct}% p.a.)</div>
                      <div className="mt-1 font-mono text-lg font-bold">{formatINR(sc.estimated_value, 0)}</div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
