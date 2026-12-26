import { useMemo, useState } from 'react'
import { Pause, Play, Radio, Search } from 'lucide-react'
import { ActionBadge, AuthBadge, RecoveryBadge, RiskBadge } from '@/components/StatusBadges'
import { Badge, Button, Card, Input, Select } from '@/components/ui/primitives'
import { formatRelativeTime } from '@/lib/utils'
import type { SessionSummary } from '@/types'

export function LiveTrafficPage({
  sessions,
  paused,
  onTogglePause,
  onSelectSession,
}: {
  sessions: SessionSummary[]
  paused: boolean
  onTogglePause: () => void
  onSelectSession: (sessionId: string) => void
}) {
  const [riskFilter, setRiskFilter] = useState('all')
  const [actionFilter, setActionFilter] = useState('all')
  const [search, setSearch] = useState('')

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    return sessions.filter((s) => {
      if (riskFilter !== 'all' && s.risk_level !== riskFilter) return false
      if (actionFilter !== 'all' && s.current_action !== actionFilter) return false
      if (q && !s.session_id.toLowerCase().includes(q)) return false
      return true
    })
  }, [sessions, riskFilter, actionFilter, search])

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[color:var(--pgc-f5edf4)]">Live Traffic</h1>
          <p className="text-xs text-[color:var(--pgc-bbaebe)]">
            Pseudonymous sessions observed by the gateway. Click any row to inspect evidence.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={paused ? 'warning' : 'safe'}>
            <Radio className={`h-3 w-3 ${paused ? '' : 'animate-pulse'}`} aria-hidden="true" />
            {paused ? 'Updates paused' : 'Live polling'}
          </Badge>
          <Button variant="secondary" size="sm" onClick={onTogglePause}>
            {paused ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
            {paused ? 'Resume' : 'Pause updates'}
          </Button>
        </div>
      </div>

      {/* Filter Bar */}
      <Card className="p-3.5">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[color:var(--pgc-8f8094)]"
              aria-hidden="true"
            />
            <Input
              aria-label="Search by session ID"
              placeholder="Search session ID (e.g. pgs_...)"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-9 font-mono-tech text-xs"
            />
          </div>
          <Select
            aria-label="Filter by risk level"
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
          >
            <option value="all">All risk levels</option>
            <option value="low">Low risk</option>
            <option value="medium">Medium risk</option>
            <option value="high">High risk</option>
          </Select>
          <Select
            aria-label="Filter by current action"
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
          >
            <option value="all">All actions</option>
            <option value="allow">Allow</option>
            <option value="monitor">Monitor</option>
            <option value="temp_rate_limit">Temp rate limit</option>
          </Select>
          <span className="text-xs text-[color:var(--pgc-bbaebe)] font-mono-tech">
            {filtered.length} session{filtered.length === 1 ? '' : 's'}
          </span>
        </div>
      </Card>

      {/* Table */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[var(--pgc-47394c)] bg-[var(--pgc-231c28)] text-[11px] uppercase tracking-wider text-[color:var(--pgc-bbaebe)]">
              <tr>
                <th className="px-4 py-3 font-medium">Session ID</th>
                <th className="px-4 py-3 font-medium">Requests / Rate</th>
                <th className="px-4 py-3 font-medium">Risk Level</th>
                <th className="px-4 py-3 font-medium">Authorization</th>
                <th className="px-4 py-3 font-medium">Current Action</th>
                <th className="px-4 py-3 font-medium">Lifecycle</th>
                <th className="px-4 py-3 font-medium text-right">Last Seen</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--pgc-47394c)]">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-[color:var(--pgc-bbaebe)]">
                    {sessions.length === 0
                      ? 'No sessions recorded yet. Run a traffic scenario from Overview or browse the Demo Store.'
                      : 'No sessions match the selected filters.'}
                  </td>
                </tr>
              ) : (
                filtered.map((s) => (
                  <tr
                    key={s.session_id}
                    tabIndex={0}
                    role="button"
                    onClick={() => onSelectSession(s.session_id)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault()
                        onSelectSession(s.session_id)
                      }
                    }}
                    className="transition-colors hover:bg-[var(--pgc-382d3d)]/55 cursor-pointer"
                  >
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <span className="font-mono-tech font-medium text-[color:var(--pgc-c7a6e8)]">
                          {s.session_id}
                        </span>
                        {s.is_simulated && (
                          <span className="rounded bg-[var(--pgc-382d3d)] px-1.5 py-0.5 text-[10px] text-[color:var(--pgc-bbaebe)]">
                            SIM
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 font-mono-tech text-[color:var(--pgc-f5edf4)]">
                      <span>{s.request_count} req</span>
                      <span className="ml-2 text-[color:var(--pgc-bbaebe)]">
                        ({s.requests_per_window}/win)
                      </span>
                      {s.limited_count > 0 && (
                        <span className="ml-2 text-[color:var(--pgc-ef898d)]">
                          {s.limited_count}× 429
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <RiskBadge risk={s.risk_level} />
                    </td>
                    <td className="px-4 py-3">
                      <AuthBadge status={s.auth_status} />
                    </td>
                    <td className="px-4 py-3">
                      <ActionBadge action={s.current_action} />
                    </td>
                    <td className="px-4 py-3">
                      <RecoveryBadge status={s.recovery_status} />
                    </td>
                    <td className="px-4 py-3 text-right font-mono-tech text-[color:var(--pgc-bbaebe)]">
                      {formatRelativeTime(s.last_seen)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
