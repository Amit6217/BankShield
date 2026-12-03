import type {
  ModelInsightsData,
  OverviewSummary,
  RiskSimulationInput,
  RiskSimulationResult,
  TransactionRecord,
  TriageStatus,
} from '../types';

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export function fetchOverview(): Promise<OverviewSummary> {
  return requestJson<OverviewSummary>('/api/overview');
}

export function fetchModelInsights(): Promise<ModelInsightsData> {
  return requestJson<ModelInsightsData>('/api/model-insights');
}

export interface TransactionQueryParams {
  search?: string;
  tx_type?: string;
  risk_tier?: string;
  ground_truth?: string;
  bank_id?: string;
  triage_status?: string;
  min_amount?: string;
  max_amount?: string;
  min_day?: string;
  max_day?: string;
  sort_by?: string;
  sort_dir?: string;
  page?: number;
  page_size?: number;
}

export interface TransactionListResponse {
  items: TransactionRecord[];
  pagination: {
    page: number;
    pageSize: number;
    totalCount: number;
    totalPages: number;
  };
  sliceSummary: {
    totalCount: number;
    totalVolume: number;
    avgRiskScore: number;
    fraudCount: number;
    highRiskCount: number;
  };
}

export function fetchTransactions(params: TransactionQueryParams): Promise<TransactionListResponse> {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && String(v).trim() !== '') {
      sp.set(k, String(v));
    }
  });
  return requestJson<TransactionListResponse>(`/api/transactions?${sp.toString()}`);
}

export function fetchTransactionDetail(txId: string): Promise<TransactionRecord & { analystSummary: string }> {
  return requestJson<TransactionRecord & { analystSummary: string }>(`/api/transactions/${encodeURIComponent(txId)}`);
}

export function updateTransactionTriage(txId: string, triageStatus: TriageStatus): Promise<TransactionRecord> {
  return requestJson<TransactionRecord>(`/api/transactions/${encodeURIComponent(txId)}/triage`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ triageStatus }),
  });
}

export function scoreTransaction(payload: RiskSimulationInput): Promise<RiskSimulationResult> {
  return requestJson<RiskSimulationResult>('/api/score', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}
