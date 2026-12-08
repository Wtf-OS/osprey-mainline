from pathlib import Path
p=Path('android17-port/performance/cleanup-camera-own-test-videos.py');s=p.read_text();s=s.replace("actual=shell('sha256sum '+shlex.quote(remote)).split()[0];assert actual==digest,(name,actual,digest)","if shell('test -e '+shlex.quote(remote)+' && echo exists || echo absent')=='absent':\n   manifest.append({'name':name,'archive':local,'bytes':path.stat().st_size,'sha256':digest,'status':'already_absent'});continue\n  actual=shell('sha256sum '+shlex.quote(remote)).split()[0];assert actual==digest,(name,actual,digest)")
s=s.replace("assert 'Deleted 1 rows' in result,result","# This platform's content command returns no text on successful delete.\n  assert 'Row:' not in shell('content query --uri '+uri+'/'+str(ident))")
p.write_text(s)
