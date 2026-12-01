"""Fresh committed exact physical range-geometry study in paired isolated modes."""
import argparse
import json
from pathlib import Path
import sys

from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.virtual_frozen_run_control import run_bounded_child

ENTRY='tests.role_private_support_geometry_reference'
LAUNCH="import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name='__main__')"
SOURCE=('scripts/run_role_private_support_geometry.py','tests/role_private_support_geometry_reference.py')
STDOUT_CAP=131072

def run(output):
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'geometry fresh sibling evidence only')
    names=closure(SOURCE)
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'geometry complete committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    output.mkdir()
    for n,raw in names.items():
        path=output/'source'/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}}))
    reports=[]
    for mode in ('normal','optimized'):
        flags=['-I','-S','-B']+(['-O'] if mode=='optimized' else [])
        argv=[sys.executable,*flags,'-c',LAUNCH,str(ROOT),ENTRY]
        (output/(mode+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
                      'python_optimized':int(mode=='optimized'),'stdin_bytes':0,'automatic_retries':0}))
        rc=run_bounded_child(argv,b'',output/mode,stdout_limit=STDOUT_CAP,timeout=120)
        need((rc['status'],rc['actual_exit_observed'],rc['returncode'],rc['failures'])==('exited',True,0,[]) and
             not (output/mode/'stderr.bin').read_bytes(),'actual independently checked geometry child exit '+mode)
        body=(output/mode/'stdout.bin').read_bytes()
        reports.append(body)
    need(reports[0]==reports[1],'geometry paired exact full report bytes')
    result=json.loads(reports[0])
    need(result['status']=='verified-exact-private-support-geometry' and result['native_calls']==0 and
         result['quality_evaluated'] is False and result['full_nlhe_quality_claim'] is False and
         result['expanded11_scalar_projection']['admitted'] is False,
         'geometry scope excludes native or quality admission')
    need(git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()),
         'geometry complete immutable source during actual processes')
    report={'status':'verified-paired-exact-private-support-geometry','source_head':head,'source_files':len(names),
            'actual_python_exits':2,'report_sha256':sha(reports[0]),'geometry':result}
    (output/'result.json').write_bytes(encode(report))
    print(encode(report).decode(),end='')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.output)
