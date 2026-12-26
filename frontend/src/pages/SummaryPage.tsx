import { useRef, useState } from 'react'
import { ClipboardPaste, Copy, FileText, Sparkles, Trash2 } from 'lucide-react'
import { DrawCheck } from '@/components/Interactive'

const LIMIT = 12000
const STOP = new Set('the a an and or to of in on is are was were be been for from with by at it this that these those as on we you they he she i but not have has had will can could would should their our your its into about'.split(' '))

// Local extractive summarization keeps sentences in their original order.
export function summarizeText(input: string, count: number): string {
  const sentences = (input.replace(/\s+/g, ' ').match(/[^.!?]+[.!?]+(?:["”’']|$)?|[^.!?]+$/g) ?? [])
    .map(s => s.trim()).filter(Boolean)
  if (sentences.length <= count) return sentences.join(' ')
  const words = (s: string) => (s.toLowerCase().match(/[a-z0-9]+/g) ?? [])
    .filter(w => w.length > 2 && !STOP.has(w))
  const frequency = new Map<string, number>()
  words(input).forEach(w => frequency.set(w, (frequency.get(w) ?? 0) + 1))
  return sentences.map((sentence, index) => {
    const tokens = words(sentence)
    const score = tokens.reduce((sum, w) => sum + (frequency.get(w) ?? 0), 0) / Math.sqrt(Math.max(tokens.length, 1))
    return { sentence, index, score: score + (index === 0 ? 1 : 0) }
  }).sort((a, b) => b.score - a.score).slice(0, count)
    .sort((a, b) => a.index - b.index).map(s => s.sentence).join(' ')
}

export function SummaryPage() {
  const [input, setInput] = useState('')
  const [summary, setSummary] = useState('')
  const [length, setLength] = useState(3)
  const [message, setMessage] = useState('')
  const output = useRef<HTMLTextAreaElement>(null)
  const paste = async () => {
    try {
      const text = await navigator.clipboard.readText()
      setInput(text.slice(0, LIMIT))
      setSummary('')
      setMessage(text.length > LIMIT ? 'Clipboard text was trimmed to 12,000 characters.' : 'Text pasted.')
    } catch { setMessage('Clipboard access was unavailable. Paste directly into the text box with Ctrl+V or Command+V.') }
  }
  const copy = async () => {
    try { await navigator.clipboard.writeText(summary); setMessage('Summary copied.') }
    catch { output.current?.focus(); output.current?.select(); setMessage('Summary selected. Use Ctrl+C or Command+C to copy.') }
  }
  return <div className="summary-workspace">
    <div className="summary-heading"><span className="summary-icon"><FileText size={22} /></span>
      <div><h2>Text Summarizer</h2><p>Paste notes or a report to extract key sentences locally in your browser.</p></div>
    </div>
    <div className="summary-grid">
      <div className="summary-panel">
        <div className="summary-label"><label htmlFor="summary-input">Source text</label>
          <button className="mini-action" onClick={() => { void paste() }}><ClipboardPaste size={15} /> Paste</button></div>
        <textarea id="summary-input" value={input} maxLength={LIMIT} placeholder="Paste text here…"
          onChange={e => { setInput(e.target.value); setSummary(''); setMessage('') }} />
        <div className="summary-foot"><span>{input.length.toLocaleString()} / 12,000 characters</span>
          <button className="mini-action" disabled={!input && !summary} onClick={() => { setInput(''); setSummary(''); setMessage('Cleared.') }}><Trash2 size={15} /> Clear</button></div>
      </div>
      <div className="summary-panel">
        <div className="summary-label"><label htmlFor="summary-output">Summary</label>
          <button className="mini-action" disabled={!summary} onClick={() => { void copy() }}><Copy size={15} /> Copy</button></div>
        <textarea ref={output} id="summary-output" readOnly value={summary} placeholder="Your summary will appear here…" />
        <div className="summary-foot"><span>Extractive summary · no server upload</span>{summary && <DrawCheck />}</div>
      </div>
    </div>
    <div className="summary-actions">
      <label>Length <select value={length} onChange={e => { setLength(Number(e.target.value)); setSummary(''); setMessage('') }}>
        <option value={2}>Short · 2 sentences</option><option value={3}>Medium · 3 sentences</option><option value={5}>Long · 5 sentences</option>
      </select></label>
      <button className="pg-primary" disabled={!input.trim()} onClick={() => { setSummary(summarizeText(input, length)); setMessage('Summary ready.') }}>
        <Sparkles size={17} /> Summarize
      </button>
    </div>
    <p className="summary-status" role="status">{message}</p>
  </div>
}
