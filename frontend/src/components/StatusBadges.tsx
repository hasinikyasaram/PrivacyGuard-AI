import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Eye,
  KeyRound,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  ShieldOff,
} from 'lucide-react'
import { Badge } from '@/components/ui/primitives'
import type { ActionType, AuthStatus, RecoveryStatus, RiskLevel } from '@/types'

export function RiskBadge({ risk }: { risk: RiskLevel }) {
  if (risk === 'high') {
    return (
      <Badge variant="danger">
        <ShieldAlert className="h-3 w-3" aria-hidden="true" />
        High risk
      </Badge>
    )
  }
  if (risk === 'medium') {
    return (
      <Badge variant="warning">
        <AlertTriangle className="h-3 w-3" aria-hidden="true" />
        Medium risk
      </Badge>
    )
  }
  return (
    <Badge variant="safe">
      <ShieldCheck className="h-3 w-3" aria-hidden="true" />
      Low risk
    </Badge>
  )
}

export function ActionBadge({ action }: { action: ActionType }) {
  if (action === 'temp_rate_limit') {
    return (
      <Badge variant="danger">
        <Clock className="h-3 w-3" aria-hidden="true" />
        Temp rate limit
      </Badge>
    )
  }
  if (action === 'monitor') {
    return (
      <Badge variant="warning">
        <Eye className="h-3 w-3" aria-hidden="true" />
        Monitor
      </Badge>
    )
  }
  return (
    <Badge variant="safe">
      <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
      Allow
    </Badge>
  )
}

export function AuthBadge({ status }: { status: AuthStatus }) {
  if (status === 'verified_integration') {
    return (
      <Badge variant="primary">
        <KeyRound className="h-3 w-3" aria-hidden="true" />
        Verified bot
      </Badge>
    )
  }
  if (status === 'invalid_credential') {
    return (
      <Badge variant="danger">
        <ShieldOff className="h-3 w-3" aria-hidden="true" />
        Invalid credential
      </Badge>
    )
  }
  return <Badge variant="neutral">Unverified visitor</Badge>
}

export function RecoveryBadge({ status }: { status: RecoveryStatus }) {
  if (status === 'restricted') {
    return (
      <Badge variant="danger">
        <Clock className="h-3 w-3" aria-hidden="true" />
        Restricted
      </Badge>
    )
  }
  if (status === 'expired_reassessing') {
    return (
      <Badge variant="warning">
        <RefreshCw className="h-3 w-3" aria-hidden="true" />
        Expired · Reassessing
      </Badge>
    )
  }
  if (status === 'recovered') {
    return (
      <Badge variant="safe">
        <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
        Recovered
      </Badge>
    )
  }
  return <Badge variant="neutral">Normal</Badge>
}
