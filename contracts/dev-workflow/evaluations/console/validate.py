"""Bind fixed browser scenarios to exact production HTML and immutable harness."""
import hashlib,json,sys
from pathlib import Path
out,root=Path(sys.argv[1]),Path(sys.argv[2]);r=json.loads((out/'browser-result.json').read_text())
expected=['registered_targets_visible','new_target_has_separate_input','project_input_restored','create_routes_to_selected_target','old_project_rows_ignored','other_project_draft_retained','workflow_create_has_own_binding','history_links_bind_project','old_project_detail_ignored','target_locked_during_approval','approval_keeps_original_target','active_goal_has_stop_action','stop_request_binds_exact_goal','pending_stop_prevents_duplicate_and_followup','verified_stop_offers_only_new_followup']
def require(condition,reason):
    if not condition:raise ValueError(reason)
require(r['status']=='PASS' and 'HeadlessChrome' in r['userAgent'],'Actual Chrome pass required')
require([c['name'] for c in r['checks']]==expected and all(c['pass'] is True for c in r['checks']),'Fixed checks must all pass')
source=(root/'tools/development_console.html').read_text();digest=hashlib.sha256(source.encode()).hexdigest()
require((out/'runtime.html').read_text()==source and json.loads((out/'runtime-hash.json').read_text())['sha256']==digest,'Candidate runtime changed')
setup=Path(__file__).with_name('setup.js').read_text();tests=Path(__file__).with_name('checks.js').read_text()
require((out/'index.html').read_text()==source.replace('<script>','<pre id="results">RUNNING</pre><script>'+setup+'</script><script>',1)+'<script>'+tests+'</script>','Fixed harness changed')
(out/'evaluation-report.json').write_text(json.dumps({'status':'PASS','checks':len(expected),'runtime_sha256':digest,'limits':'Actual Chrome and candidate UI, controlled synthetic APIs; HTTP/engine binding tested separately. No live model, arbitrary goal semantic proof or OS isolation.'},indent=2))
