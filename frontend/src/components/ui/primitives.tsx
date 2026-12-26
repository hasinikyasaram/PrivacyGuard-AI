import React from 'react'
import { cn } from '@/lib/utils'

export function Card({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        'rounded-xl border border-[var(--pgc-47394c)] bg-[var(--pgc-2c2432)] text-[color:var(--pgc-f5edf4)]',
        className,
      )}
      {...props}
    />
  )
}

export function CardHeader({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('flex flex-col gap-1 px-5 pt-5 pb-3', className)} {...props} />
}

export function CardTitle({ className, ...props }: React.HTMLAttributes<HTMLHeadingElement>) {
  return <h3 className={cn('text-sm font-semibold tracking-tight text-[color:var(--pgc-f5edf4)]', className)} {...props} />
}

export function CardDescription({ className, ...props }: React.HTMLAttributes<HTMLParagraphElement>) {
  return <p className={cn('text-xs text-[color:var(--pgc-bbaebe)]', className)} {...props} />
}

export function CardContent({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('px-5 pb-5', className)} {...props} />
}

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'default' | 'secondary' | 'outline' | 'ghost' | 'danger'
  size?: 'sm' | 'md' | 'lg'
}

export function Button({
  className,
  variant = 'default',
  size = 'md',
  type = 'button',
  ...props
}: ButtonProps) {
  const variants: Record<string, string> = {
    default:
      'bg-[var(--pgc-c7a6e8)] text-[color:var(--pg-on-accent)] font-semibold hover:bg-[var(--pgc-dcc2f2)] border border-transparent shadow-sm',
    secondary:
      'bg-[var(--pgc-382d3d)] text-[color:var(--pgc-f5edf4)] border border-[var(--pgc-514057)] hover:bg-[var(--pgc-403146)]',
    outline:
      'bg-transparent text-[color:var(--pgc-f5edf4)] border border-[var(--pgc-47394c)] hover:bg-[var(--pgc-382d3d)]',
    ghost:
      'bg-transparent text-[color:var(--pgc-bbaebe)] hover:text-[color:var(--pgc-f5edf4)] hover:bg-[var(--pgc-382d3d)]/60 border border-transparent',
    danger:
      'bg-[var(--pgc-ef898d)]/15 text-[color:var(--pgc-ef898d)] border border-[var(--pgc-ef898d)]/35 hover:bg-[var(--pgc-ef898d)]/25 font-medium',
  }
  const sizes: Record<string, string> = {
    sm: 'h-8 px-3 text-xs rounded-lg gap-1.5',
    md: 'h-9 px-3.5 text-sm rounded-lg gap-2',
    lg: 'h-10 px-4 text-sm rounded-lg gap-2',
  }
  return (
    <button
      type={type}
      className={cn(
        'inline-flex items-center justify-center whitespace-nowrap transition-colors disabled:opacity-50 disabled:pointer-events-none cursor-pointer',
        variants[variant],
        sizes[size],
        className,
      )}
      {...props}
    />
  )
}

export function Badge({
  className,
  variant = 'neutral',
  ...props
}: React.HTMLAttributes<HTMLSpanElement> & {
  variant?: 'neutral' | 'primary' | 'safe' | 'warning' | 'danger'
}) {
  const variants: Record<string, string> = {
    neutral: 'bg-[var(--pgc-382d3d)] text-[color:var(--pgc-ded1df)] border-[var(--pgc-594761)]',
    primary: 'bg-[var(--pgc-c7a6e8)]/12 text-[color:var(--pgc-c7a6e8)] border-[var(--pgc-c7a6e8)]/30',
    safe: 'bg-[var(--pgc-86cba7)]/12 text-[color:var(--pgc-86cba7)] border-[var(--pgc-86cba7)]/30',
    warning: 'bg-[var(--pgc-e6b46d)]/12 text-[color:var(--pgc-e6b46d)] border-[var(--pgc-e6b46d)]/30',
    danger: 'bg-[var(--pgc-ef898d)]/12 text-[color:var(--pgc-ef898d)] border-[var(--pgc-ef898d)]/30',
  }
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium whitespace-nowrap',
        variants[variant],
        className,
      )}
      {...props}
    />
  )
}

export function Input({ className, ...props }: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        'h-9 w-full rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] px-3 text-sm text-[color:var(--pgc-f5edf4)] placeholder:text-[color:var(--pgc-8f8094)] focus:border-[var(--pgc-c7a6e8)] focus:outline-none',
        className,
      )}
      {...props}
    />
  )
}

export function Select({ className, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn(
        'h-9 rounded-lg border border-[var(--pgc-47394c)] bg-[var(--pgc-19151d)] px-3 text-xs text-[color:var(--pgc-f5edf4)] focus:border-[var(--pgc-c7a6e8)] focus:outline-none cursor-pointer',
        className,
      )}
      {...props}
    />
  )
}
