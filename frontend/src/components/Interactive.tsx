import { useEffect, useState } from 'react'
import { Moon, Sun } from 'lucide-react'

export type Theme = 'light' | 'dark'

export function getInitialTheme(): Theme {
  try {
    const saved = localStorage.getItem('privacyguard-theme')
    if (saved === 'light' || saved === 'dark') return saved
  } catch { /* Storage can be unavailable in private browsing. */ }
  return window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'
}

export function ThemeToggle({ theme, onToggle }: { theme: Theme; onToggle: () => void }) {
  return <button type="button" className="theme-toggle" onClick={onToggle}
    aria-label={'Switch to ' + (theme === 'dark' ? 'light' : 'dark') + ' mode'}
    title={'Switch to ' + (theme === 'dark' ? 'light' : 'dark') + ' mode'}>
    {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
    <span>{theme === 'dark' ? 'Light' : 'Dark'}</span>
  </button>
}

export function Odometer({ value }: { value: string | number }) {
  const text = String(value)
  const [shown, setShown] = useState(false)
  useEffect(() => {
    const frame = requestAnimationFrame(() => setShown(true))
    return () => cancelAnimationFrame(frame)
  }, [])
  return <span className="odometer" aria-label={text}>
    <span aria-hidden="true">{Array.from(text).map((char, index) =>
      /[0-9]/.test(char)
        ? <span className="odometer-digit" key={index}>
            <span className="odometer-reel" style={{ transform: 'translateY(-' + (shown ? Number(char) : 0) + 'em)' }}>
              {Array.from({ length: 10 }, (_, n) => <span key={n}>{n}</span>)}
            </span>
          </span>
        : <span className="odometer-punctuation" key={index}>{char}</span>
    )}</span>
  </span>
}

export function DrawCheck() {
  return <svg className="draw-check" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
    <path d="M4 12.5 9.5 18 20 6" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
}
