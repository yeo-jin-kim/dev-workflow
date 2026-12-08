"""Validate fixed scenario membership and exact production runtime bindings."""
from pathlib import Path
import hashlib,json,sys
out,root,scenario=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
r=json.loads((out/'browser-result.json').read_text())
expected_a=['source_changed_while_planning','mode_changed_while_planning','unchanged_valid_plan_can_generate','replan_blocks_previous_plan','failed_replan_stays_blocked','blocked_plan_stays_blocked','no_llm_execution_in_plan_tests']
expected_b=['non_json_502','non_json_200','network_failure_has_actionable_message','json_rejection_preserves_reason','json_success_preserved','post_auth_and_body_preserved','get_cache_policy_preserved']
assert r['status']=='PASS' and 'HeadlessChrome' in r['userAgent']
assert [c['name'] for c in r['checks']]==expected_a+([] if scenario=='plan' else expected_b)
assert all(c['pass'] is True for c in r['checks'])
s=(root/'src/cora/visualization/topic_review.html').read_text();parts={'plan':s[s.index('let sourcePlan'):s.index('function draw()')],'request':s[s.index('async function request('):s.index('function adopt(')]}
hashes=json.loads((out/'runtime-hashes.json').read_text())
for key,runtime in parts.items():assert (out/(key+'-runtime.js')).read_text()==runtime and hashes[key]==hashlib.sha256(runtime.encode()).hexdigest()
(out/'evaluation-report.json').write_text(json.dumps({'status':'PASS','checks':len(r['checks']),'runtime_hashes':hashes,'limits':'Isolated production UI in actual Chrome with controlled API/fetch fixtures; no private sources, live model or graph edits.'},indent=2))
