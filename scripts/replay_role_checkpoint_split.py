"""Authenticate and replay the independent four-epoch split trajectory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-checkpoint-split-v1'
PIN=(1460,'7ca84626285b2abe105da30f9b66b81a6d2b6235f35f1e98d3dd8caeb9becb33')
ORIGIN='c46514f8d66661de0b46c4d692ed248b226ee723'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old
    need=base.need
    digest=lambda raw:sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_checkpoint_split.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'split proof committed reader')
        return prior,digest(raw)

    before=bootstrap()
    need(not any(n=='tests' or n.startswith(('tests.','pokerlab')) for n in sys.modules),'split proof fresh math')

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-checkpoint-split',
                            labels=('observations','builds','objects'),packager='package_role_checkpoint_split1.py.txt')

    manifest,loaded,pins=load()
    files=loaded['observations']
    recorded=helper.decode(files['study/source-identity.json'])
    hashes=recorded['raw_sha256']
    need(recorded['head']==ORIGIN and len(hashes)==74 and set(hashes)==set(recorded['committed_blobs']) and
         set(hashes)=={n[len('study/source/'):] for n in files if n.startswith('study/source/')},
         'split proof original complete source inventory')
    objects=helper.GitObjects()
    captured={}
    for name,sha in hashes.items():
        raw=files['study/source/'+helper.safe_name(name)]
        blob=objects.tree(ORIGIN).get(name)
        need(digest(raw)==sha and recorded['committed_blobs'][name]==blob and
             (helper.source_bytes_match(raw,objects.body(ORIGIN,name),name,blob) or
              old.HISTORICAL_CHECKOUTS.get(name)==(sha,blob)),'split proof original raw/Git source')
        captured[name]=raw
    processes,_=helper.process_receipts(files)
    need(set(processes)=={'study/normal','study/optimized'} and all(x['exit']==0 for x in processes.values()) and
         files['logs/role-checkpoint-split-study1.exit'].strip()==b'0','split proof exact original exit inventory')
    summary=helper.decode(files['study/result.json'])
    need(summary['source_head']==ORIGIN and summary['source_files']==74 and len(summary['children'])==2,
         'split proof original complete report')
    outputs=summary['paired_outputs_sha256']
    need(len(outputs)==11 and 'result.json' in outputs,'split proof retained result census')

    boot="import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name='__main__')"
    for i,(mode,flags) in enumerate((('normal',[]),('optimized',['-O']))):
        inv=helper.decode(files['study/'+mode+'-invocation.json'])
        start=PureWindowsPath(inv['cwd']).parent/'role-checkpoint-split-study1'/(mode+'-results')
        args=[recorded['python_executable'],'-I','-S','-B',*flags,'-c',boot,inv['cwd'],
              'scripts.run_role_checkpoint_split_study','--compute',str(start)]
        need(inv['argv']==args and inv['source_head']==ORIGIN and inv['python_executable_sha256']==recorded['python_executable_sha256'] and
             files['study/'+mode+'/request.bin']==files['study/'+mode+'/stderr.bin']==b'' and
             summary['children'][i]==helper.decode(files['study/'+mode+'/process.json']),
             'split proof original exact invocation')
        pref='study/'+mode+'-results/'
        need({n[len(pref):] for n in files if n.startswith(pref)}==set(outputs) and
             all(digest(files[pref+n])==sha for n,sha in outputs.items()), 'split proof exact original retained outputs')
    need(files['study/normal/stdout.bin']==files['study/optimized/stdout.bin'],
         'split proof original paired standard output')

    from scripts.run_opponent_action_study import closure

    def current():
        names=closure(('scripts/run_role_checkpoint_split_study.py','tests/role_checkpoint_split_reference.py',
                       'tests/virtual_frozen_run_control.py'))
        need(set(names)==set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'split proof complete clean current math')
        for name,raw in names.items():
            need(raw.replace(b'\r\n',b'\n')==captured[name].replace(b'\r\n',b'\n'),'split proof current source pin')
        return {n:digest(b) for n,b in names.items()}

    math_before=current()
    from scripts.run_role_checkpoint_split_study import compute
    with TemporaryDirectory(prefix='role-checkpoint-split-replay-',dir=ROOT.parent) as directory:
        out=Path(directory)/'results'
        fresh=compute(out)
        need(fresh==helper.decode(files['study/normal/stdout.bin']) and {p.name for p in out.iterdir()}==set(outputs) and
             all((out/n).read_bytes()==files['study/normal-results/'+n]==files['study/optimized-results/'+n] for n in outputs),
             'split proof current independent exact raw transcripts and final policies')
    need(bootstrap()==before and current()==math_before and load()[2]==pins,'split proof final source/evidence drift')
    return {'status':'four-epoch-split-reference-replayed','source_head':ORIGIN,'source_files':74,'original_python_children':2,
            'continued_numeric_coordinates':fresh['coordinates'],'cases':fresh['cases'],'domain_refusals':fresh['domain_refusals'],
            'retained_outputs_sha256':outputs,'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'native_calls':0,'archived_source_executed':False,'quality_gate':None}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(p.parse_args().packet),indent=2))
