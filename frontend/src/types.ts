export type TxType = 'TRANSFER' | 'CASH_OUT' | 'PAYMENT' | 'CASH_IN' | 'DEBIT';

export type RiskTier = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';

export type TriageStatus = 'UNREVIEWED' | 'ESCALATED' | 'BLOCKED' | 'APPROVED';

export interface FeatureContribution {
  feature: string;
  label: string;
  value: number | string;
  contribution: number; // log-odds / risk points contribution
  direction: 'risk' | 'safe';
  explanation: string;
}

export interface TransactionRecord {
  tx_id: string;
  step: number;
  day: number;
  hour: number;
  type: TxType;
  amount: number;
  nameOrig: string;
  oldbalanceOrg: number;
  newbalanceOrig: number;
  nameDest: string;
  oldbalanceDest: number;
  newbalanceDest: number;
  isFraud: number;
  isFlaggedFraud: number;
  bankId: number;
  riskScore: number; // 0 to 100
  riskProb: number; // 0 to 1
  riskTier: RiskTier;
  patternTag: string;
  origBalanceError: number;
  destBalanceError: number;
  triageStatus: TriageStatus;
  topDrivers?: FeatureContribution[];
}

export interface OverviewSummary {
  datasetInfo: {
    totalRows: number;
    trainRows: number;
    testRows: number;
    totalVolume: number;
    totalFraudCount: number;
    fraudRatePct: number;
    totalFraudVolume: number;
    avgFraudAmount: number;
    avgLegitAmount: number;
    legacyFlaggedCount: number;
    legacyTruePositives: number;
    legacyRecallPct: number;
    simulationDays: number;
    totalSteps: number;
    uniqueOriginatorsEst: number;
  };
  modelSnapshot: {
    modelName: string;
    rocAuc: number;
    prAuc: number;
    f1AtDefault: number;
    precisionAtDefault: number;
    recallAtDefault: number;
    fraudVolumePreventedPct: number;
    fraudVolumePrevented: number;
    testTransactions: number;
    testFraudCount: number;
    defaultThreshold: number;
  };
  etlReport?: {
    totalIngestedRows: number;
    validRows: number;
    quarantinedRows: number;
    schemaValid: boolean;
    nullValuesFound: number;
    targetDatabase: string;
    loadedTransactions?: number;
  };
  typeBreakdown: Array<{
    type: TxType;
    count: number;
    pctOfTotal: number;
    totalVolume: number;
    fraudCount: number;
    fraudVolume: number;
    fraudRatePct: number;
    avgAmount: number;
  }>;
  bankBreakdown: Array<{
    bankId: number;
    bankName: string;
    count: number;
    totalVolume: number;
    fraudCount: number;
    fraudVolume: number;
    fraudRatePct: number;
  }>;
  dailyTrend: Array<{
    day: number;
    totalCount: number;
    fraudCount: number;
    totalVolume: number;
    fraudVolume: number;
    fraudRatePct: number;
    flaggedCount: number;
  }>;
  hourlyCycle: Array<{
    hour: number;
    totalCount: number;
    fraudCount: number;
    fraudRatePct: number;
    avgFraudAmount: number;
  }>;
  amountBuckets: Array<{
    bucket: string;
    totalCount: number;
    fraudCount: number;
    fraudRatePct: number;
    fraudVolume: number;
    legacyFlagged: number;
  }>;
  patternComparison: {
    fraudZeroOrigAfterPct: number;
    legitZeroOrigAfterPct: number;
    fraudExactDrainPct: number;
    legitExactDrainPct: number;
    fraudDestUnchangedPct: number;
    legitDestUnchangedPct: number;
    fraudZeroDestBeforePct: number;
    legitZeroDestBeforePct: number;
    fraudTransferSharePct: number;
    fraudCashOutSharePct: number;
    topTargetedDestinations: Array<{
      nameDest: string;
      fraudHits: number;
      totalHits: number;
      fraudVolume: number;
      types: string;
    }>;
  };
}

export interface ModelComparisonRow {
  name: string;
  role: string;
  precision: number;
  recall: number;
  f1: number;
  prAuc: number;
  rocAuc: number;
  brierScore: number;
}

export interface ModelInsightsData {
  modelName: string;
  baselineName: string;
  trainingSamples: number;
  testSamples: number;
  testFraudCount: number;
  metrics: {
    rocAuc: number;
    prAuc: number;
    brierScore: number;
    baselineRocAuc: number;
    baselinePrAuc: number;
    rfRocAuc?: number;
    rfPrAuc?: number;
    legacyRuleRecall: number;
    legacyRulePrecision: number;
  };
  modelComparison?: ModelComparisonRow[];
  featureImportance: Array<{
    feature: string;
    label: string;
    importance: number;
    category: string;
    description: string;
  }>;
  rocCurve: Array<{ fpr: number; tpr: number; rfTpr?: number; baselineTpr: number }>;
  prCurve: Array<{ recall: number; precision: number; rfPrecision?: number; baselinePrecision: number }>;
  thresholdTable: Array<{
    threshold: number;
    tp: number;
    fp: number;
    tn: number;
    fn: number;
    precision: number;
    recall: number;
    f1: number;
    alertRatePct: number;
    preventedFraudVolume: number;
    missedFraudVolume: number;
  }>;
}

export interface RiskSimulationInput {
  type: TxType;
  amount: number;
  oldbalanceOrg: number;
  newbalanceOrig: number;
  oldbalanceDest: number;
  newbalanceDest: number;
  step: number;
  bankId: number;
}

export interface RiskSimulationResult {
  riskScore: number;
  riskProb: number;
  riskTier: RiskTier;
  recommendation: 'APPROVE' | 'STEP_UP_AUTH' | 'HOLD_REVIEW' | 'AUTO_BLOCK';
  legacyFlagged: boolean;
  patternTag: string;
  origBalanceError: number;
  destBalanceError: number;
  contributions: FeatureContribution[];
  analystSummary: string;
}
