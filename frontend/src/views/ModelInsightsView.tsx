import { useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { SlidersHorizontal } from 'lucide-react';
import type { ModelInsightsData } from '../types';
import { formatCurrency, formatNumber } from '../utils/format';

interface ModelInsightsViewProps {
  insights: ModelInsightsData;
}

export function ModelInsightsView({ insights }: ModelInsightsViewProps) {
  const [selectedIdx, setSelectedIdx] = useState(() => {
    const idx = insights.thresholdTable.findIndex((r) => Math.abs(r.threshold - 0.5) < 0.01);
    return idx >= 0 ? idx : Math.floor(insights.thresholdTable.length / 2);
  });

  const activeThr = insights.thresholdTable[selectedIdx] || insights.thresholdTable[0];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">
          Model Performance, Calibration &amp; Explainability
        </h2>
        <p className="text-xs text-slate-500">
          Evaluated out-of-sample on {formatNumber(insights.testSamples)} held-out PaySim test transactions (
          {formatNumber(insights.testFraudCount)} confirmed frauds)
        </p>
      </div>

      {/* Benchmark Comparison Strip */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border-2 border-blue-600/30 p-5 shadow-sm min-w-0">
          <div className="text-xs font-semibold text-blue-700 uppercase tracking-wide truncate" title={insights.modelName}>
            {insights.modelName}
          </div>
          <div className="mt-3 grid grid-cols-2 gap-4">
            <div className="min-w-0">
              <div className="text-[11px] text-slate-500 whitespace-nowrap">ROC-AUC</div>
              <div className="text-xl xl:text-2xl font-bold font-mono tabular-nums text-slate-900 mt-0.5">
                {insights.metrics.rocAuc.toFixed(4)}
              </div>
            </div>
            <div className="min-w-0">
              <div className="text-[11px] text-slate-500 whitespace-nowrap">PR-AUC</div>
              <div className="text-xl xl:text-2xl font-bold font-mono tabular-nums text-emerald-700 mt-0.5">
                {insights.metrics.prAuc.toFixed(4)}
              </div>
            </div>
          </div>
          <div className="mt-2.5 text-[11px] text-slate-500 font-mono">
            Brier Calibration Loss: {insights.metrics.brierScore.toFixed(6)}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm min-w-0">
          <div className="text-xs font-semibold text-slate-600 uppercase tracking-wide truncate" title={insights.baselineName}>
            Random Forest / Logistic
          </div>
          <div className="mt-3 grid grid-cols-2 gap-4">
            <div className="min-w-0">
              <div className="text-[11px] text-slate-500 whitespace-nowrap">RF ROC-AUC</div>
              <div className="text-xl xl:text-2xl font-bold font-mono tabular-nums text-slate-800 mt-0.5">
                {(insights.metrics.rfRocAuc ?? insights.metrics.baselineRocAuc).toFixed(4)}
              </div>
            </div>
            <div className="min-w-0">
              <div className="text-[11px] text-slate-500 whitespace-nowrap">RF PR-AUC</div>
              <div className="text-xl xl:text-2xl font-bold font-mono tabular-nums text-slate-800 mt-0.5">
                {(insights.metrics.rfPrAuc ?? insights.metrics.baselinePrAuc).toFixed(4)}
              </div>
            </div>
          </div>
          <div className="mt-2.5 text-[11px] text-slate-500">
            Logistic Baseline PR-AUC: {insights.metrics.baselinePrAuc.toFixed(4)}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm min-w-0">
          <div className="text-xs font-semibold text-amber-700 uppercase tracking-wide truncate">
            Legacy PaySim Rule (&gt;$200K)
          </div>
          <div className="mt-3 grid grid-cols-2 gap-4">
            <div className="min-w-0">
              <div className="text-[11px] text-slate-500 whitespace-nowrap">Test Recall</div>
              <div className="text-xl xl:text-2xl font-bold font-mono tabular-nums text-amber-700 mt-0.5">
                {insights.metrics.legacyRuleRecall.toFixed(2)}%
              </div>
            </div>
            <div className="min-w-0">
              <div className="text-[11px] text-slate-500 whitespace-nowrap">Test Precision</div>
              <div className="text-xl xl:text-2xl font-bold font-mono tabular-nums text-slate-800 mt-0.5">
                {insights.metrics.legacyRulePrecision.toFixed(1)}%
              </div>
            </div>
          </div>
          <div className="mt-2.5 text-[11px] text-slate-500">
            Static threshold misses CASH_OUT and sub-$200K transfers
          </div>
        </div>
      </div>

      {/* Full Multi-Model Evaluation Matrix */}
      {insights.modelComparison && insights.modelComparison.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200">
            <h3 className="text-sm font-semibold text-slate-900">
              Multi-Model Fraud Evaluation Matrix (Threshold 0.50)
            </h3>
            <p className="text-xs text-slate-500">
              Out-of-sample comparison across XGBoost, Random Forest, Logistic Regression, and Legacy PaySim Rule
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  <th className="px-5 py-2.5">Model</th>
                  <th className="px-4 py-2.5">Role</th>
                  <th className="px-4 py-2.5 text-right">Precision</th>
                  <th className="px-4 py-2.5 text-right">Recall</th>
                  <th className="px-4 py-2.5 text-right">F1-Score</th>
                  <th className="px-4 py-2.5 text-right">PR-AUC</th>
                  <th className="px-5 py-2.5 text-right">ROC-AUC</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {insights.modelComparison.map((m) => (
                  <tr key={m.name} className={m.role === 'Champion' ? 'bg-blue-50/40' : ''}>
                    <td className="px-5 py-2.5 font-semibold text-slate-900">{m.name}</td>
                    <td className="px-4 py-2.5">
                      <span
                        className={`px-2 py-0.5 rounded border text-[11px] font-medium ${
                          m.role === 'Champion'
                            ? 'bg-blue-100 text-blue-800 border-blue-200'
                            : m.role === 'Static Rule'
                              ? 'bg-amber-50 text-amber-700 border-amber-200'
                              : 'bg-slate-100 text-slate-700 border-slate-200'
                        }`}
                      >
                        {m.role}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono tabular-nums">{m.precision.toFixed(2)}%</td>
                    <td className="px-4 py-2.5 text-right font-mono tabular-nums">{m.recall.toFixed(2)}%</td>
                    <td className="px-4 py-2.5 text-right font-mono tabular-nums font-semibold">{m.f1.toFixed(2)}%</td>
                    <td className="px-4 py-2.5 text-right font-mono tabular-nums text-emerald-700 font-semibold">
                      {m.prAuc.toFixed(5)}
                    </td>
                    <td className="px-5 py-2.5 text-right font-mono tabular-nums">{m.rocAuc.toFixed(5)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Interactive Threshold Simulator & Confusion Matrix */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-5">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <SlidersHorizontal className="w-4 h-4 text-blue-600" />
              <h3 className="text-sm font-semibold text-slate-900">
                Interactive Decision Threshold &amp; Confusion Matrix Simulator
              </h3>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Tune the risk probability cutoff to balance fraud prevention vs. customer friction and analyst alert volume
            </p>
          </div>
          <div className="flex items-center gap-4 bg-slate-50 px-4 py-2.5 rounded-xl border border-slate-200">
            <span className="text-xs font-medium text-slate-600">Threshold:</span>
            <input
              type="range"
              min={0}
              max={insights.thresholdTable.length - 1}
              value={selectedIdx}
              onChange={(e) => setSelectedIdx(Number(e.target.value))}
              className="w-44 accent-blue-600"
            />
            <span className="font-mono text-sm font-bold text-blue-700 tabular-nums w-12 text-right">
              {activeThr.threshold.toFixed(2)}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3">
          <div className="p-3.5 rounded-lg bg-emerald-50 border border-emerald-200">
            <div className="text-[11px] font-medium text-emerald-700">True Positives (Caught)</div>
            <div className="text-xl font-bold font-mono tabular-nums text-emerald-900 mt-1">
              {formatNumber(activeThr.tp)}
            </div>
          </div>
          <div className="p-3.5 rounded-lg bg-amber-50 border border-amber-200">
            <div className="text-[11px] font-medium text-amber-700">False Positives (Friction)</div>
            <div className="text-xl font-bold font-mono tabular-nums text-amber-900 mt-1">
              {formatNumber(activeThr.fp)}
            </div>
          </div>
          <div className="p-3.5 rounded-lg bg-red-50 border border-red-200">
            <div className="text-[11px] font-medium text-red-700">False Negatives (Missed)</div>
            <div className="text-xl font-bold font-mono tabular-nums text-red-900 mt-1">
              {formatNumber(activeThr.fn)}
            </div>
          </div>
          <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
            <div className="text-[11px] font-medium text-slate-600">Precision / Recall</div>
            <div className="text-base font-bold font-mono tabular-nums text-slate-900 mt-1.5">
              {activeThr.precision.toFixed(1)}% / {activeThr.recall.toFixed(1)}%
            </div>
          </div>
          <div className="p-3.5 rounded-lg bg-blue-50 border border-blue-200">
            <div className="text-[11px] font-medium text-blue-700">Fraud $ Prevented</div>
            <div className="text-lg font-bold font-mono tabular-nums text-blue-900 mt-1">
              {formatCurrency(activeThr.preventedFraudVolume, true)}
            </div>
          </div>
          <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
            <div className="text-[11px] font-medium text-slate-600">Alert Rate / F1</div>
            <div className="text-base font-bold font-mono tabular-nums text-slate-900 mt-1.5">
              {activeThr.alertRatePct.toFixed(3)}% · {activeThr.f1.toFixed(1)}%
            </div>
          </div>
        </div>
      </div>

      {/* Global Feature Importance & Curves */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-6 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">
            Global Feature Importance (Permutation PR-AUC Drop)
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Relative contribution of engineered PaySim signals to out-of-sample fraud ranking
          </p>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={insights.featureImportance.slice(0, 10)}
                layout="vertical"
                margin={{ top: 4, right: 16, left: 10, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis
                  type="number"
                  tickFormatter={(v) => `${v}%`}
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  dataKey="label"
                  type="category"
                  width={195}
                  tick={{ fontSize: 11, fill: '#334155' }}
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
                  formatter={(val: number) => [`${val.toFixed(2)}%`, 'Normalized Importance']}
                />
                <Bar dataKey="importance" fill="#2563eb" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Precision-Recall & ROC Curves */}
        <div className="xl:col-span-6 grid grid-cols-1 gap-5">
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900">
              Precision-Recall Curve (Imbalanced Fraud Detection Benchmark)
            </h3>
            <p className="text-xs text-slate-500 mb-3">
              Shows precision sustained across recall levels at 0.13% natural fraud prevalence
            </p>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={insights.prCurve} margin={{ top: 6, right: 12, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis
                    dataKey="recall"
                    tickFormatter={(v) => `${(Number(v) * 100).toFixed(0)}%`}
                    tick={{ fontSize: 10, fill: '#64748b' }}
                  />
                  <YAxis
                    domain={[0, 1]}
                    tickFormatter={(v) => `${(Number(v) * 100).toFixed(0)}%`}
                    tick={{ fontSize: 10, fill: '#64748b' }}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      border: 'none',
                      borderRadius: '10px',
                      color: '#f8fafc',
                      fontSize: '12px',
                    }}
                    labelFormatter={(r) => `Recall: ${(Number(r) * 100).toFixed(1)}%`}
                    formatter={(v: number) => [`${(v * 100).toFixed(2)}%`]}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line
                    type="monotone"
                    dataKey="precision"
                    name="XGBoost"
                    stroke="#2563eb"
                    strokeWidth={2.5}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="rfPrecision"
                    name="Random Forest"
                    stroke="#059669"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="baselinePrecision"
                    name="Logistic Regression"
                    stroke="#94a3b8"
                    strokeWidth={2}
                    strokeDasharray="4 4"
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900">ROC Curve (TPR vs. FPR)</h3>
            <div className="h-44 mt-2">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={insights.rocCurve} margin={{ top: 6, right: 12, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis
                    dataKey="fpr"
                    tickFormatter={(v) => Number(v).toFixed(2)}
                    tick={{ fontSize: 10, fill: '#64748b' }}
                  />
                  <YAxis domain={[0, 1]} tick={{ fontSize: 10, fill: '#64748b' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      border: 'none',
                      borderRadius: '10px',
                      color: '#f8fafc',
                      fontSize: '12px',
                    }}
                    labelFormatter={(fpr) => `False Positive Rate: ${(Number(fpr) * 100).toFixed(3)}%`}
                    formatter={(v: number) => [`${(v * 100).toFixed(2)}%`]}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line type="monotone" dataKey="tpr" name="XGBoost" stroke="#2563eb" strokeWidth={2.5} dot={false} />
                  <Line type="monotone" dataKey="rfTpr" name="Random Forest" stroke="#059669" strokeWidth={2} dot={false} />
                  <Line
                    type="monotone"
                    dataKey="baselineTpr"
                    name="Logistic Regression"
                    stroke="#94a3b8"
                    strokeWidth={2}
                    strokeDasharray="4 4"
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
