import { useState } from 'react'
import {
  Activity,
  CheckCircle2,
  Clock,
  Eye,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Undo2,
} from 'lucide-react'
import { ActionBadge, RiskBadge } from '@/components/StatusBadges'
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle, Select } from '@/components/ui/primitives'
import { cn, formatClock, humanizeLabel } from '@/lib/utils'
import type { DecisionRecord } from '@/types'

function eventIcon(eventType: string) {
  switch (eventType) {
    case 'rate_limit_applied':
    case 'quota_exceeded':
    case 'safeguard_triggered':
      return <Clock className="h-4 w-4 text-[color:var(--pgc-ef898d)]" />
    case 'excess_request_rejected':
      return <ShieldAlert className="h-4 w-4 text-[color:var(--pgc-ef898d)]" />
    case 'restriction_expired':
    case 'activity_reassessed':
      return <RefreshCw className="h-4 w-4 text-[color:var(--pgc-e6b46d)]" />
    case 'operator_revoked':
      return <Undo2 className="h-4 w-4 text-[color:var(--pgc-c7a6e8)]" />
    case 'recovery_confirmed':
      return <CheckCircle2 className="h-4 w-4 text-[color:var(--pgc-86cba7)]" />
    case 'anomaly_evaluated':
      return <Eye className="h-4 w-4 text-[color:var(--pgc-e6b46d)]" />
    default:
      return <ShieldCheck className="h-4 w-4 text-[color:var(--pgc-c7a6e8)]" />
  }
}

export function AgentActivityPage({
  actions,
  onInspectSession,
}: {
  actions: DecisionRecord[]
  onInspectSession: (sessionId: string) => void
}) {
  const [stageFilter, setStageFilter] = useState('all')

  const filtered = actions.filter((a) => stageFilter === 'all' || a.stage === stageFilter)

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[color:var(--pgc-f5edf4)]">Agent Activity</h1>
          <p className="text-xs text-[color:var(--pgc-bbaebe)]">
            Chronological decision workflow timeline sourced directly from backend state.
          </p>
        </div>
        <Select
          aria-label="Filter timeline by workflow stage"
          value={stageFilter}
          onChange={(e) => setStageFilter(e.target.value)}
        >
          <option value="all">All workflow stages</option>
          <option value="observe">Observe</option>
          <option value="investigate">Investigate</option>
          <option value="act">Act</option>
          <option value="verify">Verify</option>
          <option value="recover">Recover</option>
        </Select>
      </div>

      {/* Stage summary pills */}
      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-7">
        {['Observe', 'Analyze', 'Investigate', 'Decide', 'Act', 'Verify', 'Recover'].map(
          (stage, idx) => (
            <div
              key={stage}
              className="rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-2c2432)] px-3 py-2 text-center"
            >
              <div className="text-[10px] font-mono-tech text-[color:var(--pgc-8f8094)]">0{idx + 1}</div>
              <div className="text-xs font-semibold text-[color:var(--pgc-f5edf4)]">{stage}</div>
            </div>
          ),
        )}
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-[color:var(--pgc-c7a6e8)]" />
            Event Timeline ({filtered.length})
          </CardTitle>
          <CardDescription>
            Every decision records its stage, anomaly indicator, structured reasons, and enforcement outcome
          </CardDescription>
        </CardHeader>
        <CardContent>
          {filtered.length === 0 ? (
            <div className="rounded-lg border border-dashed border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)]/50 p-10 text-center text-xs text-[color:var(--pgc-bbaebe)]">
              No agent events recorded yet. Run a traffic scenario from Overview to watch the workflow live.
            </div>
          ) : (
            <div className="relative space-y-3 border-l border-[var(--pgc-47394c)] pl-6">
              {filtered.map((item) => (
                <div key={item.decision_id} className="relative">
                  <div className="absolute -left-[35px] top-3 flex h-7 w-7 items-center justify-center rounded-full border border-[var(--pgc-47394c)] bg-[var(--pgc-231c28)]">
                    {eventIcon(item.event_type)}
                  </div>
                  <div className="rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] p-3.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant="primary">{item.stage.toUpperCase()}</Badge>
                        <span className="text-xs font-semibold text-[color:var(--pgc-f5edf4)]">
                          {humanizeLabel(item.event_type)}
                        </span>
                        <ActionBadge action={item.action} />
                        <RiskBadge risk={item.risk_level} />
                        {item.http_status && (
                          <span
                            className={cn(
                              'font-mono-tech text-[11px] font-medium',
                              item.http_status === 429 ? 'text-[color:var(--pgc-ef898d)]' : 'text-[color:var(--pgc-86cba7)]',
                            )}
                          >
                            HTTP {item.http_status}
                          </span>
                        )}
                      </div>
                      <span className="font-mono-tech text-[11px] text-[color:var(--pgc-8f8094)]">
                        {formatClock(item.timestamp)}
                      </span>
                    </div>
                    <div className="mt-2 flex flex-wrap items-center gap-3 text-[11px]">
                      <button
                        type="button"
                        onClick={() => onInspectSession(item.session_id)}
                        className="font-mono-tech text-[color:var(--pgc-c7a6e8)] hover:text-[color:var(--pgc-dcc2f2)] underline decoration-[var(--pgc-c7a6e8)]/40 underline-offset-2 cursor-pointer"
                      >
                        {item.session_id}
                      </button>
                      <span className="font-mono-tech text-[color:var(--pgc-bbaebe)]">
                        Score: {item.anomaly_score.toFixed(3)}
                      </span>
                      {item.outcome && (
                        <span className="text-[color:var(--pgc-bbaebe)]">
                          Outcome: <strong className="text-[color:var(--pgc-ded1df)]">{humanizeLabel(item.outcome)}</strong>
                        </span>
                      )}
                    </div>
                    {item.reasons.length > 0 && (
                      <ul className="mt-2 list-disc space-y-0.5 pl-4 text-[11px] text-[color:var(--pgc-bbaebe)]">
                        {item.reasons.map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
