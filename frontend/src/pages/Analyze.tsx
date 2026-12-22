import { useRef, useState } from 'react'
import { ArrowDownToLine, FileUp, Play, ScanLine, Shuffle } from 'lucide-react'
import { type Flow, type Result, type Workspace, api, download, message, remember, parseCSV, pct, validate } from '../services/api'
import { Badge, Results } from '../components/Results'

type Props = { data: Workspace; refresh: () => void }
const groups = ['Connection','Volume and speed','Loss and timing','TCP connection','Packet size and HTTP','Connection history','Application and context']
const starts = [0,4,13,19,26,30,36,42]

export function Analyze({data,refresh}:Props) {
  const [flow,setFlow] = useState(data.example)
  const [label,setLabel] = useState('any')
  const [actual,setActual] = useState<string>()
  const [source,setSource] = useState('Synthetic example')
  const [result,setResult] = useState<Result>()
  const [error,setError] = useState('')
  const [busy,setBusy] = useState(false)
  async function run(sample: boolean) {
    setBusy(true); setError(''); setResult(undefined)
    try {
      if (sample) {
        const record = await api<{flow:Flow;actual_label:number}>('sample/random?label='+label)
        setFlow(record.flow); setActual(record.actual_label ? 'Attack' : 'Normal'); setSource('Test sample')
      } else {
        const decision = await api<Result>('predict',validate(flow,data.info))
        setResult(decision)
        remember(data.info, [decision])
        refresh()
      }
    } catch (e) {setError(message(e))} finally {setBusy(false)}
  }
  return <>
    <div className="heading"><div><h1>Analyze flow</h1><p>Use the example or edit the 42 measurements below. {data.info.tab_history && 'Only submit non-sensitive test data to this public service.'}</p></div></div>
    <section className="card">
      <div className="between"><h2>{source}</h2>
        <div className="flex gap-2 flex-wrap">
          {data.info.samples_available && <>
          <select className="btn" aria-label="Sample type" disabled={busy} value={label} onChange={e=>setLabel(e.target.value)}>
            <option value="any">Any class</option><option value="normal">Normal</option><option value="attack">Attack</option>
          </select>
          <button className="btn" disabled={busy} onClick={()=>run(true)}><Shuffle/>Load sample</button>
          </>}
          <button className="btn primary" disabled={busy} onClick={()=>run(false)}><ScanLine/>{busy?'Working…':'Analyze flow'}</button>
        </div>
      </div>
      {error && <p className="warn" role="alert">{error}</p>}
      {result && <div className="result" role="status">
        <Badge row={result}/><b>{pct(result.attack_score)} attack score</b>
        <span>Cutoff {data.info.threshold.toFixed(2)}</span>{actual && <span>Actual class · {actual}</span>}
        {result.unknown_category && <span>Review unknown category</span>}
      </div>}
      <p className="my-4">An attack flag calls for review. The score is not a calibrated probability.</p>
      {groups.map((group,i)=><details key={group} open={i===0}>
        <summary>{group}</summary>
        <div className="fields">{data.info.features.slice(starts[i],starts[i+1]).map(k=>
          <label key={k}>{k}<input disabled={busy} value={flow[k]} list={data.info.categories[k] ? k : undefined}
            onChange={e=>{setFlow({...flow,[k]:e.target.value});setResult(undefined);setActual(undefined);setSource('Custom flow');setError('')}}/>
            {data.info.categories[k] && <datalist id={k}>{data.info.categories[k].map(v=><option key={v} value={v}/>)}</datalist>}
          </label>)}</div>
      </details>)}
      <button className="link mt-4" disabled={busy} onClick={()=>{setFlow(data.example);setSource('Synthetic example');setResult(undefined);setError('');setActual(undefined)}}>Restore example</button>
    </section>
  </>
}

export function Batch({data,refresh}: Props) {
  const input = useRef<HTMLInputElement>(null)
  const [flows,setFlows] = useState<Flow[]>([])
  const [name,setName] = useState('')
  const [rows,setRows] = useState<Result[]>([])
  const [error,setError] = useState('')
  const [busy,setBusy] = useState(false)
  async function select(file?: File) {
    if (!file || busy) return
    setBusy(true);setName('');setFlows([]);setRows([]);setError('')
    try {
      if (file.size>5*1024*1024) throw new Error('Select a CSV under 5 MB.')
      setFlows(parseCSV(await file.text(),data.info)); setName(file.name)
    } catch(e) {setError(message(e))} finally {setBusy(false)}
  }
  async function scan() {
    setBusy(true);setError('')
    try {
      const decisions = await api<Result[]>('predict/batch',flows)
      setRows(decisions)
      remember(data.info, decisions)
      refresh()
    }
    catch(e) {setError(message(e))} finally {setBusy(false)}
  }
  return <>
    <div className="heading"><div><h1>Batch scan</h1><p>Classify up to 1,000 recorded flows in one CSV file. {data.info.tab_history && 'Only submit non-sensitive test data to this public service.'}</p></div>
      <button className="btn" onClick={()=>download([data.example],'nids-template')}><ArrowDownToLine/>Download template</button></div>
    <section className="card">
      <input type="file" className="hidden" accept=".csv" aria-label="Flow CSV" ref={input} onChange={e=>{select(e.target.files?.[0]);e.target.value=''}}/>
      <button className="drop" disabled={busy} onClick={()=>input.current?.click()} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();select(e.dataTransfer.files[0])}}>
        <FileUp/><b>{name || 'Choose a CSV or drop it here'}</b>
        {name ? flows.length+' valid record'+(flows.length===1?'':'s')+' · Choose another file' : '42 feature columns · 5 MB maximum'}
      </button>
      {error && <p role="alert" className="warn">{error}</p>}
      <div className="between mt-5"><p>Omit id, attack_cat and label. Results follow the original row order.</p>
        <button className="btn primary" disabled={!flows.length || busy || !!rows.length} onClick={scan}><Play/>{busy?'Working…':'Run scan'}</button></div>
    </section>
    {!!rows.length && <section className="card"><h2 className="mb-4">{rows.length} scanned · {rows.filter(r=>r.prediction==='Attack').length} flagged</h2><Results rows={rows}/></section>}
  </>
}
