import React, { useState } from 'react'
import { KeyRound, Lock, X } from 'lucide-react'
import { Button, Card, Input } from '@/components/ui/primitives'
import { ApiError } from '@/services/api'

export function OperatorLoginModal({
  open,
  onClose,
  onSubmit,
  reason,
}: {
  open: boolean
  onClose: () => void
  onSubmit: (token: string) => Promise<void>
  reason?: string
}) {
  const [token, setToken] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!open) return null

  const handleFormSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!token.trim()) return
    setSubmitting(true)
    setError(null)
    try {
      await onSubmit(token.trim())
      setToken('')
      onClose()
    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        setError(
          `Too many failed login attempts. Please wait ${err.retryAfter ?? 60}s before retrying.`,
        )
      } else {
        setError(err instanceof Error ? err.message : 'Authentication failed.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="operator-login-title"
    >
      <Card className="w-full max-w-md border-[var(--pgc-594761)] bg-[var(--pgc-2c2432)] p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--pgc-c7a6e8)]/30 bg-[var(--pgc-c7a6e8)]/10 text-[color:var(--pgc-c7a6e8)]">
              <Lock className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <h2 id="operator-login-title" className="text-base font-semibold text-[color:var(--pgc-f5edf4)]">
                Operator Authentication
              </h2>
              <p className="text-xs text-[color:var(--pgc-bbaebe)]">
                Required for security telemetry, simulations, revocations, cleanup, and reset
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close operator sign-in dialog"
            className="rounded-md p-1 text-[color:var(--pgc-bbaebe)] hover:bg-[var(--pgc-382d3d)] hover:text-[color:var(--pgc-f5edf4)] cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {reason && (
          <div className="mt-4 rounded-lg border border-[var(--pgc-c7a6e8)]/25 bg-[var(--pgc-c7a6e8)]/8 px-3 py-2 text-xs text-[color:var(--pgc-ded1df)]">
            {reason}
          </div>
        )}

        <form onSubmit={handleFormSubmit} className="mt-4 space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="operator-token-input" className="text-xs font-medium text-[color:var(--pgc-ded1df)]">
              Operator Token
            </label>
            <Input
              id="operator-token-input"
              type="password"
              autoComplete="off"
              placeholder="Enter operator token"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              autoFocus
            />
            <p className="text-[11px] leading-relaxed text-[color:var(--pgc-bbaebe)]">
              No operator credentials are embedded in the frontend bundle. Enter your
              server-configured operator access token to unlock telemetry and controls.
            </p>
          </div>

          {error && (
            <div
              role="alert"
              className="rounded-lg border border-[var(--pgc-ef898d)]/35 bg-[var(--pgc-ef898d)]/10 px-3 py-2 text-xs text-[color:var(--pgc-ef898d)]"
            >
              {error}
            </div>
          )}

          <div className="flex items-center justify-end gap-2 pt-1">
            <Button variant="ghost" onClick={onClose} disabled={submitting}>
              Cancel
            </Button>
            <Button type="submit" disabled={submitting || !token.trim()}>
              <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
              {submitting ? 'Verifying…' : 'Sign in as Operator'}
            </Button>
          </div>
        </form>
      </Card>
    </div>
  )
}
