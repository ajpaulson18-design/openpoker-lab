"""Verify original menu-bound worksheet source and replay it rank free."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-menu-bounds-v2'
PIN=(1457,'e650d6cef27ddb55c6311c548ce79108e83c54d0c6fc944206607e22816cb328')
ORIGIN='55c9bcab66d779033b3e32de963a804ff97daa13'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as historical
    need=base.need
    digest=lambda raw:sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_menu_bounds.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'role menu bounds committed reader')
        return prior,digest(raw)

    before=bootstrap()
    need(not any(n=='tests' or n.startswith(('tests.','pokerlab')) for n in sys.modules), 'role menu bounds fresh math')

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-menu-bounds',
                            labels=('observations','builds','objects'),packager='package_role_menu_bounds1.py.txt')

    manifest,loaded,pins=load()
    files=loaded['observations']
    identity=helper.decode(files['study/source-identity.json'])
    hashes=identity['raw_sha256']
    need(identity['head']==ORIGIN and len(hashes)==20 and set(hashes)==set(identity['committed_blobs']) and
         set(hashes)=={n[len('study/source/'):] for n in files if n.startswith('study/source/')},
         'role menu bounds original complete source inventory')
    objects=helper.GitObjects()
    captured={}
    for name,sha in hashes.items():
        raw=files['study/source/'+helper.safe_name(name)]
        blob=objects.tree(ORIGIN).get(name)
        need(digest(raw)==sha and identity['committed_blobs'][name]==blob and
             (helper.source_bytes_match(raw,objects.body(ORIGIN,name),name,blob) or
              historical.HISTORICAL_CHECKOUTS.get(name)==(sha,blob)), 'role menu bounds original Git/raw source')
        captured[name]=raw
    processes,_=helper.process_receipts(files)
    need(set(processes)=={'study/normal','study/optimized'} and all(p['exit']==0 for p in processes.values()) and
         files['logs/role-menu-bounds-study2.exit'].strip()==b'0','role menu bounds exact original process exits')
    summary=helper.decode(files['study/result.json'])
    need(summary['source_head']==ORIGIN and summary['source_files']==20 and len(summary['processes'])==2,
         'role menu bounds original controller status')
    boot="import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name='__main__')"
    for i,(mode,flags) in enumerate((('normal',[]),('optimized',['-O']))):
        inv=helper.decode(files['study/'+mode+'-invocation.json'])
        args=[identity['python_executable'],'-I','-S','-B',*flags,'-c',boot,inv['cwd'],'scripts.forecast_role_menu_bounds']
        need(inv['argv']==args and inv['source_head']==ORIGIN and inv['python_executable_sha256']==identity['python_executable_sha256'] and
             summary['processes'][i]==helper.decode(files['study/'+mode+'/process.json']) and
             files['study/'+mode+'/request.bin']==files['study/'+mode+'/stderr.bin']==b'',
             'role menu bounds original exact invocation and stream')
    saved=files['study/normal/stdout.bin']
    need(saved==files['study/optimized/stdout.bin'] and digest(saved)==summary['stdout_sha256'],
         'role menu bounds original paired bytes')

    from scripts.run_opponent_action_study import closure

    def current():
        names=closure(('scripts/forecast_role_menu_bounds.py','tests/virtual_frozen_run_control.py'))
        need(set(names)=={n for n in captured if n.endswith('.py')} and
             not base.git('status','--porcelain','--untracked-files=all','--',*names), 'role menu bounds complete current source')
        for name,raw in names.items():
            need(raw.replace(b'\r\n',b'\n')==captured[name].replace(b'\r\n',b'\n'), 'role menu bounds current math pin')
        return {n:digest(b) for n,b in names.items()}

    math_before=current()
    from scripts.forecast_role_menu_bounds import report
    exact=report()
    lf=(json.dumps(exact,indent=2)+'\n').encode()
    # The original raw/hash comparisons above stay strict. Only the newly
    # derived report may differ by one uniform platform newline convention.
    need(saved in (lf,lf.replace(b'\n',b'\r\n')) and current()==math_before and bootstrap()==before and load()[2]==pins,
         'role menu bounds current exact proof and packet stability')
    return {'status':'menu-weighted-role-bounds-replayed','source_head':ORIGIN,'source_files':20,
            'original_processes':2,'original_stdout_sha256':digest(saved),'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'combined_bound':exact['census']['union_rows_slots_and_ticket_bound'],'frontier':exact['frontier'],
            'native_calls':0,'quality_gate':None}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(p.parse_args().packet),indent=2))
