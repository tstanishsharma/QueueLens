"""Collect local redistribution notices for bundled frontend runtime dependencies."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'frontend'
lock=json.loads((root/'package-lock.json').read_text())
parts=['QueueLens dashboard — third-party runtime dependency notices\n\nGenerated from the locked local packages. Original notices follow.\n']
for key,meta in sorted(lock['packages'].items()):
 if not key.startswith('node_modules/') or meta.get('dev'):continue
 folder=root/key
 if not folder.is_dir():continue
 pkg=json.loads((folder/'package.json').read_text())
 files=[p for p in folder.iterdir() if p.is_file() and p.name.lower() in ('license','license.md','license.txt','licence','licence.md','copying','ofl.txt')]
 parts.append('\n'+'='*70+'\n'+pkg.get('name',key)+' '+pkg.get('version','')+'\nLicense: '+str(pkg.get('license',meta.get('license','see upstream')))+'\n')
 if files:
  for path in files:parts.append(path.read_text(errors='replace'))
 else:parts.append('No standalone license file shipped at package root. See its package metadata and upstream distribution.\n')
(root/'THIRD_PARTY_NOTICES.txt').write_text('\n'.join(parts))
print('Saved frontend dependency notices')
