"""Render actual candidate console in Chrome with explicit synthetic API data."""
import hashlib,json,sys
from pathlib import Path
root,out=Path(sys.argv[1]),Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
source=(root/'tools/development_console.html').read_text()
setup=(Path(__file__).with_name('setup.js')).read_text();tests=(Path(__file__).with_name('checks.js')).read_text()
(out/'runtime.html').write_text(source)
(out/'runtime-hash.json').write_text(json.dumps({'sha256':hashlib.sha256(source.encode()).hexdigest()}))
(out/'index.html').write_text(source.replace('<script>','<pre id="results">RUNNING</pre><script>'+setup+'</script><script>',1)+'<script>'+tests+'</script>')
