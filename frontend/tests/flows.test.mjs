import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { parseCSV } from '../src/services/api.ts'

const info = { features:['proto','spkts','dur'], categories:{proto:['tcp']}, integers:['spkts'], limits:{} }

test('CSV preserves unknown categories and accepts reordered headers', () => {
  const rows = parseCSV('dur,proto,spkts\n0.1,"tcp",3\n1e-5,other,1',info)
  assert.deepEqual(rows,[{proto:'tcp',spkts:3,dur:.1},{proto:'other',spkts:1,dur:.00001}])
})

test('invalid CSVs do not become API requests', () => {
  const header = 'proto,spkts,dur\n'
  for (const line of ['tcp,3.2,0','tcp,1,','tcp,1,-1','tcp,2,NaN','tcp,1','tcp,1,3,4','tcp,1,0\n'.repeat(1001)]) {
    assert.throws(() => parseCSV(header+line,info))
  }
  assert.throws(()=>parseCSV('proto,proto,dur\ntcp,tcp,0',info))
  assert.throws(()=>parseCSV(header+'tcp,1,0\nunknown,3,x',info),/Row 2/)
})

test('the displayed threshold agrees with the evaluation report', () => {
  const json = path => JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'))
  const chart = json('../src/benchmark.json')
  const report = json('../../docs/project_report/evaluation.json')
  assert.equal(chart.hash, report.model_sha256)
  for (const key of ['full','unseen']) {
    const metrics = report[key]
    assert.deepEqual(chart[key][50],[metrics.tp,metrics.fp])
    assert.equal(chart[key][0][0]+chart[key][0][1],metrics.rows)
  }
})
