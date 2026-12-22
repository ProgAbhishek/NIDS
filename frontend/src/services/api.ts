import Papa from 'papaparse'

export type Flow = Record<string, number | string>
export type Result = { prediction: 'Attack' | 'Normal'; attack_score: number; unknown_category: boolean; record: number }
export type Decision = Omit<Result, 'record'> & { id: number; time_utc: string; model_hash: string }
export type Info = {
  tab_history?: boolean; samples_available?: boolean
  version: string; classifier: string; threshold: number; features: string[]
  categories: Record<string, string[]>; integers: string[]; limits: Record<string, number>
  model_sha256: string; sklearn: string
}
export type Stats = {
  rows: number; tp: number; tn: number; fp: number; fn: number
  accuracy: number; precision: number; recall: number; f1: number
  false_positive_rate: number; roc_auc: number; average_precision: number
}
export type Metrics = { full: Stats; unseen: Stats; model_sha256: string; threshold: number }
export type Workspace = { info: Info; metrics: Metrics; history: Decision[]; example: Flow }

export async function api<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch('/api/' + path, {
    signal: AbortSignal.timeout(30000),
    ...(body === undefined ? {} : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
    })
  })
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    const detail = data?.detail
    if (Array.isArray(detail) && detail.length) {
      const [, ...location] = detail[0].loc
      if (typeof location[0] === 'number') location[0] = 'Row ' + (location[0] + 1)
      throw new Error(location.join(' / ') + ' — ' + detail[0].msg)
    }
    throw new Error(typeof detail === 'string' ? detail : 'The NIDS API could not complete this request.')
  }
  return data
}

export async function loadWorkspace(): Promise<Workspace> {
  const [info, metrics, history, example] = await Promise.all([
    api<Info>('model/info'), api<Metrics>('metrics'), api<Decision[]>('history?limit=1000'), api<Flow>('sample/example')
  ])
  return { info, metrics, history: info.tab_history ? tabHistory() : history, example }
}

// Hosted visitors keep only their decisions in this tab. Never save input flows.
const historyKey = 'nids.decisions.v1'
function tabHistory(): Decision[] {
  const rows = JSON.parse(sessionStorage.getItem(historyKey) ?? '[]')
  return Array.isArray(rows) ? rows : []
}

export function remember(info: Info, results: Result[]) {
  if (!info.tab_history) return
  const previous = tabHistory()
  const last = previous[0]?.id ?? 0
  const time_utc = new Date().toISOString().slice(0, 19).replace('T', ' ')
  const rows = results.map(({ prediction, attack_score, unknown_category }, index) => ({
    prediction, attack_score, unknown_category, time_utc,
    id: last + index + 1, model_hash: info.model_sha256
  }))
  sessionStorage.setItem(historyKey, JSON.stringify([...rows.reverse(), ...previous].slice(0, 1000)))
}

export const pct = (n: number) => (100 * n).toFixed(2) + '%'
export const count = (n: number) => n.toLocaleString('en-US')
export const message = (e: unknown) => e instanceof Error ? e.message : 'Request failed.'

// Keep category strings intact. In particular, "no" is a valid connection state.
export function validate(raw: Flow, info: Info): Flow {
  const flow: Flow = {}
  for (const field of info.features) {
    const text = String(raw[field] ?? '').trim()
    if (!text) throw new Error('Missing ' + field)
    if (info.categories[field]) {
      if (text.length > 64) throw new Error(field + ' exceeds 64 characters')
      flow[field] = text
    } else {
      const value = Number(text)
      if (!/^[+\-]?(?:\d+\.?\d*|\.\d+)(?:e[+\-]?\d+)?$/i.test(text) || !Number.isFinite(value) ||
          value < 0 || value > (info.limits[field] ?? 3.40282346e38) ||
          (info.integers.includes(field) && !Number.isSafeInteger(value))) {
        throw new Error('Invalid value for ' + field)
      }
      flow[field] = value
    }
  }
  return flow
}

export function parseCSV(text: string, info: Info): Flow[] {
  const parsed = Papa.parse<string[]>(text, { delimiter: ',', skipEmptyLines: 'greedy' })
  if (parsed.errors.length) throw new Error(parsed.errors[0].message)
  const [header, ...rows] = parsed.data
  if (!header || header.length !== info.features.length || !info.features.every(f => header.includes(f)))
    throw new Error('Use exactly the 42 template columns. Remove id, attack_cat and label.')
  if (!rows.length || rows.length > 1000) throw new Error('Choose a CSV containing 1 to 1,000 flow records.')
  return rows.map((values, i) => {
    try {
      if (values.length !== header.length) throw new Error('Wrong number of fields')
      return validate(Object.fromEntries(header.map((key, j) => [key, values[j]])), info)
    } catch (e) { throw new Error('Row ' + (i + 1) + ' — ' + message(e)) }
  })
}

export function download(rows: object[], name: string) {
  const csv = Papa.unparse(rows, { escapeFormulae: true })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  link.download = name + '.csv'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
