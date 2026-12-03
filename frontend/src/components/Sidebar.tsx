import {
  Activity,
  BarChart3,
  BrainCircuit,
  FlaskConical,
  SearchCheck,
  ShieldCheck,
} from 'lucide-react';
import { formatNumber } from '../utils/format';

export type NavTab = 'overview' | 'patterns' | 'transactions' | 'risk-lab' | 'model-insights';

interface SidebarProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  totalRows?: number;
  fraudCount?: number;
  rocAuc?: number;
}

const NAV_ITEMS: Array<{
  id: NavTab;
  label: string;
  subtitle: string;
  icon: typeof Activity;
}> = [
  {
    id: 'overview',
    label: 'Command Center',
    subtitle: 'Monitoring & trends',
    icon: Activity,
  },
  {
    id: 'patterns',
    label: 'Fraud Patterns',
    subtitle: 'Behavioral signatures',
    icon: BarChart3,
  },
  {
    id: 'transactions',
    label: 'Transaction Explorer',
    subtitle: 'Filter & triage ledger',
    icon: SearchCheck,
  },
  {
    id: 'risk-lab',
    label: 'Risk Assessment Lab',
    subtitle: 'Real-time ML scorer',
    icon: FlaskConical,
  },
  {
    id: 'model-insights',
    label: 'Model Explainability',
    subtitle: 'ROC, PR & thresholds',
    icon: BrainCircuit,
  },
];

export function Sidebar({ activeTab, onSelectTab, totalRows, fraudCount, rocAuc }: SidebarProps) {
  return (
    <aside className="w-64 shrink-0 bg-navy-900 text-slate-200 flex flex-col border-r border-slate-800/80 sticky top-0 h-screen overflow-y-auto select-none">
      {/* Brand Header */}
      <div className="px-5 py-5 border-b border-slate-800/80 flex items-center gap-3">
        <div className="w-9 h-9 rounded-lg bg-blue-600 flex items-center justify-center shadow-lg shadow-blue-900/40">
          <ShieldCheck className="w-5 h-5 text-white" />
        </div>
        <div>
          <div className="text-base font-semibold tracking-tight text-white flex items-center gap-2">
            BankShield
            <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
              LIVE
            </span>
          </div>
          <div className="text-[11px] text-slate-400">Fraud Risk &amp; Telemetry</div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        <div className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
          Risk Operations
        </div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-left transition-all ${
                active
                  ? 'bg-blue-600/20 text-white border border-blue-500/30 shadow-sm'
                  : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/60 border border-transparent'
              }`}
            >
              <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-blue-400' : 'text-slate-400'}`} />
              <div className="min-w-0">
                <div className="text-sm font-medium leading-tight">{item.label}</div>
                <div className="text-[11px] text-slate-400 truncate mt-0.5">{item.subtitle}</div>
              </div>
            </button>
          );
        })}
      </nav>

      {/* Telemetry Footer */}
      <div className="p-4 border-t border-slate-800/80 bg-navy-950/60 space-y-2.5">
        <div className="flex items-center justify-between text-xs">
          <span className="text-slate-400">Dataset</span>
          <span className="font-mono text-slate-200 font-medium">PaySim Federated</span>
        </div>
        <div className="flex items-center justify-between text-xs">
          <span className="text-slate-400">Total Ledger Rows</span>
          <span className="font-mono tabular-nums text-slate-200">
            {totalRows ? formatNumber(totalRows) : '—'}
          </span>
        </div>
        <div className="flex items-center justify-between text-xs">
          <span className="text-slate-400">Verified Frauds</span>
          <span className="font-mono tabular-nums text-red-400">
            {fraudCount ? formatNumber(fraudCount) : '—'}
          </span>
        </div>
        <div className="flex items-center justify-between text-xs">
          <span className="text-slate-400">GBDT ROC-AUC</span>
          <span className="font-mono tabular-nums text-emerald-400">
            {rocAuc ? rocAuc.toFixed(4) : '—'}
          </span>
        </div>
      </div>
    </aside>
  );
}
