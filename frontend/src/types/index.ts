export type RiskLevel = 'low' | 'medium' | 'high'
export type ActionType = 'allow' | 'monitor' | 'temp_rate_limit'
export type AuthStatus = 'none' | 'verified_integration' | 'invalid_credential'
export type RecoveryStatus = 'normal' | 'restricted' | 'expired_reassessing' | 'recovered'
export type ScenarioId =
  | 'normal_shopper'
  | 'fast_shopper'
  | 'authorized_bot'
  | 'suspicious_scraper'
  | 'recovery_test'

export interface DetectorStatus {
  mode: 'isolation_forest' | 'rules_only_fallback'
  model_loaded: boolean
  model_version: string | null
  degraded: boolean
  degraded_reason: string | null
  monitor_threshold: number
  anomaly_threshold: number
  feature_names: string[]
  score_note: string
}

export interface StorageStatus {
  backend: string
  connected: boolean
  supabase_configured: boolean
  supabase_connected?: boolean
  location: string
  counts: Record<string, number>
  last_error: string | null
}

export interface HealthResponse {
  status: string
  service: string
  detector_ready: boolean
  detector_mode: 'isolation_forest' | 'rules_only_fallback'
  storage_ready: boolean
}

export interface AuthStatusResponse {
  authenticated: boolean
  auth_mode: string
  csrf_token: string
  expires_at: number | null
}

export interface TrafficBucket {
  ts: number
  allowed: number
  limited: number
}

export interface DecisionRecord {
  decision_id: string
  session_id: string
  timestamp: number
  stage: string
  event_type: string
  risk_level: RiskLevel
  action: ActionType
  anomaly_score: number
  detector_mode: string
  reasons: string[]
  evidence: Record<string, unknown>
  verified_integration: boolean
  restriction_duration_s: number | null
  restriction_expires_at: number | null
  http_status: number | null
  outcome: string
}

export interface SessionSummary {
  session_id: string
  created_at: number
  last_seen: number
  request_count: number
  allowed_count: number
  limited_count: number
  error_count: number
  route_category_counts: Record<string, number>
  requests_per_window: number
  mean_interval_s: number
  std_interval_s: number
  repeated_route_ratio: number
  burst_count: number
  error_rate: number
  verified_integration: boolean
  auth_status: AuthStatus
  anomaly_score: number
  score_explanation: string
  corroborating_signals: string[]
  detector_mode: string
  risk_level: RiskLevel
  current_action: ActionType
  restriction_expires_at: number | null
  restriction_remaining_s: number
  recovery_status: RecoveryStatus
  post_expiry_ok_count: number
  is_simulated: boolean
  last_decision_id: string | null
}

export interface SessionDetail extends SessionSummary {
  active_restriction: {
    decision_id: string
    applied_at: number
    expires_at: number
    duration_s: number
    rejected_count: number
    reason: string
  } | null
  decisions: DecisionRecord[]
}

export interface ScenarioSpec {
  scenario_id: ScenarioId
  title: string
  description: string
  expected_outcome: string
  total_steps: number
}

export interface SimulationEvent {
  ts: number
  step: number
  label: string
  status_code: number
  retry_after: number | null
}

export interface SimulationStatus {
  status: 'idle' | 'running' | 'completed' | 'error'
  scenario_id: ScenarioId | null
  scenario_title: string | null
  session_id: string | null
  completed_steps: number
  total_steps: number
  allowed_responses: number
  limited_responses: number
  error_responses: number
  last_http_status: number | null
  last_retry_after: number | null
  phase: string
  message: string
  started_at: number | null
  finished_at: number | null
  events: SimulationEvent[]
  scenarios: ScenarioSpec[]
}

export interface MetricsResponse {
  timestamp: number
  total_sessions: number
  suspicious_sessions: number
  active_restrictions: number
  authorized_integrations: number
  recovered_sessions: number
  total_requests: number
  allowed_requests: number
  limited_requests: number
  app_wide_blocked_requests: number
  traffic_series: TrafficBucket[]
  recent_decisions: DecisionRecord[]
  detector: DetectorStatus
  storage: StorageStatus
  simulation: SimulationStatus
}

export interface PrivacyStatusResponse {
  collected_event_fields: string[]
  collected_summary_fields: string[]
  collected_decision_fields: string[]
  excluded_fields: string[]
  retention: {
    last_cleanup_at: number | null
    last_deleted_sessions: number
    last_deleted_summaries: number
    last_deleted_decisions: number
    total_deleted_sessions: number
    total_deleted_decisions: number
    run_count: number
    inactivity_ttl_minutes: number
    max_lifetime_minutes: number
    cleanup_interval_seconds: number
  }
  verification: {
    passed: boolean
    retained_keys: string[]
    dropped_count: number
    leaked_keys: string[]
    forbidden_present: string[]
    access_log_sanitized: boolean
  }
  storage: StorageStatus
  notes: string[]
}

export interface ApproachMetrics {
  tp: number
  fp: number
  tn: number
  fn: number
  precision: number
  recall: number
  false_positive_rate: number
  accuracy: number
  f1: number
  avg_latency_ms: number
  confusion_matrix: {
    actual_abusive_pred_limited: number
    actual_benign_pred_limited: number
    actual_benign_pred_allowed: number
    actual_abusive_pred_allowed: number
  }
}

export interface CategoryBreakdown {
  category: string
  ground_truth: 'legitimate' | 'abusive'
  total: number
  flagged: number
  allowed: number
  flag_rate: number
  correct_rate: number
}

export interface EvaluationApproach {
  label: string
  description: string
  metrics: ApproachMetrics
  by_category: CategoryBreakdown[]
}

export interface EvaluationResponse {
  evaluated_at: string
  detector_mode: string
  model_version: string | null
  dataset: {
    type: string
    random_seed: number
    total_test_sessions: number
    legitimate_sessions: number
    abusive_sessions: number
    unseen_variant_sessions: number
    category_counts: Record<string, number>
    description: string
  }
  primary_approach: string
  approaches: Record<string, EvaluationApproach>
  comparison_note: string
  synthetic_disclaimer: string
}

export interface Product {
  id: string
  sku: string
  name: string
  category: string
  price_usd: number
  short_description: string
  description: string
  rating: number
  reviews_count: number
  in_stock: boolean
  accent: string
}
