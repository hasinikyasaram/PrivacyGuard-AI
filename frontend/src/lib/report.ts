import type { EvaluationResponse, MetricsResponse, PrivacyStatusResponse } from '@/types'

const escapeHtml = (value: unknown) => String(value ?? 'Unavailable')
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;').replace(/'/g, '&#39;')

export function downloadReport(metrics: MetricsResponse | null, evaluation: EvaluationResponse | null, privacy: PrivacyStatusResponse | null) {
  if (!metrics) throw new Error('Load the security overview before downloading a report.')
  const timestamp = new Date().toISOString()
  const row = (label: string, value: unknown) => '<tr><th>' + escapeHtml(label) + '</th><td>' + escapeHtml(value) + '</td></tr>'
  const percent = (n: number) => (n * 100).toFixed(1) + '%'
  const approachRows = evaluation ? Object.values(evaluation.approaches).map(a =>
    '<tr><th>' + escapeHtml(a.label) + '</th><td>' + percent(a.metrics.precision) + '</td><td>' +
    percent(a.metrics.recall) + '</td><td>' + percent(a.metrics.false_positive_rate) + '</td></tr>'
  ).join('') : ''
  const html = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">' +
    '<title>PrivacyGuard security report</title><style>body{font:16px/1.6 system-ui,sans-serif;color:#26202a;max-width:850px;margin:48px auto;padding:0 24px}h1,h2{color:#563d70}table{border-collapse:collapse;width:100%;margin:16px 0}th,td{text-align:left;padding:10px;border-bottom:1px solid #ddd}small{color:#635b68}@media print{body{margin:0}}</style></head><body>' +
    '<small>PRIVACYGUARD AI · SECURITY REPORT</small><h1>Security overview</h1><p>Snapshot generated ' + escapeHtml(timestamp) +
    '</p><table>' + row('Observed sessions', metrics.total_sessions) + row('Suspicious sessions', metrics.suspicious_sessions) +
    row('Active restrictions', metrics.active_restrictions) + row('Requests processed', metrics.total_requests) +
    row('Allowed requests', metrics.allowed_requests) + row('Limited requests', metrics.limited_requests) +
    row('Recovered sessions', metrics.recovered_sessions) + row('Detector mode', metrics.detector.mode) + '</table>' +
    '<h2>Privacy controls</h2>' + (privacy ? '<table>' + row('Allowlisted event fields', privacy.collected_event_fields.join(', ')) +
    row('Inactivity retention (minutes)', privacy.retention.inactivity_ttl_minutes) +
    row('Maximum lifetime (minutes)', privacy.retention.max_lifetime_minutes) +
    row('Privacy self-check', privacy.verification.passed ? 'Passed' : 'Review required') + '</table>' : '<p>Privacy data was not loaded.</p>') +
    '<h2>Synthetic evaluation</h2>' + (evaluation ? '<p>' + escapeHtml(evaluation.dataset.description) +
    '</p><table><thead><tr><th>Approach</th><th>Precision</th><th>Recall</th><th>False-positive rate</th></tr></thead><tbody>' +
    approachRows + '</tbody></table><p>' + escapeHtml(evaluation.synthetic_disclaimer) + '</p>' : '<p>Evaluation data was not loaded.</p>') +
    '<p><small>Aggregated snapshot. Session identifiers and credentials are excluded.</small></p></body></html>'
  const url = URL.createObjectURL(new Blob([html], { type: 'text/html;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = 'privacyguard-report-' + timestamp.slice(0, 10) + '.html'
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
