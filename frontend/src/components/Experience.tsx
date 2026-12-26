import { useEffect, useRef, useState } from 'react'
import {
  Activity, ArrowDown, ArrowRight, BarChart3, Fingerprint,
  KeyRound, LayoutDashboard, LockKeyhole, Radio, SearchCode, ShieldCheck,
  ShoppingBag, X,
} from 'lucide-react'
import { ThemeToggle, type Theme } from '@/components/Interactive'

export type SectionId = 'overview' | 'traffic' | 'investigations' | 'activity' | 'privacy' | 'evaluation'
export type Destination = SectionId | 'store'

export const sections = [
  { id: 'overview', title: 'Security Overview', icon: LayoutDashboard, number: '01', color: 'iris',
    description: 'See traffic health, active restrictions and the agent’s latest decisions in one place.' },
  { id: 'traffic', title: 'Live Traffic', icon: Radio, number: '02', color: 'teal',
    description: 'Explore recent sessions, filter by risk and pause updates to inspect activity.' },
  { id: 'investigations', title: 'Investigations', icon: SearchCode, number: '03', color: 'amber',
    description: 'Inspect behavioral evidence, model scores and restrictions for a selected session.' },
  { id: 'activity', title: 'Agent Activity', icon: Activity, number: '04', color: 'rose',
    description: 'Follow the agent’s decisions from observation through enforcement and recovery.' },
  { id: 'privacy', title: 'Privacy Center', icon: Fingerprint, number: '05', color: 'teal',
    description: 'Review collected fields, retention settings and the results of privacy checks.' },
  { id: 'evaluation', title: 'Evaluation', icon: BarChart3, number: '06', color: 'iris',
    description: 'Compare detection methods using measured results from the held-out synthetic test set.' },
] as const

export function Brand({ compact = false }: { compact?: boolean }) {
  return <span className={compact ? 'pg-brand compact' : 'pg-brand'}>
    <span className="pg-brand-mark"><LockKeyhole size={compact ? 19 : 23} strokeWidth={1.8} /></span>
    <span>PrivacyGuard <b>AI</b></span>
  </span>
}

function HeroEmblem() {
  return <div className="hero-emblem" aria-hidden="true">
    <div className="emblem-halo halo-one" /><div className="emblem-halo halo-two" />
    <div className="emblem-core"><LockKeyhole strokeWidth={1.5} /></div>
  </div>
}

export function useEdgeStretch(ref: React.RefObject<HTMLElement | null>) {
  useEffect(() => {
    const el = ref.current
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    let start = 0
    const begin = (e: TouchEvent) => { start = e.touches[0].clientX }
    const move = (e: TouchEvent) => {
      const delta = e.touches[0].clientX - start
      const atStart = el.scrollLeft <= 1
      const atEnd = el.scrollLeft + el.clientWidth >= el.scrollWidth - 1
      if ((atStart && delta > 0) || (atEnd && delta < 0)) {
        el.classList.add('stretching')
        el.style.setProperty('--edge-shift', Math.max(-22, Math.min(22, delta * .16)) + 'px')
      } else {
        el.classList.remove('stretching')
        el.style.setProperty('--edge-shift', '0px')
      }
    }
    const end = () => { el.classList.remove('stretching'); el.style.setProperty('--edge-shift', '0px') }
    el.addEventListener('touchstart', begin, { passive: true })
    el.addEventListener('touchmove', move, { passive: true })
    el.addEventListener('touchend', end); el.addEventListener('touchcancel', end)
    return () => {
      el.removeEventListener('touchstart', begin); el.removeEventListener('touchmove', move)
      el.removeEventListener('touchend', end); el.removeEventListener('touchcancel', end)
    }
  }, [ref])
}

