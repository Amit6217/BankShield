import { useEffect, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Filter,
  RotateCcw,
  Search,
  ShieldAlert,
} from 'lucide-react';
import { fetchTransactions, type TransactionQueryParams } from '../api/client';
import type { TransactionRecord } from '../types';
import {
  formatCurrency,
  formatNumber,
  formatStepTime,
  riskTierStyles,
  triageStyles,
  txTypeStyles,
} from '../utils/format';

interface TransactionsViewProps {
  initialPreset?: {
    search?: string;
    tx_type?: string;
    risk_tier?: string;
    ground_truth?: string;
  } | null;
  refreshSignal: number;
  onInspectTransaction: (txId: string) => void;
}

const DEFAULT_FILTERS: TransactionQueryParams = {
  search: '',
  tx_type: 'ALL',
  risk_tier: 'ALL',
  ground_truth: 'ALL',
  bank_id: 'ALL',
  triage_status: 'ALL',
  min_amount: '',
  max_amount: '',
  sort_by: 'riskScore',
  sort_dir: 'desc',
  page: 1,
  page_size: 25,
};

export function TransactionsView({
  initialPreset,
  refreshSignal,
  onInspectTransaction,
}: TransactionsViewProps) {
  const [filters, setFilters] = useState<TransactionQueryParams>({
    ...DEFAULT_FILTERS,
    ...(initialPreset || {}),
  });
  const [searchInput, setSearchInput] = useState(initialPreset?.search || '');
  const [items, setItems] = useState<TransactionRecord[]>([]);
  const [pagination, setPagination] = useState({ page: 1, pageSize: 25, totalCount: 0, totalPages: 1 });
  const [sliceSummary, setSliceSummary] = useState({
    totalCount: 0,
    totalVolume: 0,
    avgRiskScore: 0,
    fraudCount: 0,
    highRiskCount: 0,
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (initialPreset) {
      setFilters({ ...DEFAULT_FILTERS, ...initialPreset, page: 1 });
      setSearchInput(initialPreset.search || '');
    }
  }, [initialPreset]);

  useEffect(() => {
    const timer = setTimeout(() => {
      setFilters((prev) => ({ ...prev, search: searchInput, page: 1 }));
    }, 250);
    return () => clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    fetchTransactions(filters)
      .then((res) => {
        if (!cancelled) {
          setItems(res.items);
          setPagination(res.pagination);
          setSliceSummary(res.sliceSummary);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [filters, refreshSignal]);

  const updateFilter = (patch: Partial<TransactionQueryParams>) => {
    setFilters((prev) => ({ ...prev, ...patch, page: 1 }));
  };

  const resetFilters = () => {
    setSearchInput('');
    setFilters(DEFAULT_FILTERS);
  };

  return (
    <div className="space-y-5">
      {/* Filter Panel */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div className="relative flex-1 max-w-md">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search Tx ID, Originator (C...), Destination, or Pattern..."
              className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex items-center gap-1 text-xs text-slate-500 mr-1">
              <Filter className="w-3.5 h-3.5" /> Channel:
            </div>
            {['ALL', 'TRANSFER', 'CASH_OUT', 'PAYMENT', 'CASH_IN', 'DEBIT'].map((t) => (
              <button
                key={t}
                onClick={() => updateFilter({ tx_type: t })}
                className={`px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                  filters.tx_type === t
                    ? 'bg-navy-900 text-white border-navy-900'
                    : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                }`}
              >
                {t}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-7 gap-3 pt-2 border-t border-slate-100">
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Risk Tier</label>
            <select
              value={filters.risk_tier}
              onChange={(e) => updateFilter({ risk_tier: e.target.value })}
              className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
            >
              <option value="ALL">All Tiers</option>
              <option value="CRITICAL">Critical (85+)</option>
              <option value="HIGH">High (60–85)</option>
              <option value="MEDIUM">Medium (30–60)</option>
              <option value="LOW">Low (&lt;30)</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Ground Truth</label>
            <select
              value={filters.ground_truth}
              onChange={(e) => updateFilter({ ground_truth: e.target.value })}
              className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
            >
              <option value="ALL">All Outcomes</option>
              <option value="FRAUD">Confirmed Fraud</option>
              <option value="MISSED_LEGACY">Missed by Legacy Rule</option>
              <option value="FLAGGED">Flagged by Legacy Rule</option>
              <option value="LEGIT">Legitimate Only</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Bank Partition</label>
            <select
              value={filters.bank_id}
              onChange={(e) => updateFilter({ bank_id: e.target.value })}
              className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
            >
              <option value="ALL">All Banks</option>
              <option value="0">Bank 0 (Alpha)</option>
              <option value="1">Bank 1 (Meridian)</option>
              <option value="2">Bank 2 (Crest)</option>
              <option value="3">Bank 3 (Horizon)</option>
              <option value="4">Bank 4 (Summit)</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Triage Status</label>
            <select
              value={filters.triage_status}
              onChange={(e) => updateFilter({ triage_status: e.target.value })}
              className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
            >
              <option value="ALL">All Statuses</option>
              <option value="UNREVIEWED">Unreviewed</option>
              <option value="ESCALATED">Escalated SAR</option>
              <option value="BLOCKED">Blocked</option>
              <option value="APPROVED">Approved Safe</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Min Amount ($)</label>
            <input
              type="number"
              min="0"
              value={filters.min_amount}
              onChange={(e) => updateFilter({ min_amount: e.target.value })}
              placeholder="e.g. 50000"
              className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-300"
            />
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Sort Order</label>
            <select
              value={`${filters.sort_by}:${filters.sort_dir}`}
              onChange={(e) => {
                const [sort_by, sort_dir] = e.target.value.split(':');
                updateFilter({ sort_by, sort_dir });
              }}
              className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
            >
              <option value="riskScore:desc">Risk Score (High → Low)</option>
              <option value="amount:desc">Amount (High → Low)</option>
              <option value="destBalanceError:desc">Ledger Anomaly (High → Low)</option>
              <option value="step:desc">Latest Step</option>
              <option value="step:asc">Earliest Step</option>
            </select>
          </div>

          <div className="flex items-end">
            <button
              onClick={resetFilters}
              className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Reset
            </button>
          </div>
        </div>
      </div>

      {/* Slice Summary Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-white rounded-xl border border-slate-200 px-4 py-3">
          <div className="text-[11px] text-slate-500">Matching Records</div>
          <div className="text-base font-bold font-mono tabular-nums text-slate-900 mt-0.5">
            {formatNumber(sliceSummary.totalCount)}
          </div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 px-4 py-3">
          <div className="text-[11px] text-slate-500">Slice Volume</div>
          <div className="text-base font-bold font-mono tabular-nums text-slate-900 mt-0.5">
            {formatCurrency(sliceSummary.totalVolume, true)}
          </div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 px-4 py-3">
          <div className="text-[11px] text-slate-500">Mean Risk Score</div>
          <div className="text-base font-bold font-mono tabular-nums text-blue-700 mt-0.5">
            {sliceSummary.avgRiskScore.toFixed(1)} / 100
          </div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 px-4 py-3">
          <div className="text-[11px] text-slate-500">Confirmed Frauds in Slice</div>
          <div className="text-base font-bold font-mono tabular-nums text-red-600 mt-0.5">
            {formatNumber(sliceSummary.fraudCount)}
          </div>
        </div>
      </div>

      {/* Transactions Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <th className="px-3.5 py-2.5">Tx ID &amp; Time</th>
                <th className="px-2.5 py-2.5">Channel</th>
                <th className="px-2.5 py-2.5">Originator → Dest</th>
                <th className="px-2.5 py-2.5 text-right">Amount</th>
                <th className="px-2.5 py-2.5 text-right">Dest Err</th>
                <th className="px-2.5 py-2.5">Pattern</th>
                <th className="px-2.5 py-2.5">Risk</th>
                <th className="px-2.5 py-2.5">Truth</th>
                <th className="px-3.5 py-2.5">Triage</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {loading ? (
                <tr>
                  <td colSpan={9} className="px-6 py-12 text-center text-slate-500">
                    Querying indexed PaySim ledger...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-6 py-12 text-center text-slate-500">
                    No transactions match the current filter criteria.
                  </td>
                </tr>
              ) : (
                items.map((tx) => {
                  const tier = riskTierStyles(tx.riskTier);
                  return (
                    <tr
                      key={tx.tx_id}
                      onClick={() => onInspectTransaction(tx.tx_id)}
                      className="hover:bg-blue-50/40 cursor-pointer transition-colors"
                    >
                      <td className="px-3.5 py-2.5 whitespace-nowrap">
                        <div className="font-mono font-semibold text-slate-900">{tx.tx_id}</div>
                        <div className="text-[11px] text-slate-400">
                          {formatStepTime(tx.step)} · B{tx.bankId}
                        </div>
                      </td>
                      <td className="px-2.5 py-2.5 whitespace-nowrap">
                        <span className={`px-2 py-0.5 rounded border text-[11px] font-medium ${txTypeStyles(tx.type)}`}>
                          {tx.type}
                        </span>
                      </td>
                      <td className="px-2.5 py-2.5 font-mono text-[11px] text-slate-700 whitespace-nowrap">
                        <div>{tx.nameOrig}</div>
                        <div className="text-slate-400">→ {tx.nameDest}</div>
                      </td>
                      <td className="px-2.5 py-2.5 text-right font-mono tabular-nums font-semibold text-slate-900 whitespace-nowrap">
                        {formatCurrency(tx.amount)}
                      </td>
                      <td
                        className={`px-2.5 py-2.5 text-right font-mono tabular-nums whitespace-nowrap ${
                          Math.abs(tx.destBalanceError) > 1 ? 'text-red-600 font-medium' : 'text-slate-400'
                        }`}
                      >
                        {formatCurrency(tx.destBalanceError)}
                      </td>
                      <td className="px-2.5 py-2.5 text-slate-700 max-w-[140px] truncate" title={tx.patternTag}>
                        {tx.patternTag}
                      </td>
                      <td className="px-2.5 py-2.5 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded border text-[11px] font-semibold tabular-nums ${tier.bg} ${tier.text} ${tier.border}`}
                        >
                          <span className={`w-1.5 h-1.5 rounded-full ${tier.dot}`} />
                          {tx.riskScore.toFixed(1)}
                        </span>
                      </td>
                      <td className="px-2.5 py-2.5 whitespace-nowrap">
                        {tx.isFraud === 1 ? (
                          <span className="inline-flex items-center gap-1 text-red-700 font-semibold">
                            <ShieldAlert className="w-3.5 h-3.5" /> Fraud
                          </span>
                        ) : (
                          <span className="text-slate-500">Legit</span>
                        )}
                      </td>
                      <td className="px-3.5 py-2.5 whitespace-nowrap">
                        <span className={`px-2 py-0.5 rounded border text-[11px] font-medium ${triageStyles(tx.triageStatus)}`}>
                          {tx.triageStatus}
                        </span>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        <div className="px-5 py-3 border-t border-slate-200 bg-slate-50 flex items-center justify-between text-xs text-slate-600">
          <div>
            Page <strong className="text-slate-900">{pagination.page}</strong> of{' '}
            <strong className="text-slate-900">{formatNumber(pagination.totalPages)}</strong> ·{' '}
            <span className="tabular-nums">{formatNumber(pagination.totalCount)}</span> records
          </div>
          <div className="flex items-center gap-2">
            <button
              disabled={pagination.page <= 1}
              onClick={() => setFilters((p) => ({ ...p, page: Math.max(1, (p.page || 1) - 1) }))}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-40"
            >
              <ChevronLeft className="w-3.5 h-3.5" /> Prev
            </button>
            <button
              disabled={pagination.page >= pagination.totalPages}
              onClick={() =>
                setFilters((p) => ({ ...p, page: Math.min(pagination.totalPages, (p.page || 1) + 1) }))
              }
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-40"
            >
              Next <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
