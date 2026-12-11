"""Run every discovered candidate test across three fixed bounded check groups.

This is a separate verification process, never an import into the live server.
"""
import hashlib,json,sys,unittest
from pathlib import Path
root=Path(sys.argv[1]).resolve();group=int(sys.argv[2])
if group not in range(3):raise SystemExit('Fixed group 0, 1 or 2 required')
sys.path.insert(0,str(root/'tools'));sys.path.insert(0,str(root/'tests'))
suite=unittest.defaultTestLoader.discover(str(root/'tests'))
def flatten(value):
    for test in value:
        if isinstance(test,unittest.TestSuite):yield from flatten(test)
        else:yield test
all_tests=list(flatten(suite))
if not all_tests:raise SystemExit('No candidate tests discovered')
selected=[test for test in all_tests if int(hashlib.sha256(test.id().encode()).hexdigest(),16)%3==group]
print(json.dumps({'discovered':len(all_tests),'group':group,'groups':3,'selected':len(selected)}),flush=True)
result=unittest.TextTestRunner(verbosity=1).run(unittest.TestSuite(selected))
raise SystemExit(0 if result.wasSuccessful() else 1)
