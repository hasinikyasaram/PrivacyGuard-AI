import { AlertTriangle, BarChart3, FlaskConical } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { KpiCard } from '@/components/KpiCard'
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/primitives'
import { formatPct, humanizeLabel } from '@/lib/utils'
import type { EvaluationResponse } from '@/types'

export function EvaluationPage({ evaluation }: { evaluation: EvaluationResponse | null }) {
  if (!evaluation) {
    return (
      <Card className="p-8 text-center text-xs text-[color:var(--pgc-bbaebe)]">
        Loading evaluation benchmark results…
      </Card>
    )
  }

  const primary = evaluation.approaches[evaluation.primary_approach]
  const rateBase = evaluation.approaches.rate_threshold_baseline
  const rulesBase = evaluation.approaches.behavioral_rules
  const cm = primary.metrics.confusion_matrix

  const comparisonData = [rateBase, rulesBase, primary].map((a) => ({
    name: a.label.replace(' Baseline', '').replace(' + Policy', ' + Policy'),
    Precision: Number((a.metrics.precision * 100).toFixed(1)),
    Recall: Number((a.metrics.recall * 100).toFixed(1)),
    F1: Number((a.metrics.f1 * 100).toFixed(1)),
    FPR: Number((a.metrics.false_positive_rate * 100).toFixed(1)),
  }))

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[color:var(--pgc-f5edf4)]">Evaluation</h1>
          <p className="text-xs text-[color:var(--pgc-bbaebe)]">
            Held-out synthetic benchmark comparing rate threshold, behavioral rules, and Isolation Forest + policy.
          </p>
        </div>
        <Badge variant="warning">
          <FlaskConical className="h-3 w-3" />
          Synthetic test dataset ({evaluation.dataset.total_test_sessions} sessions)
        </Badge>
      </div>

      {/* Synthetic disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border border-[var(--pgc-e6b46d)]/30 bg-[var(--pgc-e6b46d)]/8 px-4 py-3 text-xs text-[color:var(--pgc-f1d2a2)]">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[color:var(--pgc-e6b46d)]" />
        <div>
          <strong>Synthetic Benchmark Disclaimer:</strong> {evaluation.synthetic_disclaimer}
        </div>
      </div>

      {/* Top KPIs for Primary Approach */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Precision (IF + Policy)"
          value={formatPct(primary.metrics.precision)}
          sublabel={`${primary.metrics.tp} TP / ${primary.metrics.fp} FP`}
          icon={<BarChart3 className="h-4 w-4" />}
          tone="primary"
        />
        <KpiCard
          label="Recall (IF + Policy)"
          value={formatPct(primary.metrics.recall)}
          sublabel={`${primary.metrics.tp} caught / ${primary.metrics.fn} missed`}
          icon={<BarChart3 className="h-4 w-4" />}
          tone="safe"
        />
        <KpiCard
          label="False-Positive Rate"
          value={formatPct(primary.metrics.false_positive_rate)}
          sublabel={`${primary.metrics.fp} benign flagged / ${evaluation.dataset.legitimate_sessions} total`}
          icon={<BarChart3 className="h-4 w-4" />}
          tone="warning"
        />
        <KpiCard
          label="Avg Scoring Latency"
          value={`${primary.metrics.avg_latency_ms.toFixed(2)} ms`}
          sublabel={`Accuracy ${formatPct(primary.metrics.accuracy)} · F1 ${formatPct(primary.metrics.f1)}`}
          icon={<BarChart3 className="h-4 w-4" />}
          tone="default"
        />
      </div>

      {/* Comparison Chart + Confusion Matrix */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle>Approach Comparison (%)</CardTitle>
            <CardDescription>{evaluation.comparison_note}</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[260px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparisonData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                  <CartesianGrid stroke="var(--pgc-47394c)" strokeDasharray="3 3" vertical={false} />
                  <XAxis
                    dataKey="name"
                    stroke="var(--pgc-8f8094)"
                    tick={{ fill: 'var(--pgc-ded1df)', fontSize: 11 }}
                    tickLine={false}
                    axisLine={{ stroke: 'var(--pgc-47394c)' }}
                  />
                  <YAxis
                    domain={[0, 100]}
                    stroke="var(--pgc-8f8094)"
                    tick={{ fill: 'var(--pgc-bbaebe)', fontSize: 11 }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--pgc-231c28)',
                      borderColor: 'var(--pgc-47394c)',
                      borderRadius: '8px',
                      fontSize: '12px',
                      color: 'var(--pgc-f5edf4)',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Bar dataKey="Precision" fill="var(--pgc-c7a6e8)" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Recall" fill="var(--pgc-86cba7)" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="F1" fill="var(--pgc-b8a0dd)" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="FPR" fill="var(--pgc-ef898d)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Confusion Matrix (IF + Policy)</CardTitle>
            <CardDescription>
              Held-out test set ({evaluation.dataset.total_test_sessions} sessions)
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid grid-cols-2 gap-2.5 text-center">
              <div className="rounded-lg border border-[var(--pgc-86cba7)]/35 bg-[var(--pgc-86cba7)]/10 p-4">
                <div className="text-[10px] uppercase tracking-wider text-[color:var(--pgc-86cba7)]">
                  True Positive
                </div>
                <div className="mt-1 font-mono-tech text-2xl font-bold text-[color:var(--pgc-f5edf4)]">
                  {cm.actual_abusive_pred_limited}
                </div>
                <div className="mt-1 text-[10px] text-[color:var(--pgc-bbaebe)]">Abusive → Limited</div>
              </div>
              <div className="rounded-lg border border-[var(--pgc-e6b46d)]/35 bg-[var(--pgc-e6b46d)]/10 p-4">
                <div className="text-[10px] uppercase tracking-wider text-[color:var(--pgc-e6b46d)]">
                  False Negative
                </div>
                <div className="mt-1 font-mono-tech text-2xl font-bold text-[color:var(--pgc-f5edf4)]">
                  {cm.actual_abusive_pred_allowed}
                </div>
                <div className="mt-1 text-[10px] text-[color:var(--pgc-bbaebe)]">Abusive → Allowed</div>
              </div>
              <div className="rounded-lg border border-[var(--pgc-ef898d)]/35 bg-[var(--pgc-ef898d)]/10 p-4">
                <div className="text-[10px] uppercase tracking-wider text-[color:var(--pgc-ef898d)]">
                  False Positive
                </div>
                <div className="mt-1 font-mono-tech text-2xl font-bold text-[color:var(--pgc-f5edf4)]">
                  {cm.actual_benign_pred_limited}
                </div>
                <div className="mt-1 text-[10px] text-[color:var(--pgc-bbaebe)]">Benign → Limited</div>
              </div>
              <div className="rounded-lg border border-[var(--pgc-c7a6e8)]/35 bg-[var(--pgc-c7a6e8)]/10 p-4">
                <div className="text-[10px] uppercase tracking-wider text-[color:var(--pgc-c7a6e8)]">
                  True Negative
                </div>
                <div className="mt-1 font-mono-tech text-2xl font-bold text-[color:var(--pgc-f5edf4)]">
                  {cm.actual_benign_pred_allowed}
                </div>
                <div className="mt-1 text-[10px] text-[color:var(--pgc-bbaebe)]">Benign → Allowed</div>
              </div>
            </div>
            <p className="text-[11px] leading-relaxed text-[color:var(--pgc-bbaebe)]">
              {evaluation.dataset.description}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Category Breakdown Table */}
      <Card className="overflow-hidden">
        <CardHeader>
          <CardTitle>Performance by Traffic Category (Isolation Forest + Policy)</CardTitle>
          <CardDescription>
            Labels are strictly separated from detector inputs and used only for post-hoc evaluation
          </CardDescription>
        </CardHeader>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-y border-[var(--pgc-47394c)] bg-[var(--pgc-231c28)] text-[11px] uppercase tracking-wider text-[color:var(--pgc-bbaebe)]">
              <tr>
                <th className="px-4 py-3 font-medium">Traffic Category</th>
                <th className="px-4 py-3 font-medium">Ground Truth</th>
                <th className="px-4 py-3 font-medium text-right">Sessions</th>
                <th className="px-4 py-3 font-medium text-right">Flagged</th>
                <th className="px-4 py-3 font-medium text-right">Allowed</th>
                <th className="px-4 py-3 font-medium text-right">Flag Rate</th>
                <th className="px-4 py-3 font-medium text-right">Correct Rate</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--pgc-47394c)]">
              {primary.by_category.map((row) => (
                <tr key={row.category} className="hover:bg-[var(--pgc-382d3d)]/40">
                  <td className="px-4 py-3 font-medium text-[color:var(--pgc-f5edf4)]">
                    {humanizeLabel(row.category)}
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={row.ground_truth === 'abusive' ? 'danger' : 'safe'}>
                      {humanizeLabel(row.ground_truth)}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 text-right font-mono-tech">{row.total}</td>
                  <td className="px-4 py-3 text-right font-mono-tech text-[color:var(--pgc-e6b46d)]">
                    {row.flagged}
                  </td>
                  <td className="px-4 py-3 text-right font-mono-tech text-[color:var(--pgc-86cba7)]">
                    {row.allowed}
                  </td>
                  <td className="px-4 py-3 text-right font-mono-tech">
                    {formatPct(row.flag_rate)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono-tech font-semibold text-[color:var(--pgc-f5edf4)]">
                    {formatPct(row.correct_rate)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
