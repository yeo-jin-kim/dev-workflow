sessionStorage.clear();history.replaceState(null,'',location.pathname);
const calls=[],fixtures={rows:{cora:[], 'dev-workflow':[]},states:{},delayRows:false,delayDetail:false,delayApproval:false};
const makeState=(id,project_id)=>({id,project_id,goal:'Fixture '+project_id,phase:'contract_ready',revision:1,approved:false,request:{seconds:300,cycles:2},plan:{summary:'Fixture contract',goal:'Synthetic only',allowed_paths:['README.md'],criteria:[{id:'quality',requirement:'Synthetic check'}],decisions:[]},draft_hash:'hash-'+id,context:{baseline:{inherited_commits:[]},verification:{}},history:[]});
window.fetch=async(path,options={})=>{const id=options.headers?.['X-Goal-Project']||'cora',body=options.body?JSON.parse(options.body):null;calls.push({path,id,body});let value;
if(path==='/api/session')value={token:'fixture-token'};
else if(path==='/api/goal-projects')value={default:'cora',projects:[{id:'cora',name:'CoRA fixture'},{id:'dev-workflow',name:'Workflow fixture'}]};
else if(path==='/api/goal-project')value={enabled:true,id,name:id==='cora'?'CoRA fixture':'Workflow fixture',description:'Synthetic API fixture only',max_seconds:300,max_cycles:2};
else if(path==='/api/goals'&&!body){if(id==='cora'&&fixtures.delayRows){fixtures.delayRows=false;return new Promise(resolve=>fixtures.releaseRows=()=>resolve(reply(fixtures.rows.cora)))}value=fixtures.rows[id]}
else if(path==='/api/goals'&&body){const key=id==='cora'?'a'.repeat(32):'b'.repeat(32);value=makeState(key,id);fixtures.states[key]=value;fixtures.rows[id]=[{id:key,goal:value.goal,phase:value.phase,updated_at:1,revision:1}]}
else if(path.endsWith('/stop')){const key=path.split('/')[3];value=fixtures.states[key]={...fixtures.states[key],phase:'stop_requested',stop:{at:1,reason:body.reason}}}
else if(path.endsWith('/approve')){value={...fixtures.states[path.split('/')[3]],approved:true,phase:'executing'};if(fixtures.delayApproval)return new Promise(resolve=>fixtures.releaseApproval=()=>resolve(reply(value)))}
else {value=fixtures.states[path.split('/')[3]];if(id==='cora'&&fixtures.delayDetail){fixtures.delayDetail=false;return new Promise(resolve=>fixtures.releaseDetail=()=>resolve(reply(value)))}}
return reply(value)};
function reply(value){return {ok:true,json:async()=>value,headers:{get:()=> 'application/json'}}}
