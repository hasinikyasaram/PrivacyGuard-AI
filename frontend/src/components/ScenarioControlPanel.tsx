import React from 'react'
import {
  Activity,
  Bot,
  Bug,
  KeyRound,
  Loader2,
  Play,
  RefreshCw,
  RotateCcw,
  ShoppingBag,
  Zap,
} from 'lucide-react'
import { Badge, Button, Card } from '@/components/ui/primitives'
import type { ScenarioId, SimulationStatus } from '@/types'
import { cn } from '@/lib/utils'

const SCENARIO_BUTTONS: {
  id: ScenarioId
  label: string
  hint: string
  icon: React.ReactNode
  accent: string
}[] = [
  {
    id: 'normal_shopper',
    label: 'Normal Shopper',
    hint: 'Natural pauses',
    icon: <ShoppingBag className="h-4 w-4" aria-hidden="true" />,
    accent: 'hover:border-[var(--pgc-86cba7)]/50 hover:bg-[var(--pgc-86cba7)]/8',
  },
  {
    id: 'fast_shopper',
    label: 'Fast Shopper',
    hint: 'Quick varied views',
    icon: <Zap className="h-4 w-4" aria-hidden="true" />,
    accent: 'hover:border-[var(--pgc-c7a6e8)]/50 hover:bg-[var(--pgc-c7a6e8)]/8',
  },
  {
    id: 'authorized_bot',
    label: 'Authorized Bot',
    hint: 'Verified inventory key',
    icon: <KeyRound className="h-4 w-4" aria-hidden="true" />,
    accent: 'hover:border-[var(--pgc-c7a6e8)]/50 hover:bg-[var(--pgc-c7a6e8)]/8',
  },
  {
    id: 'suspicious_scraper',
    label: 'Suspicious Scraper',
    hint: 'Repetitive burst',
    icon: <Bug className="h-4 w-4" aria-hidden="true" />,
    accent: 'hover:border-[var(--pgc-ef898d)]/50 hover:bg-[var(--pgc-ef898d)]/8',
  },
  {
    id: 'recovery_test',
    label: 'Recovery Test',
    hint: '429 → expiry → calm',
    icon: <RefreshCw className="h-4 w-4" aria-hidden="true" />,
    accent: 'hover:border-[var(--pgc-e6b46d)]/50 hover:bg-[var(--pgc-e6b46d)]/8',
  },
]

export function ScenarioControlPanel({
  simulation,
  onRun,
  onReset,
  onInspectSession,
  disabled,
}: {
  simulation: SimulationStatus | null
  onRun: (scenarioId: ScenarioId) => void
  onReset: () => void
  onInspectSession: (sessionId: string) => void
  disabled?: boolean
}) {
  const isRunning = simulation?.status === 'running'
  const pct =
    simulation && simulation.total_steps > 0
      ? Math.min(100, Math.round((simulation.completed_steps / simulation.total_steps) * 100))
      : 0

  return (
    <Card className="p-4 sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-[color:var(--pgc-c7a6e8)]" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-[color:var(--pgc-f5edf4)]">Interactive Traffic Simulator</h2>
            <Badge variant="primary">Simulated traffic only</Badge>
          </div>
          <p className="mt-1 text-xs text-[color:var(--pgc-bbaebe)]">
            Sends bounded requests through the local protected demo store endpoints — never external websites.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={onReset}
          disabled={isRunning || disabled}
          title="Clear demo telemetry and enforcement state (operator only)"
        >
          <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
          Reset Demo
        </Button>
      </div>

      <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
        {SCENARIO_BUTTONS.map((s) => {
          const active = isRunning && simulation?.scenario_id === s.id
          return (
            <button
              key={s.id}
              type="button"
              onClick={() => onRun(s.id)}
              disabled={isRunning || disabled}
              className={cn(
                'group flex items-start gap-2.5 rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] p-3 text-left transition-colors cursor-pointer disabled:opacity-55 disabled:cursor-not-allowed',
                s.accent,
                active && 'border-[var(--pgc-c7a6e8)] bg-[var(--pgc-c7a6e8)]/10',
              )}
            >
              <div className="mt-0.5 text-[color:var(--pgc-bbaebe)] group-hover:text-[color:var(--pgc-f5edf4)]">
                {active ? <Loader2 className="h-4 w-4 animate-spin text-[color:var(--pgc-c7a6e8)]" /> : s.icon}
              </div>
              <div className="min-w-0">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-[color:var(--pgc-f5edf4)]">
                  {s.label}
                </div>
                <div className="mt-0.5 text-[11px] text-[color:var(--pgc-bbaebe)]">{s.hint}</div>
              </div>
              {!active && (
                <Play
                  className="ml-auto mt-0.5 h-3 w-3 shrink-0 text-[color:var(--pgc-68586d)] group-hover:text-[color:var(--pgc-c7a6e8)]"
                  aria-hidden="true"
                />
              )}
            </button>
          )
        })}
      </div>

      {simulation && simulation.status !== 'idle' && (
        <div className="mt-4 rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] p-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-2">
              <Activity
                className={cn(
                  'h-3.5 w-3.5',
                  isRunning
                    ? 'text-[color:var(--pgc-c7a6e8)] animate-pulse'
                    : simulation.status === 'error'
                      ? 'text-[color:var(--pgc-ef898d)]'
                      : 'text-[color:var(--pgc-86cba7)]',
                )}
                aria-hidden="true"
              />
              <span className="font-medium text-[color:var(--pgc-f5edf4)]">{simulation.message}</span>
            </div>
            <div className="flex flex-wrap items-center gap-2 font-mono-tech text-[11px]">
              <span className="text-[color:var(--pgc-86cba7)]">{simulation.allowed_responses} allowed</span>
              <span className="text-[color:var(--pgc-ef898d)]">{simulation.limited_responses} limited (429)</span>
              {simulation.last_retry_after != null && (
                <span className="text-[color:var(--pgc-e6b46d)]">Retry-After: {simulation.last_retry_after}s</span>
              )}
              {simulation.session_id && (
                <button
                  type="button"
                  onClick={() => onInspectSession(simulation.session_id!)}
                  className="underline decoration-[var(--pgc-c7a6e8)]/50 underline-offset-2 text-[color:var(--pgc-c7a6e8)] hover:text-[color:var(--pgc-dcc2f2)] cursor-pointer"
                >
                  Inspect {simulation.session_id.slice(0, 12)}…
                </button>
              )}
            </div>
          </div>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-[var(--pgc-382d3d)]">
            <div
              className={cn(
                'h-full transition-all duration-300',
                simulation.status === 'error'
                  ? 'bg-[var(--pgc-ef898d)]'
                  : simulation.limited_responses > 0
                    ? 'bg-[var(--pgc-e6b46d)]'
                    : 'bg-[var(--pgc-c7a6e8)]',
              )}
              style={{ width: `${Math.max(isRunning ? 8 : 0, pct)}%` }}
            />
          </div>
        </div>
      )}
    </Card>
  )
}
