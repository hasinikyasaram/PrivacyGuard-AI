import { useCallback, useEffect, useState } from 'react'
import { DrawCheck, getInitialTheme, type Theme } from '@/components/Interactive'
import { JudgeDemo } from '@/components/JudgeDemo'
import { OperatorLoginModal } from '@/components/OperatorLoginModal'
import { Landing, PreviewDialog, WorkspaceHeader, WorkspaceSection } from '@/components/Experience'
import type { Destination, SectionId } from '@/components/Experience'
import { AgentActivityPage } from '@/pages/AgentActivityPage'
import { EvaluationPage } from '@/pages/EvaluationPage'
import { InvestigationsPage } from '@/pages/InvestigationsPage'
import { LiveTrafficPage } from '@/pages/LiveTrafficPage'
import { OverviewPage } from '@/pages/OverviewPage'
import { PrivacyCenterPage } from '@/pages/PrivacyCenterPage'
import { StorefrontPage } from '@/pages/StorefrontPage'
import { ApiError, api } from '@/services/api'
import { ConsoleSearch, FindingsPanel, WorkspacePicker } from '@/components/WorkspaceTools'
import type {
  DecisionRecord, EvaluationResponse, MetricsResponse,
  PrivacyStatusResponse, ScenarioId, SessionSummary,
} from '@/types'

type NavTab = Destination

