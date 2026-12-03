import type { RiskTier, TriageStatus, TxType } from '../types';

export function formatCurrency(value: number, compact = false): string {
  if (!Number.isFinite(value)) return '$0.00';
  if (compact) {
    const abs = Math.abs(value);
    if (abs >= 1e12) return `$${(value / 1e12).toFixed(2)}T`;
    if (abs >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
    if (abs >= 1e6) return `$${(value / 1e6).toFixed(2)}M`;
    if (abs >= 1e3) return `$${(value / 1e3).toFixed(1)}K`;
  }
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

export function formatNumber(value: number, compact = false): string {
  if (!Number.isFinite(value)) return '0';
  if (compact) {
    if (Math.abs(value) >= 1e6) return `${(value / 1e6).toFixed(2)}M`;
    if (Math.abs(value) >= 1e3) return `${(value / 1e3).toFixed(1)}K`;
  }
  return new Intl.NumberFormat('en-US').format(value);
}

export function formatStepTime(step: number): string {
  const day = Math.floor((step - 1) / 24) + 1;
  const hour = step % 24;
  return `Day ${day} · ${String(hour).padStart(2, '0')}:00`;
}

export function riskTierStyles(tier: RiskTier): {
  bg: string;
  text: string;
  border: string;
  bar: string;
  dot: string;
} {
  switch (tier) {
    case 'CRITICAL':
      return {
        bg: 'bg-red-50',
        text: 'text-red-700',
        border: 'border-red-200',
        bar: 'bg-red-600',
        dot: 'bg-red-600',
      };
    case 'HIGH':
      return {
        bg: 'bg-amber-50',
        text: 'text-amber-700',
        border: 'border-amber-200',
        bar: 'bg-amber-500',
        dot: 'bg-amber-500',
      };
    case 'MEDIUM':
      return {
        bg: 'bg-sky-50',
        text: 'text-sky-700',
        border: 'border-sky-200',
        bar: 'bg-sky-500',
        dot: 'bg-sky-500',
      };
    default:
      return {
        bg: 'bg-emerald-50',
        text: 'text-emerald-700',
        border: 'border-emerald-200',
        bar: 'bg-emerald-500',
        dot: 'bg-emerald-500',
      };
  }
}

export function txTypeStyles(type: TxType): string {
  switch (type) {
    case 'TRANSFER':
      return 'bg-indigo-50 text-indigo-700 border-indigo-200';
    case 'CASH_OUT':
      return 'bg-orange-50 text-orange-700 border-orange-200';
    case 'PAYMENT':
      return 'bg-slate-100 text-slate-700 border-slate-200';
    case 'CASH_IN':
      return 'bg-emerald-50 text-emerald-700 border-emerald-200';
    case 'DEBIT':
      return 'bg-cyan-50 text-cyan-700 border-cyan-200';
  }
}

export function triageStyles(status: TriageStatus): string {
  switch (status) {
    case 'BLOCKED':
      return 'bg-red-100 text-red-800 border-red-300';
    case 'ESCALATED':
      return 'bg-amber-100 text-amber-800 border-amber-300';
    case 'APPROVED':
      return 'bg-emerald-100 text-emerald-800 border-emerald-300';
    default:
      return 'bg-slate-100 text-slate-600 border-slate-200';
  }
}
