import { useEffect, useState } from 'react'
import { Activity, ArrowLeft, BarChart3, BookOpen, Clipboard, FileDown, LockKeyhole, Play, Radio, SearchCode, ShieldCheck, Sparkles } from 'lucide-react'
import { Brand } from '@/components/Experience'
import { ThemeToggle, type Theme } from '@/components/Interactive'
import { judgeData } from '@/data/judge-snapshots'
import { exportFindings } from '@/lib/findings'

const workspaces = [
  { name: 'Security Overview', icon: ShieldCheck },
  { name: 'Live Traffic', icon: Radio },
  { name: 'Investigations', icon: SearchCode },
  { name: 'Agent Activity', icon: Activity },
  { name: 'Privacy Center', icon: LockKeyhole },
  { name: 'Evaluation', icon: BarChart3 },
] as const

export function JudgeDemo({ onExit, theme, onToggleTheme }: {
  onExit: () => void; theme: Theme; onToggleTheme: () => void
}) {
  const [scenarioIndex, setScenarioIndex] = useState(3)
  const [workspace, setWorkspace] = useState(0)
  const [step, setStep] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [guide, setGuide] = useState(false)
  const [message, setMessage] = useState('')
  const scenario = judgeData.scenarios[scenarioIndex]
  const complete = step >= scenario.events.length
  const visibleEvents = scenario.events.slice(0, step)
  const allowed = visibleEvents.filter(e => e.status_code >= 200 && e.status_code < 300).length
  const limited = visibleEvents.filter(e => e.status_code === 429).length
  const findings = [
    `${scenario.title} replay contains ${scenario.metrics.total_requests} requests, with ${scenario.metrics.allowed_requests} allowed and ${scenario.metrics.limited_requests} limited.`,
    `The recorded session ended with ${scenario.session.risk_level} risk and ${scenario.session.recovery_status} recovery status. Its relative anomaly indicator was ${scenario.session.anomaly_score}.`,
    scenario.session.verified_integration ? 'The integration was verified by the server in this recording.' : 'Behavioral indicators should be reviewed alongside corroborating signals. A score does not prove bot intent.',
  ]

  useEffect(() => {
    if (!playing) return
    const timer = window.setInterval(() => {
      setStep(n => Math.min(n + 1, scenario.events.length))
    }, 300)
    return () => window.clearInterval(timer)
  }, [playing, scenario.events.length])
  useEffect(() => { if (complete) setPlaying(false) }, [complete])

  const run = (index: number) => {
    setScenarioIndex(index); setStep(0); setPlaying(true); setMessage(''); setGuide(false)
  }
  const copy = async () => {
    try { await navigator.clipboard.writeText(findings.join('\n')); setMessage('Findings copied.') }
    catch { setMessage('Clipboard unavailable. Select the findings to copy them.') }
  }

  return <div className="judge-shell">
    <header className="workspace-header">
      <button className="brand-button" onClick={onExit}><Brand compact /></button>
      <div className="header-actions"><span className="judge-badge">Judge Demo</span>
        <ThemeToggle theme={theme} onToggle={onToggleTheme} />
        <button className="pg-secondary header-btn" onClick={onExit}><ArrowLeft size={15} /> Welcome</button>
      </div>
    </header>
    <main className="workspace-content judge-content">
      <div className="workspace-intro"><span className="eyebrow">PUBLIC DEMONSTRATION</span>
        <h1>Judge Demo</h1><p>Explore recorded synthetic traffic and security decisions without signing in. All controls here operate on local recordings.</p>
      </div>
      <section className="judge-panel">
        <h2>Choose a scenario</h2>
        <p className="judge-muted">Select a scenario to replay its recorded gateway responses.</p>
        <div className="judge-scenarios">{judgeData.scenarios.map((s, i) =>
          <button className={'pg-secondary ' + (scenarioIndex === i ? 'judge-selected' : '')} key={s.id}
            onClick={() => run(i)}><Play size={15} /> {s.title}</button>)}</div>
        <div className="judge-progress" role="status">
          <span>{playing ? 'Replaying' : complete ? 'Replay complete' : 'Ready'} · {step}/{scenario.events.length} events</span>
          <progress value={step} max={scenario.events.length} />
          <button className="mini-action" onClick={() => run(scenarioIndex)}><Play size={14} /> Replay</button>
          {playing && <button className="mini-action" onClick={() => setPlaying(false)}>Pause</button>}
          {!playing && !complete && <button className="mini-action" onClick={() => setPlaying(true)}>Resume</button>}
        </div>
      </section>
      <nav className="judge-tabs" aria-label="Judge workspaces">{workspaces.map(({ name, icon: Icon }, i) =>
        <button key={name} className={workspace === i ? 'judge-selected' : ''} aria-current={workspace === i ? 'page' : undefined}
          onClick={() => setWorkspace(i)}><Icon size={18} /> {name}</button>)}</nav>
      <section className="judge-panel judge-stage">
        <h2>{workspaces[workspace].name}</h2>
        {workspace === 0 && <>
          <p className="judge-muted">Recorded responses for {scenario.title}.</p>
          <div className="judge-metrics">{[['Requests replayed', step], ['Allowed', allowed], ['Limited (429)', limited],
            ['Flagged sessions', complete ? scenario.metrics.suspicious_sessions : '—']].map(([label, value]) =>
            <div key={label}><small>{label}</small><strong>{value}</strong></div>)}</div>
          {complete && <p>{scenario.message}</p>}
        </>}
        {workspace === 1 && <>
          <p className="judge-muted">Gateway response sequence. The replay is accelerated.</p>
          <div className="judge-events">{visibleEvents.length ? visibleEvents.map(e =>
            <div key={e.step}><span>#{e.step} · {e.label}</span><strong className={e.status_code === 429 ? 'judge-warn' : ''}>HTTP {e.status_code}</strong></div>)
            : <p>Start a replay to see responses.</p>}</div>
        </>}
        {workspace === 2 && (complete ? <>
          <p className="judge-muted">Synthetic session {scenario.session.session_id}</p>
          <div className="judge-metrics">{[['Risk', scenario.session.risk_level], ['Anomaly indicator', scenario.session.anomaly_score],
            ['Route repetition', Math.round(scenario.session.repeated_route_ratio * 100) + '%'],
            ['Recovery', scenario.session.recovery_status]].map(([label, value]) => <div key={label}><small>{label}</small><strong>{value}</strong></div>)}</div>
          <p>{scenario.session.score_explanation}</p>
          <p className="judge-muted">Signals: {scenario.session.corroborating_signals.join(', ') || 'None recorded'}</p>
        </> : <p>Finish the scenario replay to inspect its recorded evidence.</p>)}
        {workspace === 3 && (complete ? <>
          <p className="judge-muted">Recorded decision timeline, newest first.</p>
          <div className="judge-events">{scenario.decisions.map((d, i) =>
            <div key={i}><span><b>{d.stage}</b> · {d.event_type}<small>{d.reasons.join(' ')}</small></span><strong>{d.action}</strong></div>)}</div>
        </> : <p>Finish the scenario replay to inspect recorded decisions.</p>)}
        {workspace === 4 && <>
          <p className="judge-muted">Privacy filter self-check at recording time · {judgeData.privacy.passed ? 'Passed' : 'Review required'}</p>
          <h3>Allowed event fields</h3><div className="judge-chips">{judgeData.privacy.allowed.map(f => <code key={f}>{f}</code>)}</div>
          <h3>Excluded fields</h3><div className="judge-chips">{judgeData.privacy.excluded.map(f => <code key={f}>{f}</code>)}</div>
        </>}
        {workspace === 5 && <>
          <p className="judge-muted">Held-out synthetic evaluation · {judgeData.evaluation.test_sessions} sessions</p>
          <div className="judge-events">{judgeData.evaluation.approaches.map(a =>
            <div key={a.label}><span><b>{a.label}</b><small>Precision {(a.precision * 100).toFixed(1)}% · Recall {(a.recall * 100).toFixed(1)}%</small></span>
              <strong>F1 {(a.f1 * 100).toFixed(1)}%</strong></div>)}</div>
          <p className="judge-muted">Synthetic results do not establish real-world accuracy.</p>
        </>}
      </section>
      {complete && <section className="judge-panel">
        <h2><Sparkles size={20} /> Findings &amp; interpretation</h2>
        <ul className="finding-list">{findings.map(f => <li key={f}>{f}</li>)}</ul>
        <div className="judge-tools">
          <button className="pg-secondary" onClick={() => { void copy() }}><Clipboard size={15} /> Copy findings</button>
          <button className="pg-secondary" onClick={() => exportFindings('pdf', findings)}><FileDown size={15} /> PDF</button>
          <button className="pg-secondary" onClick={() => exportFindings('docx', findings)}><FileDown size={15} /> Word</button>
          <button className="pg-secondary" onClick={() => setGuide(v => !v)} aria-expanded={guide}><BookOpen size={15} /> Why these findings?</button>
        </div>
        {guide && <p className="judge-muted">The detector compares request timing and repetition with a synthetic baseline. Security rules also consider supporting signals and verified integration status. These findings describe the recorded scenario.</p>}
        {message && <p role="status">{message}</p>}
      </section>}
    </main>
  </div>
}