export default function App() {
  const [theme, setTheme] = useState<Theme>(getInitialTheme)
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try { localStorage.setItem('privacyguard-theme', theme) } catch { /* Preference remains in memory. */ }
  }, [theme])
  const toggleTheme = () => setTheme(t => t === 'dark' ? 'light' : 'dark')
  const [tab, setTab] = useState<NavTab>('overview')
  const [welcome, setWelcome] = useState(true)
  const [judgeMode, setJudgeMode] = useState(() => window.location.hash === '#judge')
  useEffect(() => {
    const sync = () => setJudgeMode(window.location.hash === '#judge')
    window.addEventListener('hashchange', sync)
    window.addEventListener('popstate', sync)
    return () => { window.removeEventListener('hashchange', sync); window.removeEventListener('popstate', sync) }
  }, [])
  const openJudge = () => { window.location.hash = 'judge'; setJudgeMode(true); window.scrollTo(0, 0) }
  const exitJudge = () => {
    window.history.replaceState(null, '', window.location.pathname + window.location.search)
    setJudgeMode(false); setWelcome(true); setTab('overview'); window.scrollTo(0, 0)
  }
  const [focused, setFocused] = useState<SectionId | null>(null)
  const [loginConfirmed, setLoginConfirmed] = useState(false)
  const [connected, setConnected] = useState(false)
  const [connError, setConnError] = useState<string | null>(null)
  const [authenticated, setAuthenticated] = useState(false)
  const [authChecked, setAuthChecked] = useState(false)
  const [sessionExpired, setSessionExpired] = useState(false)
  const [loginOpen, setLoginOpen] = useState(false)
  const [loginReason, setLoginReason] = useState<string | undefined>()
  const [pendingAction, setPendingAction] = useState<(() => Promise<void>) | null>(null)

  const [metrics, setMetrics] = useState<MetricsResponse | null>(null)
  const [sessions, setSessions] = useState<SessionSummary[]>([])
  const [actions, setActions] = useState<DecisionRecord[]>([])
  const [privacy, setPrivacy] = useState<PrivacyStatusResponse | null>(null)
  const [evaluation, setEvaluation] = useState<EvaluationResponse | null>(null)
  const [selectedSessionId, setSelectedSessionId] = useState<string | null>(null)
  const [trafficPaused, setTrafficPaused] = useState(false)
  const [revoking, setRevoking] = useState(false)
  const [cleaning, setCleaning] = useState(false)
  const [toast, setToast] = useState<{ tone: 'safe' | 'danger' | 'primary'; text: string } | null>(
    null,
  )

  const showToast = useCallback((tone: 'safe' | 'danger' | 'primary', text: string) => {
    setToast({ tone, text })
    window.setTimeout(() => {
      setToast((prev) => (prev?.text === text ? null : prev))
    }, 4500)
  }, [])

  const clearProtectedState = useCallback(() => {
    setMetrics(null)
    setSessions([])
    setActions([])
    setPrivacy(null)
    setEvaluation(null)
    setSelectedSessionId(null)
  }, [])

  const handleUnauthorized = useCallback(
    (reason?: string) => {
      setAuthenticated((wasAuthed) => {
        if (wasAuthed) {
          setSessionExpired(true)
        }
        return false
      })
      clearProtectedState()
      void api.authStatus().catch(() => undefined)
      if (reason) {
        setLoginReason(reason)
        setLoginOpen(true)
      }
    },
    [clearProtectedState],
  )

  const fetchLive = useCallback(async () => {
    try {
      const [, auth] = await Promise.all([api.health(), api.authStatus()])
      setConnected(true)
      setConnError(null)
      setAuthChecked(true)

      if (!auth.authenticated) {
        setAuthenticated((wasAuthed) => {
          if (wasAuthed) {
            setSessionExpired(true)
          }
          return false
        })
        clearProtectedState()
        return
      }

      setAuthenticated(true)
      setSessionExpired(false)

      const m = await api.metrics()
      setMetrics(m)
      if (!trafficPaused) {
        const [s, a] = await Promise.all([api.sessions(), api.actions(150)])
        setSessions(s.sessions)
        setActions(a.actions)
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setConnected(true)
        setConnError(null)
        handleUnauthorized()
        return
      }
      setConnected(false)
      setConnError(
        err instanceof Error
          ? err.message
          : 'Unable to reach PrivacyGuard AI backend at /api.',
      )
    }
  }, [clearProtectedState, handleUnauthorized, trafficPaused])

  const fetchStaticTabs = useCallback(async () => {
    if (!authenticated) return
    try {
      const [p, e] = await Promise.all([api.privacyStatus(), api.evaluation()])
      setPrivacy(p)
      setEvaluation(e)
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        handleUnauthorized()
      }
    }
  }, [authenticated, handleUnauthorized])

  useEffect(() => {
    if (judgeMode) return
    void fetchLive()
    const intervalMs = authenticated && metrics?.simulation.status === 'running' ? 750 : 2500
    const timer = window.setInterval(() => {
      void fetchLive()
    }, intervalMs)
    return () => window.clearInterval(timer)
  }, [authenticated, fetchLive, judgeMode, metrics?.simulation.status])

  useEffect(() => {
    if (authenticated && !judgeMode) {
      void fetchStaticTabs()
    }
  }, [authenticated, fetchStaticTabs, judgeMode])

  const runProtected = useCallback(
    async (reason: string, fn: () => Promise<void>) => {
      if (!authenticated) {
        setLoginReason(reason)
        setPendingAction(() => fn)
        setLoginOpen(true)
        return
      }
      try {
        await fn()
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          setPendingAction(() => fn)
          handleUnauthorized('Your operator session expired. Sign in again to continue.')
        } else {
          showToast('danger', err instanceof Error ? err.message : 'Action failed.')
        }
      }
    },
    [authenticated, handleUnauthorized, showToast],
  )

  const handleLogin = async (token: string) => {
    await api.login(token)
    setWelcome(false)
    setTab('overview')
    setAuthenticated(true)
    setSessionExpired(false)
    setFocused(null)
    setLoginConfirmed(true)
    await fetchLive()
    await fetchStaticTabs()
    if (pendingAction) {
      const fn = pendingAction
      setPendingAction(null)
      try {
        await fn()
      } catch (err) {
        showToast('danger', err instanceof Error ? err.message : 'Queued action failed.')
      }
    }
  }

  const handleLogout = async () => {
    try {
      await api.logout()
    } catch {
      // ignore if session already expired
    }
    setAuthenticated(false)
    setLoginConfirmed(false)
    setSessionExpired(false)
    clearProtectedState()
    showToast('primary', 'Signed out of operator session.')
  }

  const handleRunScenario = (scenarioId: ScenarioId) => {
    void runProtected('Sign in to launch simulated traffic scenarios.', async () => {
      const sim = await api.simulate(scenarioId)
      setMetrics((prev) => (prev ? { ...prev, simulation: sim } : prev))
      showToast('primary', `Started scenario: ${sim.scenario_title ?? scenarioId}`)
      void fetchLive()
    })
  }

  const handleResetDemo = () => {
    void runProtected('Sign in to reset demo telemetry and restrictions.', async () => {
      await api.demoReset()
      setSelectedSessionId(null)
      showToast('safe', 'Demo state cleared.')
      await fetchLive()
      await fetchStaticTabs()
    })
  }

  const handleRevoke = async (identifier: string) => {
    await runProtected('Sign in as operator to revoke an active restriction.', async () => {
      setRevoking(true)
      try {
        await api.revoke(identifier)
        showToast('safe', 'Restriction revoked — session moved to reassessment.')
        await fetchLive()
      } finally {
        setRevoking(false)
      }
    })
  }

  const handleRunCleanup = async () => {
    await runProtected('Sign in as operator to execute retention cleanup.', async () => {
      setCleaning(true)
      try {
        const res = await api.cleanup()
        showToast(
          'safe',
          `Cleanup finished: ${res.last_deleted_sessions} expired session(s) deleted.`,
        )
        await Promise.all([fetchLive(), fetchStaticTabs()])
      } finally {
        setCleaning(false)
      }
    })
  }


  const [preview, setPreview] = useState<SectionId | null>(null)
  const [queuedSection, setQueuedSection] = useState<SectionId | null>(null)

  const scrollToSection = useCallback((id: SectionId) => {
    setWelcome(false)
    setTab(id)
    setFocused(id)
    window.setTimeout(() => {
      const stage = document.getElementById('focused-workspace')
      stage?.focus({ preventScroll: true })
      stage?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'start' })
    }, 60)
  }, [])

  useEffect(() => {
    if (authenticated && queuedSection && tab !== 'store') {
      scrollToSection(queuedSection)
      setQueuedSection(null)
    }
  }, [authenticated, queuedSection, tab, scrollToSection])

  const openLoginPrompt = () => {
    setLoginReason('Sign in with your operator token to access the security workspaces.')
    setPendingAction(null)
    setQueuedSection(null)
    setLoginOpen(true)
  }

  const handleInvestigationUnauthorized = useCallback(() => {
    handleUnauthorized('Sign in again to inspect sessions.')
  }, [handleUnauthorized])

  const openPreview = (id: SectionId) => setPreview(id)
  const openWorkspace = (id: SectionId) => {
    setPreview(null)
    if (!authenticated) {
      openLoginPrompt()
      setQueuedSection(id)
      return
    }
    scrollToSection(id)
  }

  const goStore = () => {
    setTab('store')
    window.scrollTo({ top: 0, behavior: 'instant' })
  }
  const goHome = () => {
    setWelcome(true)
    setFocused(null)
    setTab('overview')
    window.scrollTo({ top: 0, behavior: 'instant' })
  }
  const enterConsole = () => {
    setWelcome(false)
    setFocused(null)
    setTab('overview')
    window.scrollTo({ top: 0, behavior: 'instant' })
  }

  if (judgeMode) return <JudgeDemo onExit={exitJudge} theme={theme} onToggleTheme={toggleTheme} />

  return <div className="pg-app">
    {(welcome || !authenticated) && tab !== 'store' ? (
      <Landing onLogin={authenticated ? enterConsole : openLoginPrompt} onStore={goStore} onJudge={openJudge} onPreview={openPreview}
        theme={theme} onToggleTheme={toggleTheme} signedIn={authenticated} />
    ) : <>
      <WorkspaceHeader authenticated={authenticated} connected={connected} theme={theme} onToggleTheme={toggleTheme}
        onHome={goHome} onLogin={openLoginPrompt} onLogout={() => { void handleLogout(); goHome() }}
        onStore={goStore} search={authenticated && <ConsoleSearch sessions={sessions}
          onSelect={scrollToSection} onSession={id => { setSelectedSessionId(id); scrollToSection('investigations') }} />} />
      {tab === 'store' ? <main className="workspace-content">
        <button className="back-link" onClick={authenticated ? enterConsole : goHome}>← Back to {authenticated ? 'workspaces' : 'welcome'}</button>
        <StorefrontPage onTrafficGenerated={() => { if (authenticated) void fetchLive() }} />
      </main> : <main className="workspace-content">
        <div className="workspace-intro">
          <span className="eyebrow"><span className="status-dot" /> OPERATOR CONSOLE</span>
          <h1>Security workspaces</h1>
          <p>Explore the console, inspect evidence and follow the agent’s decisions.</p>
        </div>
        <WorkspacePicker active={focused} onSelect={scrollToSection} />
        {loginConfirmed && <div className="login-confirmation" role="status"><DrawCheck />
          <span>Operator sign-in confirmed. {focused ? 'Your workspace is ready.' : 'Choose a workspace to continue.'}</span>
          <button onClick={() => setLoginConfirmed(false)} aria-label="Dismiss sign-in confirmation">Dismiss</button></div>}
        {!focused && <div className="stage-empty"><h2>Choose a workspace</h2><p>Select one of the six options above to open its focused view.</p></div>}
        {focused && <div id="focused-workspace" tabIndex={-1} className="workspace-stack stage-focus" key={focused}>
          {focused === 'overview' && <WorkspaceSection id="overview">
            <OverviewPage metrics={metrics} connected={connected}
              onRunScenario={handleRunScenario} onResetDemo={handleResetDemo}
              onInspectSession={(id) => { setSelectedSessionId(id); scrollToSection('investigations') }}
              onNavigate={(id) => {
                if (id === 'overview' || id === 'traffic' || id === 'investigations' ||
                    id === 'activity' || id === 'privacy' || id === 'evaluation') scrollToSection(id)
              }} />
          </WorkspaceSection>}
          {focused === 'traffic' && <WorkspaceSection id="traffic">
            <LiveTrafficPage sessions={sessions} paused={trafficPaused}
              onTogglePause={() => setTrafficPaused(p => !p)}
              onSelectSession={(id) => { setSelectedSessionId(id); scrollToSection('investigations') }} />
          </WorkspaceSection>}
          {focused === 'investigations' && <WorkspaceSection id="investigations">
            <InvestigationsPage sessions={sessions} selectedSessionId={selectedSessionId}
              onSelectSession={setSelectedSessionId} onRevoke={handleRevoke}
              onUnauthorized={handleInvestigationUnauthorized} revoking={revoking} />
          </WorkspaceSection>}
          {focused === 'activity' && <WorkspaceSection id="activity">
            <AgentActivityPage actions={actions}
              onInspectSession={(id) => { setSelectedSessionId(id); scrollToSection('investigations') }} />
          </WorkspaceSection>}
          {focused === 'privacy' && <WorkspaceSection id="privacy">
            <PrivacyCenterPage privacy={privacy} onRunCleanup={handleRunCleanup} cleaning={cleaning} />
          </WorkspaceSection>}
          {focused === 'evaluation' && <WorkspaceSection id="evaluation"><EvaluationPage evaluation={evaluation} /></WorkspaceSection>}
          <FindingsPanel metrics={metrics} sessions={sessions} />
        </div>}
      </main>}
    </>}
    {!authChecked && !connError && <div className="connection-error" role="status">Checking connection…</div>}
    {sessionExpired && !authenticated && <div className="connection-error" role="status">Operator session expired. Sign in again to continue.</div>}
    {!connected && connError && <div className="connection-error" role="status">
      Backend offline. Start the PrivacyGuard backend to connect.
    </div>}
    {toast && <div className={'pg-toast ' + toast.tone} role="status">{toast.tone === 'safe' && <DrawCheck />}{toast.text}</div>}
    <PreviewDialog id={preview} authenticated={authenticated}
      onClose={() => setPreview(null)} onOpen={openWorkspace} />
    <OperatorLoginModal open={loginOpen} onClose={() => setLoginOpen(false)}
      onSubmit={handleLogin} reason={loginReason} />
  </div>
}
