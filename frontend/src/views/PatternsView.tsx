import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Building2, Clock3, Fingerprint, Layers } from 'lucide-react';
import type { OverviewSummary } from '../types';
import { formatCurrency, formatNumber } from '../utils/format';

interface PatternsViewProps {
  overview: OverviewSummary;
  onNavigateTransactions: (preset?: { search?: string; tx_type?: string; min_amount?: string; max_amount?: string }) => void;
}

export function PatternsView({ overview, onNavigateTransactions }: PatternsViewProps) {
  const { patternComparison, amountBuckets, hourlyCycle, bankBreakdown } = overview;

  const signatureComparisonData = [
    {
      signature: 'Origin Drained $0',
      Fraud: patternComparison.fraudZeroOrigAfterPct,
      Legitimate: patternComparison.legitZeroOrigAfterPct,
    },
    {
      signature: 'Exact Full Drain',
      Fraud: patternComparison.fraudExactDrainPct,
      Legitimate: patternComparison.legitExactDrainPct,
    },
    {
      signature: 'Dest Unchanged',
      Fraud: patternComparison.fraudDestUnchangedPct,
      Legitimate: patternComparison.legitDestUnchangedPct,
    },
    {
      signature: 'Zero-History Dest',
      Fraud: patternComparison.fraudZeroDestBeforePct,
      Legitimate: patternComparison.legitZeroDestBeforePct,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">PaySim Fraud Pattern Intelligence</h2>
          <p className="text-xs text-slate-500">
            Structural anomalies, threshold evasion bands, diurnal attack cycles, and multi-bank exposure across 6.36M transactions
          </p>
        </div>
      </div>

      {/* Behavioral Signatures: Fraud vs Legitimate */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-7 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-1">
            <Fingerprint className="w-4 h-4 text-blue-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Behavioral Fingerprints: Confirmed Fraud vs. Legitimate Baseline
            </h3>
          </div>
          <p className="text-xs text-slate-500 mb-4">
            Percentage of transactions exhibiting each ledger signature — explains why ML separates PaySim fraud with high precision
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={signatureComparisonData} margin={{ top: 10, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis
                  dataKey="signature"
                  interval={0}
                  tick={{ fontSize: 11, fill: '#334155' }}
                  axisLine={{ stroke: '#e2e8f0' }}
                  tickLine={false}
                />
                <YAxis
                  domain={[0, 100]}
                  tickFormatter={(v) => `${v}%`}
                  tick={{ fontSize: 11, fill: '#64748b' }}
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
                  formatter={(val: number) => [`${val.toFixed(2)}%`]}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="Fraud" name="Confirmed Fraud (%)" fill="#dc2626" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Legitimate" name="Legitimate Baseline (%)" fill="#94a3b8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Amount Band & Legacy Rule Evasion */}
        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col">
          <div className="flex items-center gap-2 mb-1">
            <Layers className="w-4 h-4 text-amber-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Amount Distribution &amp; Threshold Evasion
            </h3>
          </div>
          <p className="text-xs text-slate-500 mb-4">
            Fraud concentration by ticket size vs. legacy <code className="font-mono">&gt;$200K</code> flag coverage
          </p>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={amountBuckets} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="bucket" tick={{ fontSize: 10, fill: '#475569' }} axisLine={{ stroke: '#e2e8f0' }} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: 'none',
                    borderRadius: '10px',
                    color: '#f8fafc',
                    fontSize: '12px',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="fraudCount" name="Actual Frauds" fill="#dc2626" radius={[4, 4, 0, 0]} />
                <Bar dataKey="legacyFlagged" name="Legacy Flagged" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 pt-3 border-t border-slate-100 space-y-1.5">
            {amountBuckets.map((b) => (
              <div key={b.bucket} className="flex items-center justify-between text-xs">
                <span className="font-medium text-slate-700">{b.bucket}</span>
                <div className="font-mono tabular-nums text-slate-600">
                  <span className="text-red-600 font-semibold">{formatNumber(b.fraudCount)}</span> frauds ·{' '}
                  <span>{formatCurrency(b.fraudVolume, true)}</span>
                  <span className="text-slate-400 ml-1.5">({b.fraudRatePct.toFixed(2)}%)</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Diurnal Cycle & Multi-Bank Exposure */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-7 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-1">
            <Clock3 className="w-4 h-4 text-indigo-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              24-Hour Diurnal Cycle: Transaction Volume vs. Fraud Rate
            </h3>
          </div>
          <p className="text-xs text-slate-500 mb-4">
            Legitimate retail traffic drops sharply overnight (00:00–07:00), while automated fraud drains continue — spiking fraud rate
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={hourlyCycle} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis
                  dataKey="hour"
                  tickFormatter={(h) => `${String(h).padStart(2, '0')}h`}
                  tick={{ fontSize: 10, fill: '#64748b' }}
                  axisLine={{ stroke: '#e2e8f0' }}
                  tickLine={false}
                />
                <YAxis
                  yAxisId="left"
                  tick={{ fontSize: 10, fill: '#64748b' }}
                  tickFormatter={(v) => formatNumber(Number(v), true)}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  tick={{ fontSize: 10, fill: '#dc2626' }}
                  tickFormatter={(v) => `${Number(v).toFixed(1)}%`}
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
                  labelFormatter={(h) => `Hour ${String(h).padStart(2, '0')}:00`}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar yAxisId="left" dataKey="totalCount" name="Total Txns" fill="#cbd5e1" radius={[3, 3, 0, 0]} />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="fraudRatePct"
                  name="Fraud Rate %"
                  stroke="#dc2626"
                  strokeWidth={2.5}
                  dot={{ r: 2.5 }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Multi-Bank Federated Breakdown */}
        <div className="xl:col-span-5 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-1">
            <Building2 className="w-4 h-4 text-blue-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Multi-Bank Fraud Exposure (Federated Partitions)
            </h3>
          </div>
          <p className="text-xs text-slate-500 mb-4">
            Fraud volume and incident rates across the PaySim partner bank partitions
          </p>
          <div className="space-y-3">
            {bankBreakdown.map((b) => (
              <div key={b.bankId} className="p-3 rounded-lg border border-slate-200 bg-slate-50/70">
                <div className="flex items-center justify-between">
                  <div className="text-xs font-semibold text-slate-900">{b.bankName}</div>
                  <span className="font-mono text-xs font-semibold text-red-600 tabular-nums">
                    {formatCurrency(b.fraudVolume, true)} exposed
                  </span>
                </div>
                <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500 tabular-nums">
                  <span>{formatNumber(b.count)} total txns ({formatCurrency(b.totalVolume, true)})</span>
                  <span>
                    <strong className="text-slate-800">{formatNumber(b.fraudCount)}</strong> frauds ({b.fraudRatePct.toFixed(3)}%)
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Top Targeted Destination Accounts */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">
            Top Repeat Mule / Targeted Destination Accounts
          </h3>
          <p className="text-xs text-slate-500">
            Recipient accounts receiving multiple confirmed fraudulent PaySim transfers/cash-outs — click an account to search in Explorer
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <th className="px-5 py-3">Destination Account</th>
                <th className="px-4 py-3 text-right">Fraud Hits</th>
                <th className="px-4 py-3 text-right">Total Network Hits</th>
                <th className="px-4 py-3 text-right">Fraud Volume Received</th>
                <th className="px-5 py-3">Observed Channels</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {patternComparison.topTargetedDestinations.map((dest) => (
                <tr
                  key={dest.nameDest}
                  onClick={() => onNavigateTransactions({ search: dest.nameDest })}
                  className="hover:bg-blue-50/40 cursor-pointer transition-colors"
                >
                  <td className="px-5 py-3 font-mono font-semibold text-blue-700">{dest.nameDest}</td>
                  <td className="px-4 py-3 text-right font-mono tabular-nums font-semibold text-red-600">
                    {dest.fraudHits}
                  </td>
                  <td className="px-4 py-3 text-right font-mono tabular-nums text-slate-600">
                    {dest.totalHits}
                  </td>
                  <td className="px-4 py-3 text-right font-mono tabular-nums font-semibold text-slate-900">
                    {formatCurrency(dest.fraudVolume)}
                  </td>
                  <td className="px-5 py-3 text-slate-600 font-mono text-[11px]">{dest.types}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
