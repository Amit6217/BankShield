import { useState } from 'react';
import {
  AlertOctagon,
  ArrowUpRight,
  DollarSign,
  ShieldAlert,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { OverviewSummary, TransactionRecord } from '../types';
import {
  formatCurrency,
  formatNumber,
  formatStepTime,
  riskTierStyles,
  triageStyles,
  txTypeStyles,
} from '../utils/format';

interface OverviewViewProps {
  overview: OverviewSummary;
  alerts: TransactionRecord[];
  onInspectTransaction: (txId: string) => void;
  onNavigateTransactions: (preset?: { risk_tier?: string; ground_truth?: string }) => void;
}

type TrendMetric = 'fraudVolume' | 'fraudCount' | 'fraudRatePct';

export function OverviewView({
  overview,
  alerts,
  onInspectTransaction,
  onNavigateTransactions,
}: OverviewViewProps) {
  const [trendMetric, setTrendMetric] = useState<TrendMetric>('fraudVolume');
  const { datasetInfo, modelSnapshot, typeBreakdown, dailyTrend } = overview;

  const avgFraudMultiple =
    datasetInfo.avgLegitAmount > 0
      ? (datasetInfo.avgFraudAmount / datasetInfo.avgLegitAmount).toFixed(1)
      : '—';

  return (
    <div className="space-y-6">
      {/* Executive Insight Banner */}
      <div className="rounded-xl bg-gradient-to-r from-navy-900 via-navy-800 to-blue-950 text-white p-5 border border-slate-800 shadow-sm flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="space-y-1">
          <div className="inline-flex items-center gap-2 text-xs font-medium text-blue-300">
            <ShieldCheck className="w-4 h-4" />
            PaySim Full-Ledger Telemetry ({formatNumber(datasetInfo.totalRows)} Transactions · {datasetInfo.simulationDays} Days)
          </div>
          <h2 className="text-lg font-semibold tracking-tight">
            BankShield XGBoost detects {modelSnapshot.recallAtDefault.toFixed(1)}% of fraud vs.{' '}
            {datasetInfo.legacyRecallPct.toFixed(2)}% by legacy threshold rules
          </h2>
          <p className="text-xs text-slate-300 max-w-3xl">
            PaySim&apos;s built-in rule (<code className="font-mono text-blue-200">isFlaggedFraud</code>) only catches{' '}
            <span className="font-mono font-semibold text-white">{datasetInfo.legacyTruePositives}</span> of{' '}
            <span className="font-mono font-semibold text-white">{formatNumber(datasetInfo.totalFraudCount)}</span>{' '}
            fraudulent transfers. BankShield recovers{' '}
            <span className="font-mono font-semibold text-emerald-300">
              {modelSnapshot.fraudVolumePreventedPct.toFixed(1)}%
            </span>{' '}
            of held-out test fraud dollar exposure at {modelSnapshot.precisionAtDefault.toFixed(1)}% precision.
          </p>
        </div>
        <div className="flex items-center gap-2.5 shrink-0">
          <button
            onClick={() => onNavigateTransactions({ ground_truth: 'MISSED_LEGACY' })}
            className="px-3.5 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-medium text-white border border-white/15 transition-colors inline-flex items-center gap-1.5"
          >
            Inspect Legacy-Missed Frauds <ArrowUpRight className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => onNavigateTransactions({ risk_tier: 'CRITICAL' })}
            className="px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white shadow-sm transition-colors"
          >
            Open Critical Queue
          </button>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Total Monitored Volume</span>
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center">
              <DollarSign className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-2 text-2xl font-bold tracking-tight text-slate-900 tabular-nums">
            {formatCurrency(datasetInfo.totalVolume, true)}
          </div>
          <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
            <span>{formatNumber(datasetInfo.totalRows)} transactions</span>
            <span className="font-mono text-slate-700">{formatNumber(datasetInfo.uniqueOriginatorsEst, true)} accounts</span>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Confirmed Fraud Exposure</span>
            <div className="w-8 h-8 rounded-lg bg-red-50 text-red-600 flex items-center justify-center">
              <ShieldAlert className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-2 text-2xl font-bold tracking-tight text-red-600 tabular-nums">
            {formatCurrency(datasetInfo.totalFraudVolume, true)}
          </div>
          <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
            <span>
              <strong className="text-slate-800 tabular-nums">{formatNumber(datasetInfo.totalFraudCount)}</strong> cases ({datasetInfo.fraudRatePct.toFixed(3)}%)
            </span>
            <span className="text-red-600 font-medium">{avgFraudMultiple}x avg ticket</span>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">BankShield Recall / PR-AUC</span>
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <TrendingUp className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-2 text-2xl font-bold tracking-tight text-emerald-700 tabular-nums">
            {modelSnapshot.recallAtDefault.toFixed(1)}%
            <span className="text-sm font-medium text-slate-400 ml-2">
              PR-AUC {modelSnapshot.prAuc.toFixed(3)}
            </span>
          </div>
          <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
            <span>Precision: <strong className="text-slate-800">{modelSnapshot.precisionAtDefault.toFixed(1)}%</strong></span>
            <span>F1: <strong className="text-slate-800">{modelSnapshot.f1AtDefault.toFixed(1)}%</strong></span>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-500">Legacy Rule Blind Spot</span>
            <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center">
              <AlertOctagon className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-2 text-2xl font-bold tracking-tight text-amber-700 tabular-nums">
            {(100 - datasetInfo.legacyRecallPct).toFixed(2)}%
          </div>
          <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
            <span>Missed by <code className="font-mono">isFlaggedFraud</code></span>
            <span className="font-mono text-amber-700">
              {datasetInfo.legacyTruePositives}/{formatNumber(datasetInfo.totalFraudCount)} caught
            </span>
          </div>
        </div>
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Daily Fraud Trend */}
        <div className="xl:col-span-8 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                30-Day Fraud Trend &amp; Exposure Trajectory
              </h3>
              <p className="text-xs text-slate-500">
                Aggregated across all {formatNumber(datasetInfo.totalSteps)} hourly simulation steps
              </p>
            </div>
            <div className="inline-flex rounded-lg bg-slate-100 p-1 border border-slate-200">
              {(
                [
                  { id: 'fraudVolume', label: 'Fraud $' },
                  { id: 'fraudCount', label: 'Fraud Cases' },
                  { id: 'fraudRatePct', label: 'Fraud Rate %' },
                ] as const
              ).map((m) => (
                <button
                  key={m.id}
                  onClick={() => setTrendMetric(m.id)}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium transition-all ${
                    trendMetric === m.id
                      ? 'bg-white text-slate-900 shadow-sm'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>

          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={dailyTrend} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
                <defs>
                  <linearGradient id="fraudAreaGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#dc2626" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#dc2626" stopOpacity={0.01} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis
                  dataKey="day"
                  tickFormatter={(d) => `D${d}`}
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  axisLine={{ stroke: '#e2e8f0' }}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) =>
                    trendMetric === 'fraudVolume'
                      ? formatCurrency(Number(v), true)
                      : trendMetric === 'fraudRatePct'
                        ? `${Number(v).toFixed(1)}%`
                        : String(v)
                  }
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: 'none',
                    borderRadius: '10px',
                    color: '#f8fafc',
                    fontSize: '12px',
                  }}
                  labelFormatter={(day) => `Simulation Day ${day}`}
                  formatter={(value: number) => {
                    if (trendMetric === 'fraudVolume') return [formatCurrency(value), 'Fraud Exposure'];
                    if (trendMetric === 'fraudRatePct') return [`${value.toFixed(3)}%`, 'Fraud Rate'];
                    return [formatNumber(value), 'Fraud Cases'];
                  }}
                />
                <Area
                  type="monotone"
                  dataKey={trendMetric}
                  stroke="#dc2626"
                  strokeWidth={2}
                  fill="url(#fraudAreaGrad)"
                  activeDot={{ r: 5, fill: '#dc2626' }}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Channel Distribution */}
        <div className="xl:col-span-4 bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col">
          <div className="mb-4">
            <h3 className="text-sm font-semibold text-slate-900">Channel Volume vs. Fraud Count</h3>
            <p className="text-xs text-slate-500">
              100% of PaySim fraud is isolated to TRANSFER &amp; CASH_OUT
            </p>
          </div>

          <div className="h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={typeBreakdown} layout="vertical" margin={{ top: 0, right: 16, left: 10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis
                  type="number"
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  tickFormatter={(v) => formatNumber(Number(v))}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  dataKey="type"
                  type="category"
                  width={78}
                  tick={{ fontSize: 11, fill: '#334155', fontWeight: 500 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: 'none',
                    borderRadius: '10px',
                    color: '#f8fafc',
                    fontSize: '12px',
                  }}
                  formatter={(val: number) => [formatNumber(val), 'Fraud Cases']}
                />
                <Bar dataKey="fraudCount" radius={[0, 4, 4, 0]}>
                  {typeBreakdown.map((entry) => (
                    <Cell
                      key={entry.type}
                      fill={entry.fraudCount > 0 ? '#dc2626' : '#cbd5e1'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 pt-3 border-t border-slate-100 space-y-2 flex-1">
            {typeBreakdown.map((t) => (
              <div key={t.type} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span className={`px-1.5 py-0.5 rounded border text-[10px] font-medium ${txTypeStyles(t.type)}`}>
                    {t.type}
                  </span>
                  <span className="text-slate-500 tabular-nums">{t.pctOfTotal.toFixed(1)}% of txns</span>
                </div>
                <div className="font-mono tabular-nums text-right">
                  <span className={t.fraudCount > 0 ? 'text-red-600 font-semibold' : 'text-slate-400'}>
                    {formatNumber(t.fraudCount)} frauds
                  </span>
                  <span className="text-slate-400 ml-1.5">({t.fraudRatePct.toFixed(2)}%)</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Live High-Risk Alert Queue */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Priority High-Risk Alert Queue
            </h3>
            <p className="text-xs text-slate-500">
              Highest-risk held-out PaySim test transactions scored by BankShield GBDT — click any row to inspect model attribution
            </p>
          </div>
          <button
            onClick={() => onNavigateTransactions({ risk_tier: 'CRITICAL' })}
            className="text-xs font-medium text-blue-600 hover:text-blue-700 inline-flex items-center gap-1"
          >
            View all in Explorer <ArrowUpRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <th className="px-4 py-2.5">Transaction</th>
                <th className="px-3 py-2.5">Channel</th>
                <th className="px-3 py-2.5">Originator → Destination</th>
                <th className="px-3 py-2.5 text-right">Amount</th>
                <th className="px-3 py-2.5">Pattern Signature</th>
                <th className="px-3 py-2.5">Risk</th>
                <th className="px-3 py-2.5">Legacy</th>
                <th className="px-4 py-2.5">Triage</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {alerts.map((tx) => {
                const style = riskTierStyles(tx.riskTier);
                return (
                  <tr
                    key={tx.tx_id}
                    onClick={() => onInspectTransaction(tx.tx_id)}
                    className="hover:bg-blue-50/40 cursor-pointer transition-colors"
                  >
                    <td className="px-4 py-2.5 whitespace-nowrap">
                      <div className="font-mono font-semibold text-slate-900">{tx.tx_id}</div>
                      <div className="text-[11px] text-slate-400">{formatStepTime(tx.step)}</div>
                    </td>
                    <td className="px-3 py-2.5 whitespace-nowrap">
                      <span className={`px-2 py-0.5 rounded border text-[11px] font-medium ${txTypeStyles(tx.type)}`}>
                        {tx.type}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 font-mono text-[11px] text-slate-700 whitespace-nowrap">
                      <div>{tx.nameOrig}</div>
                      <div className="text-slate-400">→ {tx.nameDest}</div>
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono tabular-nums font-semibold text-slate-900 whitespace-nowrap">
                      {formatCurrency(tx.amount)}
                    </td>
                    <td className="px-3 py-2.5 text-slate-700 font-medium max-w-[160px] truncate" title={tx.patternTag}>
                      {tx.patternTag}
                    </td>
                    <td className="px-3 py-2.5 whitespace-nowrap">
                      <span className={`px-2 py-0.5 rounded border text-[11px] font-semibold tabular-nums ${style.bg} ${style.text} ${style.border}`}>
                        {tx.riskScore.toFixed(1)}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 whitespace-nowrap">
                      {tx.isFlaggedFraud === 1 ? (
                        <span className="text-emerald-700 font-medium">Flagged</span>
                      ) : (
                        <span className="text-amber-700 font-medium">Missed</span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 whitespace-nowrap">
                      <span className={`px-2 py-0.5 rounded border text-[11px] font-medium ${triageStyles(tx.triageStatus)}`}>
                        {tx.triageStatus}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