export function PreviewRail({ onPreview }: { onPreview: (id: SectionId) => void }) {
  const rail = useRef<HTMLDivElement>(null)
  useEdgeStretch(rail)
  useEffect(() => {
    const el = rail.current
    if (!el) return
    let frame = 0
    const update = () => {
      const center = el.scrollLeft + el.clientWidth / 2
      Array.from(el.children).forEach(child => {
        const tile = child as HTMLElement
        const distance = (tile.offsetLeft + tile.offsetWidth / 2 - center) / Math.max(el.clientWidth / 2, 1)
        const depth = Math.min(Math.abs(distance), 1.8)
        tile.style.setProperty('--tilt', Math.max(-9, Math.min(9, -distance * 7)) + 'deg')
        tile.style.setProperty('--depth-scale', String(1 - Math.min(depth * 0.025, 0.045)))
        tile.style.setProperty('--depth-opacity', String(1 - Math.min(depth * 0.09, 0.16)))
      })
    }
    const schedule = () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(update) }
    update()
    el.addEventListener('scroll', schedule, { passive: true })
    const observer = new ResizeObserver(schedule)
    observer.observe(el)
    return () => { cancelAnimationFrame(frame); el.removeEventListener('scroll', schedule); observer.disconnect() }
  }, [])
  const scroll = (direction: number) => {
    const el = rail.current
    if (!el) return
    el.scrollBy({ left: direction * Math.max(220, el.clientWidth * 0.72),
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' })
  }
  return <div className="preview-rail-wrap">
    <div className="rail-heading">
      <div><span className="eyebrow">EXPLORE THE CONSOLE</span><h2>Workspaces &amp; tools</h2></div>
      <div className="rail-controls">
        <button aria-label="Scroll previews left" onClick={() => scroll(-1)}>‹</button>
        <button aria-label="Scroll previews right" onClick={() => scroll(1)}>›</button>
      </div>
    </div>
    <div className="preview-rail" ref={rail}>
      {sections.map(({ id, title, icon: Icon, number, color, description }) =>
        <button key={id} className={'preview-tile ' + color} onClick={() => onPreview(id)}>
          <span className="tile-art"><Icon size={28} strokeWidth={1.5} /><span>{number}</span></span>
          <strong>{title}</strong><small>{description}</small>
          <span className="tile-link">Preview <ArrowRight size={14} /></span>
        </button>
      )}
    </div>
  </div>
}

export function Landing({ onLogin, onStore, onJudge, onPreview, theme, onToggleTheme, signedIn }: {
  onLogin: () => void; onStore: () => void; onJudge: () => void; onPreview: (id: SectionId) => void
  theme: Theme; onToggleTheme: () => void; signedIn: boolean
}) {
  return <div className="landing" onPointerMove={e => {
    if (e.pointerType === 'touch' || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const rect = e.currentTarget.getBoundingClientRect()
    e.currentTarget.style.setProperty('--cursor-x', (e.clientX - rect.left) + 'px')
    e.currentTarget.style.setProperty('--cursor-y', (e.clientY - rect.top) + 'px')
    e.currentTarget.style.setProperty('--cursor-visible', '1')
  }} onPointerLeave={e => e.currentTarget.style.setProperty('--cursor-visible', '0')}>
    <div className="landing-theme"><ThemeToggle theme={theme} onToggle={onToggleTheme} /></div>
    <section className="landing-hero" aria-label="PrivacyGuard AI welcome">
      <div className="hero-reveal" aria-hidden="true" />
      <div className="hero-breathing-space" aria-hidden="true" />
      <div className="hero-title-block">
        <HeroEmblem />
        <h1 className="typed-title"><span>PrivacyGuard AI</span></h1>
      </div>
      <div className="hero-about">
        <span className="eyebrow">ABOUT THE APP</span>
        <div className="hero-lines">
          <p>Detect suspicious automation with minimal data.</p>
          <p>Explore evidence and watch the agent respond.</p>
          <p>Protect your store with reversible decisions.</p>
        </div>
      </div>
      <div className="hero-actions">
        <button className="pg-primary" onClick={onLogin}><KeyRound size={18} /> {signedIn ? 'Open Operator Console' : 'Operator Sign In'}</button>
        <button className="pg-secondary" onClick={onStore}><ShoppingBag size={18} /> Browse Demo Store</button>
        <button className="pg-secondary judge-entry" onClick={onJudge}><ShieldCheck size={18} /> Try as Judge</button>
      </div>
      <a className="scroll-cue" href="#explore"><ArrowDown size={15} /> Scroll to explore</a>
    </section>
    <section className="landing-explore" id="explore"><PreviewRail onPreview={onPreview} /></section>
  </div>
}

export function PreviewDialog({ id, authenticated, onClose, onOpen }: {
  id: SectionId | null; authenticated: boolean; onClose: () => void; onOpen: (id: SectionId) => void
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const item = sections.find(s => s.id === id)
  useEffect(() => {
    const dialog = ref.current
    if (id && dialog && !dialog.open) dialog.showModal()
    if (!id && dialog?.open) dialog.close()
  }, [id])
  return <dialog ref={ref} className="preview-dialog" onCancel={onClose}
    onClick={e => { if (e.target === e.currentTarget) onClose() }}>
    {item && <div className={'preview-dialog-body ' + item.color}>
      <div className="dialog-top"><span className="eyebrow">WORKSPACE {item.number}</span>
        <button className="icon-button" onClick={onClose} aria-label="Close preview"><X size={18} /></button></div>
      <div className="dialog-art"><item.icon size={36} strokeWidth={1.5} /></div>
      <h2>{item.title}</h2><p>{item.description}</p>
      <button className="pg-primary" onClick={() => onOpen(item.id)}>
        {authenticated ? <ArrowRight size={17} /> : <KeyRound size={17} />}
        {authenticated ? 'Open workspace' : 'Sign in to open'}
      </button>
    </div>}
  </dialog>
}

export function WorkspaceHeader({ authenticated, connected, onHome, onLogin, onLogout, onStore, search, theme, onToggleTheme }: {
  authenticated: boolean; connected: boolean; onHome: () => void; onLogin: () => void
  onLogout: () => void; onStore: () => void; search?: React.ReactNode; theme: Theme; onToggleTheme: () => void
}) {
  return <header className="workspace-header">
    <button className="brand-button" onClick={onHome} aria-label="PrivacyGuard home"><Brand compact /></button>
    {search}
    <div className="header-actions">
      <ThemeToggle theme={theme} onToggle={onToggleTheme} />
      <span className={'connection-pill ' + (connected ? 'online' : '')}><span className="status-dot" />{connected ? 'Connected' : 'Offline'}</span>
      <button className="pg-secondary header-btn" onClick={onStore}><ShoppingBag size={16} /> Demo Store</button>
      {authenticated ? <>
        
        <button className="pg-secondary header-btn" onClick={onLogout}>Sign out</button>
      </> : <button className="pg-primary header-btn" onClick={onLogin}><KeyRound size={16} /> Sign in</button>}
    </div>
  </header>
}

export function WorkspaceSection({ id, children }: { id: SectionId; children: React.ReactNode }) {
  const item = sections.find(s => s.id === id)!
  const [visible, setVisible] = useState(false)
  const ref = useRef<HTMLElement>(null)
  useEffect(() => {
    const node = ref.current
    if (!node) return
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) { setVisible(true); observer.disconnect() }
    }, { threshold: 0.02 })
    observer.observe(node)
    return () => observer.disconnect()
  }, [])
  return <section id={'workspace-' + id} ref={ref} className={'workspace-section ' + item.color + (visible ? ' entered' : '')}>
    <div className="section-marker"><span>{item.number}</span><span>{item.title}</span></div>
    {children}
  </section>
}

export function ProtectionMark() { return <ShieldCheck size={17} /> }
