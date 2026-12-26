import { useEffect, useRef, useState } from 'react'
import { ArrowRight, BookOpen, Check, ChevronDown, Clipboard, FileDown, FileText, Search, Sparkles, X } from 'lucide-react'
import { sections, useEdgeStretch, type SectionId } from '@/components/Experience'
import type { MetricsResponse, SessionSummary } from '@/types'
import { buildFindings, exportFindings, type ExportFormat } from '@/lib/findings'

export function WorkspacePicker({ active, onSelect }: { active: SectionId | null; onSelect: (id: SectionId) => void }) {
  const grid = useRef<HTMLDivElement>(null)
  useEdgeStretch(grid)
  return <nav className="workspace-picker" aria-label="Security workspaces">
    <div className="picker-label"><span className="eyebrow">WORKSPACE SELECTOR</span><span>Choose a workspace to focus</span></div>
    <div className="picker-grid" ref={grid}>
      {sections.map(({ id, title, icon: Icon, number, color, description }) =>
        <button key={id} className={'picker-card ' + color + (active === id ? ' selected' : '')}
          aria-current={active === id ? 'page' : undefined} onClick={() => onSelect(id)}>
          <span className="picker-icon"><Icon size={22} /></span>
          <span className="picker-copy"><strong>{title}</strong><small>{description}</small></span>
          <span className="picker-number">{number}</span>
        </button>)}
    </div>
  </nav>
}

export function ConsoleSearch({ sessions, onSelect, onSession }: {
  sessions: SessionSummary[]; onSelect: (id: SectionId) => void; onSession: (id: string) => void
}) {
  const [query, setQuery] = useState('')
  const [open, setOpen] = useState(false)
  const [index, setIndex] = useState(0)
  const root = useRef<HTMLDivElement>(null)
  const q = query.trim().toLowerCase()
  const keywords: Record<SectionId, string> = {
    overview: 'dashboard metrics scenario simulator security',
    traffic: 'requests sessions live risk traffic',
    investigations: 'evidence anomaly score session restrictions investigate',
    activity: 'decisions timeline agent actions recovery',
    privacy: 'retention data cleanup fields privacy',
    evaluation: 'model precision recall accuracy performance test',
  }
  const results: { label: string; detail: string; run: () => void }[] = q ? [
    ...sections.filter(s => (s.title + ' ' + s.description + ' ' + keywords[s.id]).toLowerCase().includes(q))
      .map(s => ({ label: s.title, detail: 'Workspace', run: () => onSelect(s.id) })),
    ...sessions.filter(s => s.session_id.toLowerCase().includes(q)).slice(0, 5)
      .map(s => ({ label: s.session_id, detail: 'Session investigation', run: () => onSession(s.session_id) })),
  ] : []
  const choose = (i: number) => {
    if (!results[i]) return
    results[i].run(); setQuery(''); setOpen(false); setIndex(0)
  }
  useEffect(() => {
    const outside = (e: PointerEvent) => { if (!root.current?.contains(e.target as Node)) setOpen(false) }
    document.addEventListener('pointerdown', outside)
    return () => document.removeEventListener('pointerdown', outside)
  }, [])
  return <div className="console-search" ref={root}>
    <label><Search size={17} /><input aria-label="Search workspaces or session IDs" placeholder="Search workspaces or sessions"
      value={query} onFocus={() => setOpen(true)} onChange={e => { setQuery(e.target.value); setIndex(0); setOpen(true) }}
      onKeyDown={e => {
        if (e.key === 'Escape') setOpen(false)
        if (e.key === 'ArrowDown') { e.preventDefault(); setIndex(i => Math.min(i + 1, results.length - 1)) }
        if (e.key === 'ArrowUp') { e.preventDefault(); setIndex(i => Math.max(0, i - 1)) }
        if (e.key === 'Enter') { e.preventDefault(); choose(Math.max(0, index)) }
      }} /></label>
    {open && q && <div className="search-results" aria-label="Search results">
      {results.length ? results.map((r, i) => <button key={r.label} className={i === index ? 'highlight' : ''}
        onMouseEnter={() => setIndex(i)} onClick={() => choose(i)}><span>{r.label}<small>{r.detail}</small></span><ArrowRight size={15} /></button>)
        : <p>No matching workspaces or loaded sessions.</p>}
    </div>}
  </div>
}

export function FindingsPanel({ metrics, sessions }: { metrics: MetricsResponse | null; sessions: SessionSummary[] }) {
  const findings = buildFindings(metrics, sessions)
  const [guide, setGuide] = useState(false)
  const [exportOpen, setExportOpen] = useState(false)
  const [message, setMessage] = useState('')
  const closeRef = useRef<HTMLButtonElement>(null)
  const copy = async () => {
    try { await navigator.clipboard.writeText(findings.join('\n')); setMessage('Findings copied.') }
    catch { setMessage('Clipboard unavailable. Select and copy the findings above.') }
    setExportOpen(false)
  }
  const save = (format: ExportFormat) => {
    try { exportFindings(format, findings); setMessage(format.toUpperCase() + ' report downloaded.') }
    catch { setMessage('The report could not be exported.') }
    setExportOpen(false)
  }
  return <aside className="findings-panel">
    <div className="findings-head"><span className="picker-icon"><Sparkles size={21} /></span>
      <div><span className="eyebrow">AUTOMATED ANALYSIS</span><h2>Findings &amp; interpretation</h2></div>
      <div className="export-wrap">
        <button className="pg-secondary" aria-expanded={exportOpen} onClick={() => setExportOpen(v => !v)}><FileDown size={16} /> Export <ChevronDown size={14} /></button>
        {exportOpen && <div className="export-menu">
          <button onClick={() => { void copy() }}><Clipboard size={16} /> Copy findings</button>
          <button onClick={() => save('pdf')}><FileText size={16} /> Download PDF</button>
          <button onClick={() => save('docx')}><FileText size={16} /> Download Word</button>
        </div>}
      </div>
    </div>
    <ul className="finding-list">{findings.map((f, i) => <li key={i}>{f}</li>)}</ul>
    <p className="analysis-note">Generated locally from the latest detector and traffic data. Interpretations are suggestions for review.</p>
    <button className="guide-trigger" onClick={() => setGuide(v => !v)} aria-expanded={guide}><BookOpen size={16} /> Why these findings? <ChevronDown size={15} /></button>
    {guide && <div className="guide-body">
      <p>Request frequency, timing and route repetition can suggest automation. Verified integrations and normal activity can also produce unusual patterns.</p>
      <p>The detector compares behavior with its training baseline and uses corroborating signals for policy decisions. Scores are relative indicators, not probabilities or proof of intent.</p>
      <p>Open Investigations to inspect session evidence and Agent Activity to review enforcement and recovery.</p>
    </div>}
    {message && <div className="finding-message" role="status"><Check size={15} /> {message}<button ref={closeRef} onClick={() => setMessage('')} aria-label="Dismiss message"><X size={14} /></button></div>}
  </aside>
}
