import {
  Activity,
  ArrowRight,
  KeyRound,
  Play,
  ShieldAlert,
  ShieldCheck,
  Users,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { KpiCard } from '@/components/KpiCard'
import { ScenarioControlPanel } from '@/components/ScenarioControlPanel'
import { ActionBadge, RiskBadge } from '@/components/StatusBadges'
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/primitives'
import { formatClock, formatRelativeTime, humanizeLabel } from '@/lib/utils'
import type { MetricsResponse, ScenarioId } from '@/types'

export function OverviewPage({
  metrics,
  connected,
  onRunScenario,
  onResetDemo,
  onInspectSession,
  onNavigate,
}: {
  metrics: MetricsResponse | null
  connected: boolean
  onRunScenario: (scenarioId: ScenarioId) => void
  onResetDemo: () => void
  onInspectSession: (sessionId: string) => void
  onNavigate: (tab: string) => void
}) {
  const chartData = (metrics?.traffic_series ?? []).map((b) => ({
    time: formatClock(b.ts),
    allowed: b.allowed,
    limited: b.limited,
  }))

  const hasTraffic = chartData.length > 0

  return (
    <div className="space-y-5">
      {/* Header banner */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[color:var(--pgc-f5edf4)]">Security Overview</h1>
          <p className="text-xs text-[color:var(--pgc-bbaebe)]">
            Privacy-first detection. Explainable decisions. Adaptive protection.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={connected ? 'safe' : 'danger'}>
            <span
              className={`h-1.5 w-1.5 rounded-full ${connected ? 'bg-[var(--pgc-86cba7)]' : 'bg-[var(--pgc-ef898d)]'}`}
            />
            {connected ? 'Backend connected' : 'Disconnected'}
          </Badge>
          {metrics?.detector.degraded && (
            <Badge variant="warning">Rules-only fallback</Badge>
          )}
          <Button size="sm" onClick={() => onRunScenario('suspicious_scraper')} disabled={!connected || metrics?.simulation.status === 'running'}>
            <Play className="h-3.5 w-3.5" aria-hidden="true" />
            Run Scenario
          </Button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Observed Sessions"
          value={metrics?.total_sessions ?? '—'}
          sublabel={`${metrics?.total_requests ?? 0} sanitized requests processed`}
          icon={<Users className="h-4 w-4" />}
          tone="primary"
        />
        <KpiCard
          label="Suspicious Sessions"
          value={metrics?.suspicious_sessions ?? '—'}
          sublabel="Medium or high risk (not proof of intent)"
          icon={<ShieldAlert className="h-4 w-4" />}
          tone="warning"
        />
        <KpiCard
          label="Active Restrictions"
          value={metrics?.active_restrictions ?? '—'}
          sublabel={`${metrics?.limited_requests ?? 0} requests returned HTTP 429`}
          icon={<Activity className="h-4 w-4" />}
          tone="danger"
        />
        <KpiCard
          label="Authorized Integrations"
          value={metrics?.authorized_integrations ?? '—'}
          sublabel="Server-side verified within quota"
          icon={<KeyRound className="h-4 w-4" />}
          tone="safe"
        />
      </div>

      {/* Prominent Scenario Control Panel */}
      <ScenarioControlPanel
        simulation={metrics?.simulation ?? null}
        onRun={onRunScenario}
        onReset={onResetDemo}
        onInspectSession={onInspectSession}
        disabled={!connected}
      />

      {/* Main Chart + Recent Decisions */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between gap-3">
            <div>
              <CardTitle>Traffic Activity</CardTitle>
              <CardDescription>
                Allowed vs. temporarily rate-limited (HTTP 429) requests across the demo store
              </CardDescription>
            </div>
            <div className="flex items-center gap-3 text-[11px] text-[color:var(--pgc-bbaebe)]">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-[var(--pgc-86cba7)]" /> Allowed
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-[var(--pgc-ef898d)]" /> Limited (429)
              </span>
            </div>
          </CardHeader>
          <CardContent>
            {hasTraffic ? (
              <div className="h-[260px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                    <defs>
                      <linearGradient id="pgAllowedGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="var(--pgc-86cba7)" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="var(--pgc-86cba7)" stopOpacity={0.02} />
                      </linearGradient>
                      <linearGradient id="pgLimitedGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="var(--pgc-ef898d)" stopOpacity={0.35} />
                        <stop offset="95%" stopColor="var(--pgc-ef898d)" stopOpacity={0.02} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid stroke="var(--pgc-47394c)" strokeDasharray="3 3" vertical={false} />
                    <XAxis
                      dataKey="time"
                      stroke="var(--pgc-8f8094)"
                      tick={{ fill: 'var(--pgc-bbaebe)', fontSize: 11 }}
                      tickLine={false}
                      axisLine={{ stroke: 'var(--pgc-47394c)' }}
                    />
                    <YAxis
                      allowDecimals={false}
                      stroke="var(--pgc-8f8094)"
                      tick={{ fill: 'var(--pgc-bbaebe)', fontSize: 11 }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'var(--pgc-231c28)',
                        borderColor: 'var(--pgc-47394c)',
                        borderRadius: '8px',
                        fontSize: '12px',
                        color: 'var(--pgc-f5edf4)',
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="allowed"
                      name="Allowed"
                      stroke="var(--pgc-86cba7)"
                      strokeWidth={2}
                      fill="url(#pgAllowedGrad)"
                    />
                    <Area
                      type="monotone"
                      dataKey="limited"
                      name="Limited (429)"
                      stroke="var(--pgc-ef898d)"
                      strokeWidth={2}
                      fill="url(#pgLimitedGrad)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="flex h-[260px] flex-col items-center justify-center rounded-lg border border-dashed border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)]/60 p-6 text-center">
                <ShieldCheck className="h-8 w-8 text-[color:var(--pgc-c7a6e8)]/70" aria-hidden="true" />
                <p className="mt-3 text-sm font-medium text-[color:var(--pgc-f5edf4)]">Waiting for traffic</p>
                <p className="mt-1 max-w-sm text-xs text-[color:var(--pgc-bbaebe)]">
                  Run any scenario above or browse the Demo Store to send real requests through the
                  PrivacyGuard AI gateway.
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="flex flex-col">
          <CardHeader className="flex flex-row items-center justify-between gap-2">
            <div>
              <CardTitle>Recent Agent Decisions</CardTitle>
              <CardDescription>Explainable actions from live backend state</CardDescription>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('activity')}
              className="inline-flex items-center gap-1 text-xs font-medium text-[color:var(--pgc-c7a6e8)] hover:text-[color:var(--pgc-dcc2f2)] cursor-pointer"
            >
              Timeline <ArrowRight className="h-3 w-3" />
            </button>
          </CardHeader>
          <CardContent className="flex-1 space-y-2.5 overflow-y-auto max-h-[290px]">
            {(metrics?.recent_decisions ?? []).length === 0 ? (
              <div className="rounded-lg border border-dashed border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)]/50 p-6 text-center text-xs text-[color:var(--pgc-bbaebe)]">
                No agent decisions recorded yet.
              </div>
            ) : (
              (metrics?.recent_decisions ?? []).slice(0, 8).map((d) => (
                <button
                  key={d.decision_id}
                  type="button"
                  onClick={() => onInspectSession(d.session_id)}
                  className="w-full rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] p-3 text-left transition-colors hover:border-[var(--pgc-c7a6e8)]/50 cursor-pointer"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono-tech text-[11px] text-[color:var(--pgc-ded1df)]">
                      {d.session_id}
                    </span>
                    <span className="text-[10px] text-[color:var(--pgc-8f8094)]">
                      {formatRelativeTime(d.timestamp)}
                    </span>
                  </div>
                  <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                    <ActionBadge action={d.action} />
                    <RiskBadge risk={d.risk_level} />
                    <span className="text-[10px] text-[color:var(--pgc-bbaebe)]">
                      {humanizeLabel(d.event_type)}
                    </span>
                  </div>
                  {d.reasons[0] && (
                    <p className="mt-1.5 line-clamp-2 text-[11px] text-[color:var(--pgc-bbaebe)]">
                      {d.reasons[0]}
                    </p>
                  )}
                </button>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
