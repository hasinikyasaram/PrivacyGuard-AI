import {
  CheckCircle2,
  Database,
  EyeOff,
  Lock,
  ShieldCheck,
  Trash2,
} from 'lucide-react'
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/primitives'
import { formatClock, formatRelativeTime } from '@/lib/utils'
import type { PrivacyStatusResponse } from '@/types'

export function PrivacyCenterPage({
  privacy,
  onRunCleanup,
  cleaning,
}: {
  privacy: PrivacyStatusResponse | null
  onRunCleanup: () => Promise<void>
  cleaning: boolean
}) {
  if (!privacy) {
    return (
      <Card className="p-8 text-center text-xs text-[color:var(--pgc-bbaebe)]">
        Loading privacy configuration and verification results…
      </Card>
    )
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[color:var(--pgc-f5edf4)]">Privacy Center</h1>
          <p className="text-xs text-[color:var(--pgc-bbaebe)]">
            Strict allowlist telemetry minimization, short-lived pseudonymous IDs, and retention expiry.
          </p>
        </div>
        <Button size="sm" onClick={onRunCleanup} disabled={cleaning}>
          <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
          {cleaning ? 'Cleaning…' : 'Run Cleanup'}
        </Button>
      </div>

      {/* Live Privacy Verification Result */}
      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-[var(--pgc-86cba7)]/30 bg-[var(--pgc-86cba7)]/10 text-[color:var(--pgc-86cba7)]">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-semibold text-[color:var(--pgc-f5edf4)]">
                  Allowlist Filter Self-Check
                </h2>
                <Badge variant={privacy.verification.passed ? 'safe' : 'danger'}>
                  <CheckCircle2 className="h-3 w-3" />
                  {privacy.verification.passed ? 'Verified Pass' : 'Check Failed'}
                </Badge>
              </div>
              <p className="mt-1 text-xs text-[color:var(--pgc-bbaebe)]">
                Active probe injected IP, email, password, Bearer token, request body, device fingerprint,
                full URL with query params, and Cookie/User-Agent headers:{' '}
                <strong className="text-[color:var(--pgc-f5edf4)]">
                  {privacy.verification.dropped_count} forbidden field(s) dropped
                </strong>
                , {privacy.verification.leaked_keys.length} leaked.
              </p>
            </div>
          </div>
          <Badge variant="primary">Access logs sanitized</Badge>
        </div>
      </Card>

      {/* Collected vs Excluded */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-[color:var(--pgc-86cba7)]">
              <Lock className="h-4 w-4" />
              Fields Collected (Allowlist Only)
            </CardTitle>
            <CardDescription>
              Only these fields may cross the privacy filter into scoring
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <div className="text-[11px] font-medium uppercase tracking-wider text-[color:var(--pgc-bbaebe)]">
                Raw Sanitized Event Allowlist
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {privacy.collected_event_fields.map((f) => (
                  <code
                    key={f}
                    className="rounded-md border border-[var(--pgc-86cba7)]/30 bg-[var(--pgc-86cba7)]/8 px-2 py-1 font-mono-tech text-[11px] text-[color:var(--pgc-86cba7)]"
                  >
                    {f}
                  </code>
                ))}
              </div>
            </div>
            <div>
              <div className="text-[11px] font-medium uppercase tracking-wider text-[color:var(--pgc-bbaebe)]">
                Persisted Session Summary Schema
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {privacy.collected_summary_fields.map((f) => (
                  <code
                    key={f}
                    className="rounded-md border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] px-2 py-0.5 font-mono-tech text-[10px] text-[color:var(--pgc-ded1df)]"
                  >
                    {f}
                  </code>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-[color:var(--pgc-ef898d)]">
              <EyeOff className="h-4 w-4" />
              Fields Explicitly Excluded
            </CardTitle>
            <CardDescription>
              Dropped unconditionally at the gateway — never stored or logged
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-1.5">
              {privacy.excluded_fields.map((f) => (
                <code
                  key={f}
                  className="rounded-md border border-[var(--pgc-ef898d)]/25 bg-[var(--pgc-ef898d)]/8 px-2 py-1 font-mono-tech text-[11px] text-[color:var(--pgc-ef898d)]"
                >
                  {f}
                </code>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Retention Policy & Storage */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Retention Policy & Cleanup</CardTitle>
            <CardDescription>
              Automatic expiry of inactive and long-lived pseudonymous records
            </CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3 text-xs">
            {[
              { label: 'Inactivity TTL', value: `${privacy.retention.inactivity_ttl_minutes} minutes` },
              { label: 'Max Lifetime', value: `${privacy.retention.max_lifetime_minutes} minutes` },
              {
                label: 'Last Cleanup Run',
                value: privacy.retention.last_cleanup_at
                  ? `${formatClock(privacy.retention.last_cleanup_at)} (${formatRelativeTime(privacy.retention.last_cleanup_at)})`
                  : 'Not yet triggered',
              },
              {
                label: 'Expired Records Deleted',
                value: `${privacy.retention.total_deleted_sessions} sessions · ${privacy.retention.total_deleted_decisions} decisions`,
              },
              { label: 'Last Run Deleted', value: `${privacy.retention.last_deleted_sessions} sessions` },
              { label: 'Cleanup Interval', value: `Every ${privacy.retention.cleanup_interval_seconds}s` },
            ].map((item) => (
              <div key={item.label} className="rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] p-3">
                <div className="text-[10px] uppercase tracking-wider text-[color:var(--pgc-bbaebe)]">
                  {item.label}
                </div>
                <div className="mt-1 font-mono-tech font-semibold text-[color:var(--pgc-f5edf4)]">
                  {item.value}
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Database className="h-4 w-4 text-[color:var(--pgc-c7a6e8)]" />
              Storage Backend & Known Limitations
            </CardTitle>
            <CardDescription>
              Active adapter: <span className="font-mono-tech text-[color:var(--pgc-ded1df)]">{privacy.storage.backend}</span>
              {privacy.storage.supabase_configured
                ? privacy.storage.supabase_connected
                  ? ' (Supabase synced)'
                  : ' (Supabase error)'
                : ' (Local SQLite default — no cloud account needed)'}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {privacy.storage.last_error && (
              <div className="rounded-lg border border-[var(--pgc-ef898d)]/35 bg-[var(--pgc-ef898d)]/10 px-3 py-2 text-xs text-[color:var(--pgc-ef898d)]">
                Storage error: {privacy.storage.last_error}
              </div>
            )}
            <ul className="space-y-2 text-xs text-[color:var(--pgc-ded1df)] list-disc pl-4 leading-relaxed">
              {privacy.notes.map((note, idx) => (
                <li key={idx}>{note}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
