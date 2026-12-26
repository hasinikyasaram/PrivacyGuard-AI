import { useEffect, useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Info,
  ShieldAlert,
  ShieldOff,
  Sparkles,
  Undo2,
} from 'lucide-react'
import { ActionBadge, AuthBadge, RecoveryBadge, RiskBadge } from '@/components/StatusBadges'
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/primitives'
import { ApiError, api } from '@/services/api'
import { cn, formatClock, formatPct, formatRelativeTime, humanizeLabel } from '@/lib/utils'
import type { SessionDetail, SessionSummary } from '@/types'

export function InvestigationsPage({
  sessions,
  selectedSessionId,
  onSelectSession,
  onRevoke,
  onUnauthorized,
  revoking,
}: {
  sessions: SessionSummary[]
  selectedSessionId: string | null
  onSelectSession: (sessionId: string) => void
  onRevoke: (identifier: string) => Promise<void>
  onUnauthorized: () => void
  revoking: boolean
}) {
  const [detail, setDetail] = useState<SessionDetail | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const activeId = selectedSessionId || sessions[0]?.session_id || null

  useEffect(() => {
    if (!activeId) {
      setDetail(null)
      return
    }
    let cancelled = false
    const load = async () => {
      setLoading(true)
      setError(null)
      try {
        const res = await api.sessionDetail(activeId)
        if (!cancelled) setDetail(res)
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiError && err.status === 401) {
            onUnauthorized()
          } else {
            setError(err instanceof Error ? err.message : 'Unable to load session detail.')
          }
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    void load()
    const timer = window.setInterval(() => {
      void api.sessionDetail(activeId).then((res) => {
        if (!cancelled) setDetail(res)
      }).catch((err) => {
        if (!cancelled && err instanceof ApiError && err.status === 401) {
          onUnauthorized()
        }
      })
    }, 2000)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [activeId, onUnauthorized])

  const scorePct = Math.round((detail?.anomaly_score ?? 0) * 100)

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-[color:var(--pgc-f5edf4)]">Investigations</h1>
        <p className="text-xs text-[color:var(--pgc-bbaebe)]">
          Deep behavioral evidence, anomaly score explanation, authorization verification, and operator controls.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Session selector rail */}
        <Card className="lg:col-span-4 flex flex-col max-h-[calc(100vh-12rem)]">
          <CardHeader>
            <CardTitle>Observed Sessions ({sessions.length})</CardTitle>
            <CardDescription>Select a session to inspect its decision trace</CardDescription>
          </CardHeader>
          <CardContent className="flex-1 space-y-2 overflow-y-auto">
            {sessions.length === 0 ? (
              <div className="rounded-lg border border-dashed border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)]/50 p-6 text-center text-xs text-[color:var(--pgc-bbaebe)]">
                No sessions available yet. Run a scenario from Overview to generate evidence.
              </div>
            ) : (
              sessions.map((s) => {
                const selected = s.session_id === activeId
                return (
                  <button
                    key={s.session_id}
                    type="button"
                    onClick={() => onSelectSession(s.session_id)}
                    className={cn(
                      'w-full rounded-lg border p-3 text-left transition-colors cursor-pointer',
                      selected
                        ? 'border-[var(--pgc-c7a6e8)] bg-[var(--pgc-c7a6e8)]/10'
                        : 'border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] hover:border-[var(--pgc-594761)]',
                    )}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono-tech text-xs font-medium text-[color:var(--pgc-f5edf4)]">
                        {s.session_id}
                      </span>
                      <span className="text-[10px] text-[color:var(--pgc-8f8094)]">
                        {formatRelativeTime(s.last_seen)}
                      </span>
                    </div>
                    <div className="mt-2 flex flex-wrap items-center gap-1.5">
                      <RiskBadge risk={s.risk_level} />
                      <ActionBadge action={s.current_action} />
                      {s.is_simulated && <Badge variant="neutral">SIM</Badge>}
                    </div>
                    <div className="mt-1.5 flex items-center justify-between text-[11px] font-mono-tech text-[color:var(--pgc-bbaebe)]">
                      <span>{s.request_count} req · {s.limited_count} limited</span>
                      <span>Score: {s.anomaly_score.toFixed(2)}</span>
                    </div>
                  </button>
                )
              })
            )}
          </CardContent>
        </Card>

        {/* Detailed signature investigation side panel */}
        <div className="lg:col-span-8 space-y-4">
          {error && (
            <div className="rounded-lg border border-[var(--pgc-ef898d)]/35 bg-[var(--pgc-ef898d)]/10 px-4 py-3 text-xs text-[color:var(--pgc-ef898d)] flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              {error}
            </div>
          )}

          {!activeId ? (
            <Card className="flex flex-col items-center justify-center p-12 text-center">
              <ShieldAlert className="h-9 w-9 text-[color:var(--pgc-c7a6e8)]/60" />
              <p className="mt-3 text-sm font-medium text-[color:var(--pgc-f5edf4)]">No session selected</p>
              <p className="mt-1 max-w-sm text-xs text-[color:var(--pgc-bbaebe)]">
                Run a scenario (for example, Suspicious Scraper or Recovery Test) to inspect real
                behavioral features, corroborating signals, and enforcement outcomes.
              </p>
            </Card>
          ) : loading && !detail ? (
            <Card className="p-8 text-center text-xs text-[color:var(--pgc-bbaebe)]">
              Loading session investigation…
            </Card>
          ) : detail ? (
            <>
              {/* Header + Revoke Action */}
              <Card className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono-tech text-base font-semibold text-[color:var(--pgc-c7a6e8)]">
                        {detail.session_id}
                      </span>
                      {detail.is_simulated && <Badge variant="primary">Simulated traffic</Badge>}
                      <Badge variant="neutral">
                        {detail.detector_mode === 'isolation_forest'
                          ? 'Isolation Forest'
                          : 'Rules-only fallback'}
                      </Badge>
                    </div>
                    <div className="mt-2.5 flex flex-wrap items-center gap-2">
                      <RiskBadge risk={detail.risk_level} />
                      <ActionBadge action={detail.current_action} />
                      <AuthBadge status={detail.auth_status} />
                      <RecoveryBadge status={detail.recovery_status} />
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {detail.active_restriction ? (
                      <Button
                        variant="danger"
                        size="sm"
                        disabled={revoking}
                        onClick={() => onRevoke(detail.active_restriction!.decision_id)}
                      >
                        <Undo2 className="h-3.5 w-3.5" aria-hidden="true" />
                        {revoking ? 'Revoking…' : 'Revoke Restriction'}
                      </Button>
                    ) : (
                      <Badge variant="safe">
                        <CheckCircle2 className="h-3 w-3" />
                        No active restriction
                      </Badge>
                    )}
                  </div>
                </div>

                {/* Active restriction banner */}
                {detail.active_restriction && (
                  <div className="mt-4 rounded-lg border border-[var(--pgc-ef898d)]/35 bg-[var(--pgc-ef898d)]/8 p-3.5 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2 font-semibold text-[color:var(--pgc-ef898d)]">
                        <Clock className="h-4 w-4" aria-hidden="true" />
                        Temporary Rate Limit Active ({detail.restriction_remaining_s}s remaining)
                      </div>
                      <span className="font-mono-tech text-[11px] text-[color:var(--pgc-ded1df)]">
                        Expires {formatClock(detail.active_restriction.expires_at)} ·{' '}
                        {detail.active_restriction.rejected_count} excess req rejected (HTTP 429)
                      </span>
                    </div>
                    <p className="mt-1.5 text-[color:var(--pgc-ded1df)]">{detail.active_restriction.reason}</p>
                  </div>
                )}

                {detail.recovery_status === 'expired_reassessing' && (
                  <div className="mt-4 rounded-lg border border-[var(--pgc-e6b46d)]/35 bg-[var(--pgc-e6b46d)]/8 p-3.5 text-xs text-[color:var(--pgc-e6b46d)]">
                    <strong>Expiry ≠ Recovery:</strong> The temporary restriction has ended, and the
                    session is currently under reassessment ({detail.post_expiry_ok_count}/3
                    subsequent acceptable requests observed).
                  </div>
                )}
              </Card>

              {/* Anomaly Score + Explanation */}
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between gap-2">
                    <CardTitle className="flex items-center gap-2">
                      <Sparkles className="h-4 w-4 text-[color:var(--pgc-c7a6e8)]" aria-hidden="true" />
                      Anomaly Score & Corroboration
                    </CardTitle>
                    <span className="font-mono-tech text-lg font-semibold text-[color:var(--pgc-f5edf4)]">
                      {detail.anomaly_score.toFixed(3)}
                    </span>
                  </div>
                  <CardDescription>
                    Relative isolation indicator — NOT a probability that a visitor is a bot
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-[var(--pgc-19151d)] border border-[var(--pgc-47394c)]">
                    <div
                      className={cn(
                        'h-full transition-all duration-300',
                        detail.anomaly_score >= 0.63
                          ? 'bg-[var(--pgc-ef898d)]'
                          : detail.anomaly_score >= 0.49
                            ? 'bg-[var(--pgc-e6b46d)]'
                            : 'bg-[var(--pgc-86cba7)]',
                      )}
                      style={{ width: `${Math.min(100, Math.max(2, scorePct))}%` }}
                    />
                  </div>
                  <div className="flex items-start gap-2 rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] p-3 text-xs text-[color:var(--pgc-ded1df)]">
                    <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[color:var(--pgc-c7a6e8)]" />
                    <p>{detail.score_explanation}</p>
                  </div>
                  <div>
                    <div className="text-[11px] font-medium uppercase tracking-wider text-[color:var(--pgc-bbaebe)]">
                      Corroborating Signals ({detail.corroborating_signals.length})
                    </div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {detail.corroborating_signals.length === 0 ? (
                        <Badge variant="safe">No corroborating abuse signals detected</Badge>
                      ) : (
                        detail.corroborating_signals.map((sig) => (
                          <Badge key={sig} variant="warning">
                            <ShieldOff className="h-3 w-3" />
                            {humanizeLabel(sig)}
                          </Badge>
                        ))
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Observed Behavioral Evidence Grid */}
              <Card>
                <CardHeader>
                  <CardTitle>Observed Behavioral Evidence</CardTitle>
                  <CardDescription>
                    Extracted from sanitized rolling-window telemetry (allowlist fields only)
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                    {[
                      { label: 'Requests / Window', value: `${detail.requests_per_window}` },
                      { label: 'Mean Interval', value: `${detail.mean_interval_s.toFixed(2)}s` },
                      { label: 'Interval Std Dev', value: `${detail.std_interval_s.toFixed(2)}s` },
                      { label: 'Repeated Route Ratio', value: formatPct(detail.repeated_route_ratio) },
                      { label: 'Burst Count', value: `${detail.burst_count}` },
                      { label: 'Error Rate', value: formatPct(detail.error_rate) },
                      { label: 'Allowed (2xx)', value: `${detail.allowed_count}` },
                      { label: 'Limited (429)', value: `${detail.limited_count}` },
                      {
                        label: 'Route Mix',
                        value:
                          Object.entries(detail.route_category_counts)
                            .map(([k, v]) => `${k}:${v}`)
                            .join(', ') || '—',
                      },
                    ].map((item) => (
                      <div
                        key={item.label}
                        className="rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] p-3"
                      >
                        <div className="text-[10px] uppercase tracking-wider text-[color:var(--pgc-bbaebe)]">
                          {item.label}
                        </div>
                        <div className="mt-1 font-mono-tech text-sm font-semibold text-[color:var(--pgc-f5edf4)]">
                          {item.value}
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* Decision History */}
              <Card>
                <CardHeader>
                  <CardTitle>Decision History</CardTitle>
                  <CardDescription>
                    Chronological audit trail of Observe → Analyze → Investigate → Decide → Act → Verify → Recover
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2.5 max-h-[340px] overflow-y-auto">
                  {detail.decisions.length === 0 ? (
                    <p className="text-xs text-[color:var(--pgc-bbaebe)]">No decisions recorded yet.</p>
                  ) : (
                    detail.decisions.map((d) => (
                      <div
                        key={d.decision_id}
                        className="rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] p-3 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <Badge variant="primary">{d.stage.toUpperCase()}</Badge>
                            <span className="font-semibold text-[color:var(--pgc-f5edf4)]">
                              {humanizeLabel(d.event_type)}
                            </span>
                            <ActionBadge action={d.action} />
                            {d.http_status && (
                              <span
                                className={cn(
                                  'font-mono-tech text-[11px]',
                                  d.http_status === 429 ? 'text-[color:var(--pgc-ef898d)]' : 'text-[color:var(--pgc-86cba7)]',
                                )}
                              >
                                HTTP {d.http_status}
                              </span>
                            )}
                          </div>
                          <span className="font-mono-tech text-[10px] text-[color:var(--pgc-8f8094)]">
                            {formatClock(d.timestamp)}
                          </span>
                        </div>
                        <ul className="mt-2 space-y-1 text-[11px] text-[color:var(--pgc-bbaebe)] list-disc pl-4">
                          {d.reasons.map((r, idx) => (
                            <li key={idx}>{r}</li>
                          ))}
                        </ul>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </>
          ) : null}
        </div>
      </div>
    </div>
  )
}
