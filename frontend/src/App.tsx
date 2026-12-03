import { useCallback, useEffect, useState } from 'react';
import { RefreshCw, ShieldAlert } from 'lucide-react';
import { fetchModelInsights, fetchOverview, fetchTransactions } from './api/client';
import { Sidebar, type NavTab } from './components/Sidebar';
import { TransactionDrawer } from './components/TransactionDrawer';
import type { ModelInsightsData, OverviewSummary, TransactionRecord } from './types';
import { ModelInsightsView } from './views/ModelInsightsView';
import { OverviewView } from './views/OverviewView';
import { PatternsView } from './views/PatternsView';
import { RiskLabView } from './views/RiskLabView';
import { TransactionsView } from './views/TransactionsView';

export default function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('overview');
  const [overview, setOverview] = useState<OverviewSummary | null>(null);
  const [insights, setInsights] = useState<ModelInsightsData | null>(null);
  const [alerts, setAlerts] = useState<TransactionRecord[]>([]);
  const [selectedTxId, setSelectedTxId] = useState<string | null>(null);
  const [txPreset, setTxPreset] = useState<{
    search?: string;
    tx_type?: string;
    risk_tier?: string;
    ground_truth?: string;
  } | null>(null);
  const [refreshSignal, setRefreshSignal] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const loadCoreData = useCallback(async () => {
    setError(null);
    try {
      const [ov, ins, al] = await Promise.all([
        fetchOverview(),
        fetchModelInsights(),
        fetchTransactions({ risk_tier: 'CRITICAL', sort_by: 'riskScore', sort_dir: 'desc', page: 1, page_size: 10 }),
      ]);
      setOverview(ov);
      setInsights(ins);
      setAlerts(al.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to connect to BankShield API');
    }
  }, []);

  useEffect(() => {
    void loadCoreData();
  }, [loadCoreData]);

  const handleNavigateTransactions = (preset?: {
    search?: string;
    tx_type?: string;
    risk_tier?: string;
    ground_truth?: string;
  }) => {
    setTxPreset(preset || null);
    setActiveTab('transactions');
  };

  const handleTriageUpdated = (updated: TransactionRecord) => {
    setAlerts((prev) =>
      prev.map((a) => (a.tx_id === updated.tx_id ? { ...a, triageStatus: updated.triageStatus } : a))
    );
    setRefreshSignal((s) => s + 1);
  };

  const tabTitles: Record<NavTab, { title: string; subtitle: string }> = {
    overview: {
      title: 'Fraud Operations Command Center',
      subtitle: 'Real-time transaction monitoring, exposure tracking, and priority ML alert queue',
    },
    patterns: {
      title: 'Fraud Pattern Analytics',
      subtitle: 'PaySim ledger anomaly signatures, threshold evasion bands, and multi-bank exposure',
    },
    transactions: {
      title: 'Transaction Explorer & Triage',
      subtitle: 'Search, filter, audit, and triage 50,000 indexed PaySim test transactions',
    },
    'risk-lab': {
      title: 'Transaction Risk Assessment Lab',
      subtitle: 'Interactive ML risk scoring and feature attribution simulator',
    },
    'model-insights': {
      title: 'Model Performance & Explainability',
      subtitle: 'Out-of-sample validation metrics, ROC/PR curves, and decision threshold tuning',
    },
  };

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        totalRows={overview?.datasetInfo.totalRows}
        fraudCount={overview?.datasetInfo.totalFraudCount}
        rocAuc={insights?.metrics.rocAuc}
      />

      <div className="flex-1 min-w-0 flex flex-col">
        {/* Top Workspace Header */}
        <header className="bg-white border-b border-slate-200 px-6 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 sticky top-0 z-20">
          <div>
            <h1 className="text-base font-semibold text-slate-900">{tabTitles[activeTab].title}</h1>
            <p className="text-xs text-slate-500">{tabTitles[activeTab].subtitle}</p>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-100 border border-slate-200 text-xs text-slate-600 whitespace-nowrap">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse shrink-0" />
              <span>Model: XGBoost · Threshold 0.50</span>
            </div>
            <button
              onClick={() => void loadCoreData()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Refresh
            </button>
          </div>
        </header>

        {/* Main Workspace Body */}
        <main className="flex-1 p-6 max-w-[1600px] w-full mx-auto">
          {error ? (
            <div className="bg-red-50 border border-red-200 rounded-xl p-6 text-red-800 flex items-start gap-3">
              <ShieldAlert className="w-5 h-5 shrink-0 mt-0.5" />
              <div>
                <div className="text-sm font-semibold">BankShield API Connection Error</div>
                <div className="text-xs mt-1">{error}</div>
              </div>
            </div>
          ) : !overview || !insights ? (
            <div className="py-24 text-center text-sm text-slate-500">
              Loading PaySim telemetry and BankShield ML artifacts...
            </div>
          ) : (
            <>
              {activeTab === 'overview' && (
                <OverviewView
                  overview={overview}
                  alerts={alerts}
                  onInspectTransaction={setSelectedTxId}
                  onNavigateTransactions={handleNavigateTransactions}
                />
              )}
              {activeTab === 'patterns' && (
                <PatternsView
                  overview={overview}
                  onNavigateTransactions={handleNavigateTransactions}
                />
              )}
              {activeTab === 'transactions' && (
                <TransactionsView
                  initialPreset={txPreset}
                  refreshSignal={refreshSignal}
                  onInspectTransaction={setSelectedTxId}
                />
              )}
              {activeTab === 'risk-lab' && <RiskLabView />}
              {activeTab === 'model-insights' && <ModelInsightsView insights={insights} />}
            </>
          )}
        </main>
      </div>

      <TransactionDrawer
        txId={selectedTxId}
        onClose={() => setSelectedTxId(null)}
        onTriageUpdated={handleTriageUpdated}
      />
    </div>
  );
}
