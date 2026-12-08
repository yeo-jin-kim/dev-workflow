"""Export isolated production UI regression fixtures, without importing CoRA."""
from pathlib import Path
import hashlib
import json
import sys
root,out,scenario=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
out.mkdir(parents=True,exist_ok=True)
source=(root/'src/cora/visualization/topic_review.html').read_text()
plan=source[source.index('let sourcePlan'):source.index('function draw()')]
request=source[source.index('async function request('):source.index('function adopt(')]
(out/'plan-runtime.js').write_text(plan);(out/'request-runtime.js').write_text(request)
(out/'runtime-hashes.json').write_text(json.dumps({'plan':hashlib.sha256(plan.encode()).hexdigest(),'request':hashlib.sha256(request.encode()).hexdigest()}))
fixture='''<!doctype html><meta charset="utf-8"><select id="topic-source"><option value="a">Source A</option><option value="b">Source B</option></select><select id="topic-source-mode"><option value="summary">Summary</option><option value="original">Original</option></select><button id="topic-source-plan">Plan</button><button id="topic-generate" disabled>Generate</button><p id="topic-source-plan-status"></p><p id="topic-status"></p><select id="topic-filter"></select><input id="topic-search"><pre id="results">RUNNING</pre>'''
plan_setup='''const el=id=>document.getElementById(id);let busy=false,selected='',selectedLegacy='';let pending=[],calls=[];function status(v){el('topic-status').textContent=v}function draw(){}function loadSourceStatus(){}function adopt(){}function request(path,body){calls.push({path,body});return new Promise((resolve,reject)=>pending.push({resolve,reject,body}))}'''
plan_tests=r'''
function fresh(){pending=[];calls=[];busy=false;el('topic-source').value='a';el('topic-source-mode').value='summary';invalidateSourcePlan()}
function proposal(id='a',canGenerate=true){return {plan:{sourceId:id,mode:'summary',digest:'fixture-'+id,canGenerate,originalChars:100,inputChars:100,maxInputChars:23000}}}
async function run(){const checks=[];fresh();let wait=el('topic-source-plan').onclick();el('topic-source').value='b';el('topic-source').onchange();pending[0].resolve(proposal());await wait;checks.push({name:'source_changed_while_planning',pass:el('topic-generate').disabled});
fresh();wait=el('topic-source-plan').onclick();el('topic-source-mode').value='original';el('topic-source-mode').onchange();pending[0].resolve(proposal());await wait;checks.push({name:'mode_changed_while_planning',pass:el('topic-generate').disabled});
fresh();wait=el('topic-source-plan').onclick();pending[0].resolve(proposal());await wait;checks.push({name:'unchanged_valid_plan_can_generate',pass:!el('topic-generate').disabled});wait=el('topic-source-plan').onclick();checks.push({name:'replan_blocks_previous_plan',pass:el('topic-generate').disabled});pending[1].reject(Error('Controlled plan failure'));await wait;checks.push({name:'failed_replan_stays_blocked',pass:el('topic-generate').disabled});
fresh();wait=el('topic-source-plan').onclick();pending[0].resolve(proposal('a',false));await wait;checks.push({name:'blocked_plan_stays_blocked',pass:el('topic-generate').disabled});checks.push({name:'no_llm_execution_in_plan_tests',pass:calls.every(c=>c.path==='/topics/source-plan')});return checks;}
'''
finish="run().then(checks=>{const result={status:checks.every(c=>c.pass)?'PASS':'FAIL',checks};document.querySelector('#results').textContent=JSON.stringify(result);parent.postMessage({suite:'A',...result},location.origin)}).catch(e=>parent.postMessage({suite:'A',status:'FAIL',checks:[],error:e.stack},location.origin));"
(out/'a.html').write_text(fixture+'<script>'+plan_setup+'</script><script src="plan-runtime.js"></script><script>'+plan_tests+finish+'</script>')
request_tests=r'''
const data={token:'fixture-token'};let fixture;
window.fetch=async(path,options)=>{if(fixture.network)throw TypeError('Failed to fetch');fixture.path=path;fixture.options=options;return {ok:fixture.status>=200&&fixture.status<300,status:fixture.status,headers:{get:()=>fixture.html?'text/html':'application/json'},json:async()=>{if(fixture.html)throw SyntaxError('Unexpected token < private HTML body');return fixture.body},text:async()=>fixture.html?'<html>private HTML body</html>':JSON.stringify(fixture.body)}};
async function attempt(value){fixture=value;try{return {value:await request('/topics/api')}}catch(error){return {error}}}
async function run(){const checks=[];for(const code of [502,200]){const r=await attempt({status:code,html:true});checks.push({name:'non_json_'+code,pass:r.error?.code==='non_json_response'&&r.error.httpStatus===code&&!r.error.message.includes('<html>')&&!r.error.message.includes('private HTML body')&&/[가-힣]/.test(r.error.message)})}
let r=await attempt({network:true});checks.push({name:'network_failure_has_actionable_message',pass:r.error?.code==='network_error'&&/[가-힣]/.test(r.error.message)});
r=await attempt({status:409,body:{error:'Stale approved scope'}});checks.push({name:'json_rejection_preserves_reason',pass:r.error?.message.includes('Stale approved scope')});r=await attempt({status:200,body:{ok:'fixture-success'}});checks.push({name:'json_success_preserved',pass:r.value?.ok==='fixture-success'});
fixture={status:200,body:{ok:true}};await request('/topics/plan',{sourceId:'fixture-source'});checks.push({name:'post_auth_and_body_preserved',pass:fixture.options.method==='POST'&&fixture.options.headers['X-Topic-Token']==='fixture-token'&&JSON.parse(fixture.options.body).sourceId==='fixture-source'});fixture={status:200,body:{ok:true}};await request('/topics/api');checks.push({name:'get_cache_policy_preserved',pass:fixture.options.cache==='no-store'});return checks;}
run().then(checks=>{const result={status:checks.every(c=>c.pass)?'PASS':'FAIL',checks};document.querySelector('#results').textContent=JSON.stringify(result);parent.postMessage({suite:'B',...result},location.origin)}).catch(e=>parent.postMessage({suite:'B',status:'FAIL',checks:[],error:e.stack},location.origin));
'''
(out/'b.html').write_text('<!doctype html><meta charset="utf-8"><pre id="results">RUNNING</pre><script src="request-runtime.js"></script><script>'+request_tests+'</script>')
suites=['A'] if scenario=='plan' else ['A','B']
parent='''const suites=SUITES,received={};window.addEventListener('message',event=>{const name=event.data?.suite;if(event.origin!==location.origin||!suites.includes(name)||event.source!==document.getElementById(name).contentWindow)return;received[name]=event.data;if(suites.every(s=>received[s])){const checks=suites.flatMap(s=>(received[s].checks||[]).map(c=>({...c,suite:s})));document.querySelector('#results').textContent=JSON.stringify({status:suites.every(s=>received[s].status==='PASS')?'PASS':'FAIL',checks,userAgent:navigator.userAgent,suites:received});}});'''.replace('SUITES',json.dumps(suites))
(out/'index.html').write_text('<!doctype html><meta charset="utf-8"><h1>Source review regression</h1><pre id="results">RUNNING</pre><script>'+parent+'</script>'+''.join('<iframe id="'+s+'" src="'+s.lower()+'.html" hidden></iframe>' for s in suites))
