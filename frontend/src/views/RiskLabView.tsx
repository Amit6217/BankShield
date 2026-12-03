import { useEffect, useState } from 'react';
import { Play, ShieldAlert, ShieldCheck, Sparkles, Wand2 } from 'lucide-react';
import { scoreTransaction } from '../api/client';
import type { RiskSimulationInput, RiskSimulationResult, TxType } from '../types';
import { formatCurrency, riskTierStyles } from '../utils/format';

const PRESETS: Array<{ name: string; tag: string; payload: RiskSimulationInput }> = [
  {
    name: 'Classic Account Drain Transfer',
    tag: 'Fraud Pattern',
    payload: {
      type: 'TRANSFER',
      amount: 420000,
      oldbalanceOrg: 420000,
      newbalanceOrig: 0,
      oldbalanceDest: 0,
      newbalanceDest: 0,
      step: 51,
      bankId: 1,
    },
  },
  {
    name: 'Stealth Sub-$200K Cash-Out',
    tag: 'Evades Legacy Rule',
    payload: {
      type: 'CASH_OUT',
      amount: 185000,
      oldbalanceOrg: 185000,
      newbalanceOrig: 0,
      oldbalanceDest: 24500,
      newbalanceDest: 209500,
      step: 268,
      bankId: 2,
    },
  },
  {
    name: 'Suppressed Credit Mule Transfer',
    tag: 'Ledger Anomaly',
    payload: {
      type: 'TRANSFER',
      amount: 92500,
      oldbalanceOrg: 92500,
      newbalanceOrig: 0,
      oldbalanceDest: 12000,
      newbalanceDest: 12000,
      step: 77,
      bankId: 0,
    },
  },
  {
    name: 'Normal Merchant Payment',
    tag: 'Legitimate',
    payload: {
      type: 'PAYMENT',
      amount: 1420.5,
      oldbalanceOrg: 38500,
      newbalanceOrig: 37079.5,
      oldbalanceDest: 0,
      newbalanceDest: 0,
      step: 320,
      bankId: 3,
    },
  },
  {
    name: 'Legitimate Reconciled Transfer',
    tag: 'Legitimate',
    payload: {
      type: 'TRANSFER',
      amount: 35000,
      oldbalanceOrg: 180000,
      newbalanceOrig: 145000,
      oldbalanceDest: 92000,
      newbalanceDest: 127000,
      step: 410,
      bankId: 4,
    },
  },
];

