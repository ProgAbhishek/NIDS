import { useState } from 'react'
import { ArrowDownToLine, ChevronLeft, ChevronRight, History } from 'lucide-react'
import { type Decision, type Result, download, pct } from '../services/api'

type Row = Result | Decision
export function Badge({ row }: { row: Row }) {
  return <span className={'badge ' + row.prediction}><i />{row.prediction}</span>
}

export function Results({ rows, preview = false }: { rows: Row[]; preview?: boolean }) {
  const [filter, setFilter] = useState('All')
  const [page, setPage] = useState(0)
  const filtered = rows.filter(r => filter === 'All' || r.prediction === filter)
  const last = Math.max(0, Math.ceil(filtered.length / 10) - 1)
  const index = Math.min(page, last)
  const visible = preview ? rows.slice(0, 5) : filtered.slice(index * 10, index * 10 + 10)
  const history = rows.length > 0 && 'id' in rows[0]
  if (!rows.length) return <div className="empty"><History />Your predictions will appear here after you analyze a flow.</div>
  return <>
    {!preview && <div className="flex justify-between gap-3 flex-wrap mb-4">
      <div className="segments">{['All','Normal','Attack'].map(f =>
        <button key={f} aria-pressed={f === filter} onClick={() => { setPage(0); setFilter(f) }}>{f}</button>)}</div>
      <button className="btn" disabled={!filtered.length} onClick={() => download(filtered, history ? 'nids-history' : 'nids-batch')}><ArrowDownToLine/>Export CSV</button>
    </div>}
    <div className="overflow-x-auto"><table><thead><tr><th>Record</th>{history && <th>Time (UTC)</th>}<th>Prediction</th><th>Attack score</th><th>Categories</th></tr></thead>
      <tbody>{visible.map(r => <tr key={'id' in r ? r.id : r.record}>
        <td className="mono">#{String('id' in r ? r.id : r.record).padStart(4, '0')}</td>
        {'time_utc' in r && <td>{r.time_utc}</td>}
        <td><Badge row={r}/></td>
        <td><div className="flex items-center gap-3"><div className={'track ' + r.prediction}><i style={{width:pct(r.attack_score)}}/></div>{pct(r.attack_score)}</div></td>
        <td>{r.unknown_category ? 'Unknown value' : 'Known'}</td>
      </tr>)}</tbody></table></div>
    {!preview && <div className="flex items-center gap-3 mt-4 muted"><span className="mr-auto">{filtered.length} {filtered.length===1?'record':'records'}</span>
      <button className="btn icon" aria-label="Previous page" disabled={!index} onClick={()=>setPage(index-1)}><ChevronLeft/></button>
      {index+1} / {last+1}
      <button className="btn icon" aria-label="Next page" disabled={index===last} onClick={()=>setPage(index+1)}><ChevronRight/></button></div>}
  </>
}
