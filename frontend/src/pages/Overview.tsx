import { useState } from 'react'
import { Activity, ArrowRight, Crosshair, Database, Gauge, ScanLine, ChevronDown } from 'lucide-react'
import { Area, AreaChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { type Workspace, pct, count } from '../services/api'
import { Results } from '../components/Results'
import benchmark from '../benchmark.json'

function Curve({ subset, threshold }: {subset: 'full'|'unseen'; threshold: number}) {
  const counts = benchmark[subset]
  const points = counts.map(([tp,fp], step) => ({
    step, Precision: 100 * tp / (tp + fp), Recall: 100 * tp / counts[0][0]
  }))
  return <div className="curve">
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={points} margin={{ top: 13, right: 14, left: 0, bottom: 2 }}>
        <defs>{['#5365ed','#0cae96'].map((color,i)=><linearGradient key={color} id={'g'+i} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity={.18}/><stop offset="100%" stopColor={color} stopOpacity={.01}/>
        </linearGradient>)}</defs>
        <CartesianGrid vertical={false} stroke="#e4e8f1" strokeDasharray="4 4"/>
        <XAxis dataKey="step" type="number" domain={[0,100]} ticks={[0,20,40,60,80,100]} tickFormatter={n=>(n/100).toFixed(1)} tickLine={false} axisLine={false} tickMargin={10}/>
        <YAxis width={47} domain={[40,100]} ticks={[40,55,70,85,100]} tickFormatter={n=>n+'%'} axisLine={false} tickLine={false} tickMargin={9}/>
        <Tooltip labelFormatter={v=>'Threshold ' + (Number(v)/100).toFixed(2)} formatter={v=>Number(v).toFixed(2)+'%'} contentStyle={{borderRadius:10, fontSize:12}}/>
        <Area name="Recall" dataKey="Recall" stroke="#0aa891" fill="url(#g1)" strokeWidth={2.6} isAnimationActive={false}/>
        <Area name="Precision" dataKey="Precision" stroke="#5365ed" fill="url(#g0)" strokeWidth={2.6} isAnimationActive={false}/>
        <ReferenceLine x={threshold * 100} stroke="#76839b" strokeDasharray="5 4"/>
      </AreaChart>
    </ResponsiveContainer>
  </div>
}

export default function Overview({data}: {data: Workspace}) {
  const [subset,setSubset] = useState<'full'|'unseen'>('full')
  const m = data.metrics[subset]
  const alerts = m.tp + m.fp
  const cards = [
    {label:'Total flows',value:count(m.rows), icon:Database, note:'Evaluated records'},
    {label:'Accuracy',value:pct(m.accuracy), icon:Gauge, note:'Correct predictions'},
    {label:'Precision',value:pct(m.precision), icon:Crosshair, note:'Correct attack flags'},
    {label:'Recall',value:pct(m.recall), icon:Activity, note:'Attacks detected'}
  ]
  return <>
    <div className="heading">
      <div><h1>Detection overview</h1><p>Random Forest performance on UNSW-NB15</p></div>
      <div className="flex gap-3 flex-wrap">
        <label className="choice"><Database/><select aria-label="Evaluation dataset" value={subset} onChange={e=>setSubset(e.target.value as typeof subset)}>
          <option value="full">Full test set</option><option value="unseen">Unseen inputs</option>
        </select><ChevronDown/></label>
        <a href="#analyze" className="btn primary"><ScanLine/>Analyze flow</a>
      </div>
    </div>
    <div className="kpis">{cards.map(({label,value,icon:Icon,note})=>
      <article key={label} className="card kpi"><div className="flex justify-between items-center">{label}<span><Icon/></span></div>
        <strong>{value}</strong><small>{note}</small>
      </article>)}</div>
    <div className="charts">
      <section className="card">
        <div className="between"><h2>Threshold analysis</h2><span className="tag">Cutoff {data.metrics.threshold.toFixed(2)}</span></div>
        <div className="legend"><span><i/>Precision</span><span><i/>Recall</span></div>
        {benchmark.hash===data.metrics.model_sha256 ? <Curve subset={subset} threshold={data.metrics.threshold}/> :
          <p>Run scripts/dashboard_data.py for the current model, then rebuild the frontend.</p>}
        <div className="axis">Attack score threshold</div>
      </section>
      <section className="card split">
        <h2>Predicted classes</h2>
        <div className="ring" style={{background:'conic-gradient(#f27560 0 '+pct(alerts/m.rows)+', #15b39b 0)'}}>
          <div><strong>{count(m.rows)}</strong><small>Total flows</small></div>
        </div>
        {['Attack','Normal'].map((key,i)=>{
          const n = i ? m.rows-alerts : alerts
          return <div className={'classrow '+key} key={key}><i/>{key}<b>{count(n)}</b><span>{pct(n/m.rows)}</span></div>
        })}
      </section>
    </div>
    <section className="card outcomes">
      <h2>Prediction outcomes</h2>
      <div className="counts">{[['Detected attacks',m.tp],['Correctly cleared',m.tn],['False alarms',m.fp],['Missed attacks',m.fn]].map(([name,n])=>
        <div key={name}><small>{name}</small><strong>{count(Number(n))}</strong></div>)}</div>
    </section>
    <section className="card"><div className="between mb-4"><h2>Recent predictions</h2><a className="link" href="#history">View history <ArrowRight/></a></div><Results rows={data.history} preview/></section>
  </>
}
