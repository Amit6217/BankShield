import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Ban,
  CheckCircle2,
  Clock,
  ShieldAlert,
  X,
} from 'lucide-react';
import { fetchTransactionDetail, updateTransactionTriage } from '../api/client';
import type { TransactionRecord, TriageStatus } from '../types';
import {
  formatCurrency,
  formatStepTime,
  riskTierStyles,
  triageStyles,
  txTypeStyles,
} from '../utils/format';

interface TransactionDrawerProps {
  txId: string | null;
  onClose: () => void;
  onTriageUpdated: (updated: TransactionRecord) => void;
}

export function TransactionDrawer({ txId, onClose, onTriageUpdated }: TransactionDrawerProps) {
  const [detail, setDetail] = useState<(TransactionRecord & { analystSummary?: string }) | null>(null);
  const [loading, setLoading] = useState(false);
  const [savingTriage, setSavingTriage] = useState(false);

  useEffect(() => {
    if (!txId) {
      setDetail(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    fetchTransactionDetail(txId)
      .then((res) => {
        if (!cancelled) setDetail(res);
      })
      .catch(() => {
        if (!cancelled) setDetail(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [txId]);

  if (!txId) return null;

  const handleTriage = async (status: TriageStatus) => {
    if (!detail) return;
    setSavingTriage(true);
    try {
      const updated = await updateTransactionTriage(detail.tx_id, status);
      setDetail((prev) => (prev ? { ...prev, triageStatus: updated.triageStatus } : prev));
      onTriageUpdated(updated);
    } finally {
      setSavingTriage(false);
    }
  };

  const tierStyle = detail ? riskTierStyles(detail.riskTier) : riskTierStyles('LOW');
  const maxAbsContrib = detail?.topDrivers
    ? Math.max(...detail.topDrivers.map((d) => Math.abs(d.contribution)), 1)
    : 1;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/40 backdrop-blur-[1px]">
      <div className="w-full max-w-2xl bg-white h-full shadow-2xl border-l border-slate-200 flex flex-col overflow-hidden">
        {/* Top Bar */}
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between bg-slate-50">
          <div>
            <div className="flex items-center gap-2.5">
              <span className="font-mono text-sm font-semibold text-slate-900">{txId}</span>
              {detail && (
                <>
                  <span className={`text-xs font-medium px-2 py-0.5 rounded border ${txTypeStyles(detail.type)}`}>
                    {detail.type}
                  </span>
                  <span className={`text-xs font-semibold px-2 py-0.5 rounded border ${tierStyle.bg} ${tierStyle.text} ${tierStyle.border}`}>
                    {detail.riskTier} RISK
                  </span>
                </>
              )}
            </div>
            {detail && (
              <div className="text-xs text-slate-500 mt-1 flex items-center gap-3">
                <span className="flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5" /> {formatStepTime(detail.step)} (Step {detail.step})
                </span>
                <span>·</span>
                <span>Bank Partition #{detail.bankId}</span>
                <span>·</span>
                <span className={`px-1.5 py-0.5 rounded border text-[11px] font-medium ${triageStyles(detail.triageStatus)}`}>
                  {detail.triageStatus}
                </span>
              </div>
            )}
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-200/70 transition-colors"
            aria-label="Close transaction inspection"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {loading || !detail ? (
            <div className="py-16 text-center text-sm text-slate-500">
              Running model feature attribution and ledger audit...
            </div>
          ) : (
            <>
              {/* Score & Verdict Hero */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70">
                  <div className="text-xs font-medium text-slate-500">BankShield Risk Score</div>
                  <div className="mt-1 flex items-baseline gap-2">
                    <span className={`text-3xl font-bold tabular-nums ${tierStyle.text}`}>
                      {detail.riskScore.toFixed(1)}
                    </span>
                    <span className="text-xs text-slate-400">/ 100</span>
                  </div>
                  <div className="mt-2 h-1.5 w-full bg-slate-200 rounded-full overflow-hidden">
                    <div
                      className={`h-full ${tierStyle.bar}`}
                      style={{ width: `${Math.min(100, Math.max(2, detail.riskScore))}%` }}
                    />
                  </div>
                </div>

                <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70">
                  <div className="text-xs font-medium text-slate-500">PaySim Ground Truth</div>
                  <div className="mt-1.5 flex items-center gap-2">
                    {detail.isFraud === 1 ? (
                      <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-red-700">
                        <ShieldAlert className="w-4 h-4" /> Confirmed Fraud
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-emerald-700">
                        <CheckCircle2 className="w-4 h-4" /> Legitimate
                      </span>
                    )}
                  </div>
                  <div className="mt-2 text-xs text-slate-500">
                    Legacy Rule:{' '}
                    <span className="font-medium text-slate-700">
                      {detail.isFlaggedFraud === 1 ? 'Flagged (>200K Transfer)' : 'Not Flagged (Missed)'}
                    </span>
                  </div>
                </div>

                <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70">
                  <div className="text-xs font-medium text-slate-500">Detected Pattern</div>
                  <div className="mt-1.5 text-sm font-semibold text-slate-900">{detail.patternTag}</div>
                  <div className="mt-2 text-xs text-slate-500 font-mono tabular-nums">
                    Amount: {formatCurrency(detail.amount)}
                  </div>
                </div>
              </div>

              {/* Analyst Summary */}
              {detail.analystSummary && (
                <div className={`p-4 rounded-xl border ${tierStyle.bg} ${tierStyle.border}`}>
                  <div className={`text-xs font-semibold uppercase tracking-wide ${tierStyle.text}`}>
                    Automated Risk Assessment
                  </div>
                  <p className="mt-1 text-sm text-slate-800 leading-relaxed">{detail.analystSummary}</p>
                </div>
              )}

              {/* Account Flow & Balance Reconciliation */}
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">
                  Account Flow &amp; Balance Reconciliation
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-11 gap-3 items-center">
                  {/* Originator */}
                  <div className="md:col-span-5 p-4 rounded-xl border border-slate-200 bg-white">
                    <div className="text-[11px] font-medium text-slate-400 uppercase">Originator</div>
                    <div className="font-mono text-sm font-semibold text-slate-900 mt-0.5">{detail.nameOrig}</div>
                    <div className="mt-3 space-y-1.5 text-xs">
                      <div className="flex justify-between">
                        <span className="text-slate-500">Old Balance</span>
                        <span className="font-mono tabular-nums text-slate-800">{formatCurrency(detail.oldbalanceOrg)}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-500">New Balance</span>
                        <span className="font-mono tabular-nums text-slate-800">{formatCurrency(detail.newbalanceOrig)}</span>
                      </div>
                      <div className="pt-1.5 border-t border-slate-100 flex justify-between">
                        <span className="text-slate-500">Ledger Discrepancy</span>
                        <span
                          className={`font-mono tabular-nums font-medium ${
                            Math.abs(detail.origBalanceError) > 1 ? 'text-amber-700' : 'text-emerald-700'
                          }`}
                        >
                          {formatCurrency(detail.origBalanceError)}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Transfer Arrow */}
                  <div className="md:col-span-1 flex flex-col items-center justify-center py-1">
                    <div className="w-8 h-8 rounded-full bg-blue-50 border border-blue-200 flex items-center justify-center text-blue-600">
                      <ArrowRight className="w-4 h-4" />
                    </div>
                  </div>

                  {/* Destination */}
                  <div className="md:col-span-5 p-4 rounded-xl border border-slate-200 bg-white">
                    <div className="text-[11px] font-medium text-slate-400 uppercase">Destination</div>
                    <div className="font-mono text-sm font-semibold text-slate-900 mt-0.5">{detail.nameDest}</div>
                    <div className="mt-3 space-y-1.5 text-xs">
                      <div className="flex justify-between">
                        <span className="text-slate-500">Old Balance</span>
                        <span className="font-mono tabular-nums text-slate-800">{formatCurrency(detail.oldbalanceDest)}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-500">New Balance</span>
                        <span className="font-mono tabular-nums text-slate-800">{formatCurrency(detail.newbalanceDest)}</span>
                      </div>
                      <div className="pt-1.5 border-t border-slate-100 flex justify-between">
                        <span className="text-slate-500">Ledger Discrepancy</span>
                        <span
                          className={`font-mono tabular-nums font-medium ${
                            Math.abs(detail.destBalanceError) > 1 ? 'text-red-700' : 'text-emerald-700'
                          }`}
                        >
                          {formatCurrency(detail.destBalanceError)}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Local Feature Attribution */}
              <div>
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Model Prediction Drivers (Local Attribution)
                  </h3>
                  <span className="text-[11px] text-slate-400">
                    Masked-baseline risk delta (percentage points)
                  </span>
                </div>
                <div className="border border-slate-200 rounded-xl divide-y divide-slate-100 bg-white">
                  {detail.topDrivers?.slice(0, 9).map((d) => {
                    const widthPct = Math.min(100, (Math.abs(d.contribution) / maxAbsContrib) * 100);
                    const isRisk = d.direction === 'risk';
                    return (
                      <div key={d.feature} className="p-3.5">
                        <div className="flex items-center justify-between gap-3">
                          <div className="min-w-0">
                            <div className="text-xs font-semibold text-slate-800">{d.label}</div>
                            <div className="text-[11px] text-slate-500 truncate">{d.explanation}</div>
                          </div>
                          <div className="flex items-center gap-3 shrink-0">
                            <span className="font-mono text-xs text-slate-600 bg-slate-100 px-2 py-0.5 rounded">
                              {String(d.value)}
                            </span>
                            <span
                              className={`font-mono tabular-nums text-xs font-semibold w-16 text-right ${
                                isRisk ? 'text-red-600' : 'text-emerald-600'
                              }`}
                            >
                              {d.contribution >= 0 ? '+' : ''}
                              {d.contribution.toFixed(2)}
                            </span>
                          </div>
                        </div>
                        <div className="mt-2 h-1.5 w-full bg-slate-100 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${isRisk ? 'bg-red-500' : 'bg-emerald-500'}`}
                            style={{ width: `${Math.max(4, widthPct)}%` }}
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

        {/* Analyst Triage Actions Footer */}
        {detail && (
          <div className="px-6 py-4 border-t border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-3">
            <div className="text-xs text-slate-500">
              Analyst Decision Workflow
            </div>
            <div className="flex items-center gap-2">
              <button
                disabled={savingTriage}
                onClick={() => handleTriage('APPROVED')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-emerald-300 text-emerald-700 hover:bg-emerald-50 disabled:opacity-50"
              >
                <CheckCircle2 className="w-3.5 h-3.5" /> Approve Safe
              </button>
              <button
                disabled={savingTriage}
                onClick={() => handleTriage('ESCALATED')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-amber-300 text-amber-700 hover:bg-amber-50 disabled:opacity-50"
              >
                <AlertTriangle className="w-3.5 h-3.5" /> Escalate SAR
              </button>
              <button
                disabled={savingTriage}
                onClick={() => handleTriage('BLOCKED')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-red-600 text-white hover:bg-red-700 disabled:opacity-50"
              >
                <Ban className="w-3.5 h-3.5" /> Block &amp; Freeze
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
