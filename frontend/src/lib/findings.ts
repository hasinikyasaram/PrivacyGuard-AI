import type { MetricsResponse, SessionSummary } from '@/types'

export type ExportFormat = 'pdf' | 'docx'

export function buildFindings(metrics: MetricsResponse | null, sessions: SessionSummary[]): string[] {
  if (!metrics) return ['Waiting for a security snapshot. Run a scenario or refresh the connection.']
  const findings = [
    `The gateway processed ${metrics.total_requests} requests across ${metrics.total_sessions} observed sessions. ${metrics.allowed_requests} were allowed and ${metrics.limited_requests} were limited.`,
    `${metrics.suspicious_sessions} sessions are currently marked medium or high risk. ${metrics.active_restrictions} restrictions are active; ${metrics.recovered_sessions} sessions have confirmed recovery.`,
  ]
  const notable = [...sessions].filter(s => s.risk_level !== 'low').sort((a, b) => b.anomaly_score - a.anomaly_score)[0]
  if (notable) {
    const signals = notable.corroborating_signals.slice(0, 3).map(s => s.replace(/_/g, ' ')).join(', ')
    findings.push(`The highest-scoring flagged session has a relative anomaly indicator of ${notable.anomaly_score.toFixed(3)}${signals ? ' with signals including ' + signals : ''}. Review its evidence in Investigations before drawing conclusions.`)
  } else {
    findings.push('No medium- or high-risk session is present in the loaded session list. Run a scenario to inspect how the detector responds.')
  }
  findings.push(metrics.detector.degraded
    ? 'The detector is in rules-only fallback. Model-based interpretation is currently unavailable.'
    : 'The detector is using its loaded model. An anomaly score measures unusual behavior and does not establish that a visitor is a bot.')
  return findings
}

const encoder = new TextEncoder()
const ascii = (s: string) => s.normalize('NFKD').replace(/[^\x20-\x7e]/g, ' ')
function wrap(s: string, width: number): string[] {
  const words = ascii(s).split(/\s+/)
  const lines: string[] = []
  let line = ''
  for (let word of words) {
    while (word.length > width) {
      if (line) { lines.push(line); line = '' }
      lines.push(word.slice(0, width)); word = word.slice(width)
    }
    if (line && (line + ' ' + word).length > width) { lines.push(line); line = '' }
    line += (line ? ' ' : '') + word
  }
  if (line) lines.push(line)
  return lines
}

function pdfBytes(findings: string[], date: string): Uint8Array {
  const lines = ['PrivacyGuard AI - Security findings', date, '', ...findings.flatMap(f => [...wrap(f, 85), '']), 'Interpretations are suggestions for review.']
  const pages: string[][] = []
  for (let i = 0; i < lines.length; i += 46) pages.push(lines.slice(i, i + 46))
  const objects: string[] = ['', '', '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
  const pageIds: number[] = []
  pages.forEach(page => {
    const pageId = objects.length + 1
    const streamId = pageId + 1
    pageIds.push(pageId)
    const stream = 'BT /F1 11 Tf 15 TL 48 790 Td\n' + page.map((line, i) =>
      (i ? 'T* ' : '') + '(' + line.replace(/([\\()])/g, '\\$1') + ') Tj').join('\n') + '\nET'
    objects.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents ${streamId} 0 R >>`)
    objects.push(`<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`)
  })
  objects[0] = '<< /Type /Catalog /Pages 2 0 R >>'
  objects[1] = `<< /Type /Pages /Kids [${pageIds.map(id => id + ' 0 R').join(' ')}] /Count ${pageIds.length} >>`
  let pdf = '%PDF-1.4\n'
  const offsets = [0]
  objects.forEach((obj, i) => { offsets.push(pdf.length); pdf += `${i + 1} 0 obj\n${obj}\nendobj\n` })
  const xref = pdf.length
  pdf += 'xref\n0 ' + offsets.length + '\n0000000000 65535 f \n'
  pdf += offsets.slice(1).map(n => String(n).padStart(10, '0') + ' 00000 n \n').join('')
  pdf += `trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`
  return encoder.encode(pdf)
}

const xml = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&apos;')
function crc32(bytes: Uint8Array) {
  let crc = 0xffffffff
  for (const byte of bytes) {
    crc ^= byte
    for (let j = 0; j < 8; j++) crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1))
  }
  return (crc ^ 0xffffffff) >>> 0
}
function zip(files: Record<string, string>): Uint8Array {
  const chunks: Uint8Array[] = [], central: Uint8Array[] = []
  let offset = 0, centralSize = 0
  const header = (size: number) => { const b = new Uint8Array(size); return { b, v: new DataView(b.buffer) } }
  for (const [name, content] of Object.entries(files)) {
    const n = encoder.encode(name), data = encoder.encode(content), crc = crc32(data)
    const local = header(30)
    local.v.setUint32(0, 0x04034b50, true); local.v.setUint16(4, 20, true)
    local.v.setUint32(14, crc, true); local.v.setUint32(18, data.length, true); local.v.setUint32(22, data.length, true); local.v.setUint16(26, n.length, true)
    const c = header(46)
    c.v.setUint32(0, 0x02014b50, true); c.v.setUint16(4, 20, true); c.v.setUint16(6, 20, true)
    c.v.setUint32(16, crc, true); c.v.setUint32(20, data.length, true); c.v.setUint32(24, data.length, true); c.v.setUint16(28, n.length, true); c.v.setUint32(42, offset, true)
    chunks.push(local.b, n, data); central.push(c.b, n)
    offset += 30 + n.length + data.length; centralSize += 46 + n.length
  }
  const end = header(22), count = Object.keys(files).length
  end.v.setUint32(0, 0x06054b50, true); end.v.setUint16(8, count, true); end.v.setUint16(10, count, true)
  end.v.setUint32(12, centralSize, true); end.v.setUint32(16, offset, true)
  const out = new Uint8Array(offset + centralSize + 22)
  let pos = 0
  for (const part of [...chunks, ...central, end.b]) { out.set(part, pos); pos += part.length }
  return out
}
function wordBytes(findings: string[], date: string) {
  const para = (s: string) => '<w:p><w:r><w:t xml:space="preserve">' + xml(s) + '</w:t></w:r></w:p>'
  return zip({
    '[Content_Types].xml': '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
    '_rels/.rels': '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
    'word/document.xml': '<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' +
      ['PrivacyGuard AI - Security findings', date, ...findings, 'Interpretations are suggestions for review.'].map(para).join('') + '<w:sectPr/></w:body></w:document>',
  })
}
export function exportFindings(format: ExportFormat, findings: string[]) {
  const date = new Date().toISOString()
  const bytes = format === 'pdf' ? pdfBytes(findings, date) : wordBytes(findings, date)
  const type = format === 'pdf' ? 'application/pdf' : 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
  const blob = new Blob([new Uint8Array(bytes).buffer], { type })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url; link.download = 'privacyguard-findings-' + date.slice(0, 10) + '.' + format
  document.body.appendChild(link); link.click(); link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
