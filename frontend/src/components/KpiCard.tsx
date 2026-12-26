import React from 'react'
import { Odometer } from '@/components/Interactive'
import { Card } from '@/components/ui/primitives'
import { cn } from '@/lib/utils'

export function KpiCard({
  label,
  value,
  sublabel,
  icon,
  tone = 'default',
}: {
  label: string
  value: string | number
  sublabel?: string
  icon: React.ReactNode
  tone?: 'default' | 'primary' | 'safe' | 'warning' | 'danger'
}) {
  const toneStyles: Record<string, string> = {
    default: 'bg-[var(--pgc-382d3d)] text-[color:var(--pgc-ded1df)] border-[var(--pgc-594761)]',
    primary: 'bg-[var(--pgc-c7a6e8)]/10 text-[color:var(--pgc-c7a6e8)] border-[var(--pgc-c7a6e8)]/25',
    safe: 'bg-[var(--pgc-86cba7)]/10 text-[color:var(--pgc-86cba7)] border-[var(--pgc-86cba7)]/25',
    warning: 'bg-[var(--pgc-e6b46d)]/10 text-[color:var(--pgc-e6b46d)] border-[var(--pgc-e6b46d)]/25',
    danger: 'bg-[var(--pgc-ef898d)]/10 text-[color:var(--pgc-ef898d)] border-[var(--pgc-ef898d)]/25',
  }

  return (
    <Card className="p-4 flex flex-col gap-3">
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-medium text-[color:var(--pgc-bbaebe)]">{label}</span>
        <div
          className={cn(
            'flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border',
            toneStyles[tone],
          )}
          aria-hidden="true"
        >
          {icon}
        </div>
      </div>
      <div>
        <div className="text-2xl font-semibold tracking-tight text-[color:var(--pgc-f5edf4)] font-mono-tech">
          <Odometer value={value} />
        </div>
        {sublabel && <p className="mt-1 text-[11px] text-[color:var(--pgc-bbaebe)]">{sublabel}</p>}
      </div>
    </Card>
  )
}
