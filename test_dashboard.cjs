const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {execFileSync} = require('node:child_process');
const script = fs.readFileSync('dashboard.html','utf8').split('<script>')[1].split('</script>')[0];
const make = () => ({children:[], value:'', dataset:{},style:{setProperty(){}},setAttribute(){},focus(){},
  append(child){this.children.push(child)}, replaceChildren(){this.children=[]}});
const nodes = {};
const get = id => nodes[id] ??= make();
vm.runInNewContext(script, {document:{getElementById:get, createElement:make}});
const read = text => get('file').onchange({target:{files:[{size:text.length,text:async()=>text}]}});
(async () => {
  const text = execFileSync('python',['bench.py','recovery-key.json','recovery-report.json',
    '--evidence','recovery-evidence.json','--json'],{encoding:'utf8'});
  await read(text);
  assert.equal(get('rows').children.length,3);
  assert.equal(get('stats').children.length,4);
  get('search').value = 'MASK';
  get('search').oninput();
  assert.equal(get('rows').children[0].children[0].textContent,'masking');
  get('filter').value = 'FAIL';
  get('filter').onchange();
  assert.equal(get('rows').children[0].children[0].textContent,'No matches');
  const bad = JSON.parse(text);
  bad.counts.PASS = 4;
  await read(JSON.stringify(bad));
  assert.equal(get('rows').children.length,0);
  assert.match(get('summary').textContent,/Invalid/);
  const demo = JSON.parse(execFileSync('python',['-c',
    'from demo import demo; import json; print(json.dumps(demo()))'],{encoding:'utf8'}));
  await read(JSON.stringify(demo));
  assert.equal(get('rows').children.length,20);
  for(const edit of [
    d=>d.metrics.f1=1, d=>d.metrics.tp++, d=>d.metrics.brier=0,
    d=>d.comparison.paired.delta_pp=50, d=>d.comparison.changes.regressed.pop(),
    d=>d.comparison.baseline.inputs.key='other', d=>d.comparison.baseline.metrics.coverage=0,
    d=>d.comparison.state_agreement=0, d=>d.metrics.unsupported_fixes=0
  ]) {
    const tampered=JSON.parse(JSON.stringify(demo));
    edit(tampered);
    await read(JSON.stringify(tampered));
    assert.equal(get('rows').children.length,0);
    assert.match(get('summary').textContent,/Invalid/);
    assert.equal(get('html').disabled,true);
  }
  console.log('Dashboard import, filtering, paired results and edited summaries checked');
})().catch(error => {console.error(error);process.exitCode=1});
