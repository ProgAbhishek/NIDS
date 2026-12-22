import { lazy, Suspense, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { LayoutDashboard, ScanLine, History, Layers, FileStack, ExternalLink, PanelLeft, RefreshCw, Cpu, ChevronRight, ShieldCheck } from 'lucide-react'
import { loadWorkspace, message, pct, type Workspace } from './services/api'
import { Results } from './components/Results'
import { Analyze, Batch } from './pages/Analyze'
import '@fontsource-variable/inter'
import '@fontsource/ibm-plex-mono/500.css'
import './style.css'

// Leave the charting library out of the initial bundle for direct links to the scanner.
const Overview = lazy(() => import('./pages/Overview'))

const pages = [
  ['overview', 'Overview', LayoutDashboard],
  ['analyze', 'Analyze flow', ScanLine],
  ['batch', 'Batch scan', FileStack],
  ['history', 'History', History],
  ['model', 'Model details', Layers],
] as const

function Model({data}: {data: Workspace}) {
  const {info,metrics} = data
  return <>
    <div className="heading"><div><h1>Model details</h1><p>Random Forest · UNSW-NB15 · Version {info.version}</p></div></div>
    <section className="card"><h2>Classifier</h2>
      <div className="counts">{[['Input fields',info.features.length],['Decision threshold',info.threshold.toFixed(2)],['ROC-AUC',metrics.full.roc_auc.toFixed(4)],['F1 score',pct(metrics.full.f1)]].map(([k,v])=>
        <div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div>
      <p>At this threshold, {pct(metrics.full.false_positive_rate)} of normal test flows raised false alarms. Review flagged flows before taking action.</p>
      <p className="mt-4">scikit-learn {info.sklearn} · SHA-256</p><div className="mono break-all">{info.model_sha256}</div>
    </section>
    <section className="card"><h2>Input schema</h2><p className="my-4">Use unscaled measurements. Unknown categories receive code −1.</p>
      {Object.entries(info.categories).map(([name,values])=><details key={name}><summary>{name} · {values.length} categories</summary><p className="pb-4">{values.join(', ')}</p></details>)}
      <details><summary>Numeric fields</summary><p>{info.features.filter(k=>!info.categories[k]).join(', ')}</p></details>
    </section>
  </>
}

function App() {
  const [hash,setHash] = useState(location.hash)
  const [open,setOpen] = useState(false)
  const [data,setData] = useState<Workspace>()
  const [error,setError] = useState('')
  const [loading,setLoading] = useState(false)
  const [page,title] = pages.find(([key])=>hash==='#'+key) ?? pages[0]
  async function refresh() {
    setLoading(true)
    try {setData(await loadWorkspace());setError('')}
    catch(e){setError(message(e))}
    finally {setLoading(false)}
  }
  useEffect(()=>{
    function navigate(){setHash(location.hash);setOpen(false);window.scrollTo(0,0)}
    window.addEventListener('hashchange',navigate)
    refresh()
    return ()=>window.removeEventListener('hashchange',navigate)
  },[])
  return <>
    {open && <button className="shade" aria-label="Close navigation" onClick={()=>setOpen(false)}/>}
    <aside className={open?'opened':''}>
      <a className="brand" href="#overview"><svg viewBox="0 0 40 44" aria-hidden="true"><path fill="#637bff" d="M20 1 38 8v13q0 14-18 22Q2 35 2 21V8Z"/><path stroke="white" strokeWidth="3" fill="none" strokeLinejoin="round" d="M7 22h7l4-10 5 19 4-9h6"/></svg>NIDS</a>
      <nav><small>Workspace</small>{pages.map(([key,label,Icon])=><a key={key} href={'#'+key} onClick={()=>setOpen(false)} aria-current={page===key?'page':undefined}><Icon/>{label}</a>)}
      <small>Resources</small><a href={data?.info.tab_history ? '/api/docs' : 'http://127.0.0.1:8000/docs'} target="_blank" rel="noreferrer"><ExternalLink/>API docs</a></nav>
      <div className="sideFoot"><Cpu/><div>Random Forest<small>{data?.info.tab_history ? 'Hosted model' : 'Local model'} {data && '· v'+data.info.version}</small></div></div>
    </aside>
    <main>
      <header>
        <button className="mobile btn icon" aria-label="Menu" onClick={()=>setOpen(!open)}><PanelLeft/></button>
        <span className="crumb">Workspace <ChevronRight/></span><b>{title}</b>
        <div className={'connection '+(error?'offline':'')}><i/>{error?'API offline':loading?'Connecting':'API connected'}</div>
        <button className="btn icon" title="Refresh dashboard" aria-label="Refresh dashboard" disabled={loading} onClick={refresh}><RefreshCw className={loading?'animate-spin':''}/></button>
      </header>
      <div className="content">
        {error && <div className="warn" role="alert">{error} Refresh to retry. {data && 'Showing the last loaded data.'}</div>}
        {!data && !error && <p>Loading dashboard…</p>}
        {data && <>
          {page==='overview' && <Suspense fallback={<p>Loading charts…</p>}><Overview data={data}/></Suspense>}
          {page==='analyze' && <Analyze data={data} refresh={refresh}/>}
          {page==='batch' && <Batch data={data} refresh={refresh}/>}
          {page==='history' && <><div className="heading"><div><h1>Prediction history</h1><p>Up to 1,000 recent decisions stored {data.info.tab_history ? 'in this browser tab' : 'on this computer'}, newest first.</p></div></div><section className="card"><Results rows={data.history}/></section></>}
          {page==='model' && <Model data={data}/>}
          <footer><ShieldCheck/> Offline flow analysis · No live packet capture</footer>
        </>}
      </div>
    </main>
  </>
}
createRoot(document.getElementById('root')!).render(<App/>)
