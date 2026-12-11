"""Untrusted failed/mutated browser evidence must fail even under Python -O."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];EVAL=ROOT/'contracts/dev-workflow/evaluations/console'
class ConsoleEvaluator(unittest.TestCase):
    def test_optimization_cannot_disable_failed_result_or_binding_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'target';(root/'tools').mkdir(parents=True);(root/'tools/development_console.html').write_text((ROOT/'tools/development_console.html').read_text());out=Path(directory)/'browser'
            subprocess.run([sys.executable,str(EVAL/'prepare.py'),str(root),str(out)],check=True)
            # Scenario names are extracted from the fixed evaluator's source, not candidate input.
            import ast
            tree=ast.parse((EVAL/'validate.py').read_text());names=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='expected' for t in n.targets))
            valid={'status':'PASS','userAgent':'HeadlessChrome synthetic negative-test fixture','checks':[{'name':name,'pass':True} for name in names]}
            cases=[];value=copy.deepcopy(valid);value['status']='FAIL';cases.append(value);value=copy.deepcopy(valid);value['checks'][0]['pass']=False;cases.append(value)
            for optimized in [False,True]:
                for value in cases:
                    (out/'browser-result.json').write_text(json.dumps(value));cmd=[sys.executable]+(['-O'] if optimized else [])+[str(EVAL/'validate.py'),str(out),str(root)];result=subprocess.run(cmd,capture_output=True,text=True);self.assertNotEqual(result.returncode,0);self.assertFalse((out/'evaluation-report.json').exists())
            (out/'browser-result.json').write_text(json.dumps(valid));(out/'runtime.html').write_text('mutated');result=subprocess.run([sys.executable,'-O',str(EVAL/'validate.py'),str(out),str(root)],capture_output=True,text=True);self.assertNotEqual(result.returncode,0);self.assertFalse((out/'evaluation-report.json').exists())