export function RiskLabView() {
  const [form, setForm] = useState<RiskSimulationInput>(PRESETS[1].payload);
  const [result, setResult] = useState<RiskSimulationResult | null>(null);
  const [loading, setLoading] = useState(false);

  const runScore = async (payload: RiskSimulationInput) => {
    setLoading(true);
    try {
      const res = await scoreTransaction(payload);
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void runScore(form);
  }, []);

  const autoReconcileBalances = () => {
    const newOrig = Math.max(0, Number((form.oldbalanceOrg - form.amount).toFixed(2)));
    const newDest =
      form.type === 'CASH_IN'
        ? Math.max(0, Number((form.oldbalanceDest - form.amount).toFixed(2)))
        : Number((form.oldbalanceDest + form.amount).toFixed(2));
    const next = { ...form, newbalanceOrig: newOrig, newbalanceDest: newDest };
    setForm(next);
    void runScore(next);
  };

  const tierStyle = result ? riskTierStyles(result.riskTier) : riskTierStyles('LOW');
  const maxContrib = result
    ? Math.max(...result.contributions.map((c) => Math.abs(c.contribution)), 1)
    : 1;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Transaction Risk Assessment Lab</h2>
        <p className="text-xs text-slate-500">
          Simulate transactions or stress-test edge cases directly against the trained BankShield GBDT fraud scoring engine
        </p>
      </div>

      {/* Presets Strip */}
      <div className="flex flex-wrap gap-2">
        {PRESETS.map((p) => (
          <button
            key={p.name}
            onClick={() => {
              setForm(p.payload);
              void runScore(p.payload);
            }}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-white border border-slate-200 hover:border-blue-400 hover:bg-blue-50/40 text-xs font-medium text-slate-800 shadow-sm transition-all"
          >
            <Sparkles className="w-3.5 h-3.5 text-blue-600" />
            <span>{p.name}</span>
            <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
              {p.tag}
            </span>
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Left: Input Form */}
        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Transaction Parameters</h3>
            <button
              type="button"
              onClick={autoReconcileBalances}
              className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-700"
            >
              <Wand2 className="w-3.5 h-3.5" /> Auto-Reconcile Ledger
            </button>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Channel Type</label>
              <select
                value={form.type}
                onChange={(e) => setForm({ ...form, type: e.target.value as TxType })}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
              >
                <option value="TRANSFER">TRANSFER</option>
                <option value="CASH_OUT">CASH_OUT</option>
                <option value="PAYMENT">PAYMENT</option>
                <option value="CASH_IN">CASH_IN</option>
                <option value="DEBIT">DEBIT</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Amount ($)</label>
              <input
                type="number"
                min="0"
                step="100"
                value={form.amount}
                onChange={(e) => setForm({ ...form, amount: Number(e.target.value) })}
                className="w-full px-3 py-2 text-xs font-mono rounded-lg border border-slate-300"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Originator Old Balance</label>
              <input
                type="number"
                min="0"
                step="100"
                value={form.oldbalanceOrg}
                onChange={(e) => setForm({ ...form, oldbalanceOrg: Number(e.target.value) })}
                className="w-full px-3 py-2 text-xs font-mono rounded-lg border border-slate-300"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Originator New Balance</label>
              <input
                type="number"
                min="0"
                step="100"
                value={form.newbalanceOrig}
                onChange={(e) => setForm({ ...form, newbalanceOrig: Number(e.target.value) })}
                className="w-full px-3 py-2 text-xs font-mono rounded-lg border border-slate-300"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Destination Old Balance</label>
              <input
                type="number"
                min="0"
                step="100"
                value={form.oldbalanceDest}
                onChange={(e) => setForm({ ...form, oldbalanceDest: Number(e.target.value) })}
                className="w-full px-3 py-2 text-xs font-mono rounded-lg border border-slate-300"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Destination New Balance</label>
              <input
                type="number"
                min="0"
                step="100"
                value={form.newbalanceDest}
                onChange={(e) => setForm({ ...form, newbalanceDest: Number(e.target.value) })}
                className="w-full px-3 py-2 text-xs font-mono rounded-lg border border-slate-300"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">
                Simulation Step (Hour {form.step % 24}:00)
              </label>
              <input
                type="range"
                min="1"
                max="743"
                value={form.step}
                onChange={(e) => setForm({ ...form, step: Number(e.target.value) })}
                className="w-full accent-blue-600 mt-1.5"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Bank Partition</label>
              <select
                value={form.bankId}
                onChange={(e) => setForm({ ...form, bankId: Number(e.target.value) })}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
              >
                <option value={0}>Bank 0 (Alpha)</option>
                <option value={1}>Bank 1 (Meridian)</option>
                <option value={2}>Bank 2 (Crest)</option>
                <option value={3}>Bank 3 (Horizon)</option>
                <option value={4}>Bank 4 (Summit)</option>
              </select>
            </div>
          </div>

          <button
            onClick={() => runScore(form)}
            disabled={loading}
            className="w-full py-2.5 px-4 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold inline-flex items-center justify-center gap-2 shadow-sm transition-colors disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" />
            {loading ? 'Scoring Transaction...' : 'Assess Transaction Risk'}
          </button>
        </div>

        {/* Right: Scoring Output & Attribution */}
        <div className="xl:col-span-7 space-y-5">
          {result && (
            <>
              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-center">
                  <div>
                    <div className="text-xs font-medium text-slate-500">Risk Score</div>
                    <div className="mt-1 flex items-baseline gap-2">
                      <span className={`text-4xl font-bold tabular-nums ${tierStyle.text}`}>
                        {result.riskScore.toFixed(1)}
                      </span>
                      <span className="text-xs text-slate-400">/ 100</span>
                    </div>
                    <div className="mt-2 h-2 w-full bg-slate-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full transition-all duration-300 ${tierStyle.bar}`}
                        style={{ width: `${Math.min(100, Math.max(2, result.riskScore))}%` }}
                      />
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50">
                    <div className="text-[11px] text-slate-500">Decision Engine</div>
                    <div className="mt-1 flex items-center gap-1.5 text-sm font-bold text-slate-900">
                      {result.riskScore >= 60 ? (
                        <ShieldAlert className="w-4 h-4 text-red-600" />
                      ) : (
                        <ShieldCheck className="w-4 h-4 text-emerald-600" />
                      )}
                      {result.recommendation.replace('_', ' ')}
                    </div>
                    <div className="text-[11px] text-slate-500 mt-1">{result.patternTag}</div>
                  </div>

                  <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 space-y-1 text-xs">
                    <div className="flex justify-between">
                      <span className="text-slate-500">Legacy Rule:</span>
                      <span className="font-medium text-slate-800">
                        {result.legacyFlagged ? 'Flagged' : 'Not Flagged'}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Orig Error:</span>
                      <span className="font-mono tabular-nums text-slate-800">
                        {formatCurrency(result.origBalanceError)}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Dest Error:</span>
                      <span className="font-mono tabular-nums text-slate-800">
                        {formatCurrency(result.destBalanceError)}
                      </span>
                    </div>
                  </div>
                </div>

                <div className={`mt-4 p-3.5 rounded-lg border ${tierStyle.bg} ${tierStyle.border} text-xs text-slate-800`}>
                  {result.analystSummary}
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                <h3 className="text-sm font-semibold text-slate-900 mb-3">
                  Real-Time Feature Attribution Breakdown
                </h3>
                <div className="space-y-2.5">
                  {result.contributions.slice(0, 8).map((c) => {
                    const isRisk = c.direction === 'risk';
                    const pct = Math.min(100, (Math.abs(c.contribution) / maxContrib) * 100);
                    return (
                      <div key={c.feature} className="space-y-1">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-medium text-slate-800">
                            {c.label}{' '}
                            <span className="font-mono text-[11px] text-slate-500 ml-1">
                              ({String(c.value)})
                            </span>
                          </span>
                          <span
                            className={`font-mono tabular-nums font-semibold ${
                              isRisk ? 'text-red-600' : 'text-emerald-600'
                            }`}
                          >
                            {c.contribution >= 0 ? '+' : ''}
                            {c.contribution.toFixed(2)}
                          </span>
                        </div>
                        <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${isRisk ? 'bg-red-500' : 'bg-emerald-500'}`}
                            style={{ width: `${Math.max(3, pct)}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
