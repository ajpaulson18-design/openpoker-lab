"""Exercise actual native two-bank storage on every independent T32 sampled row transition."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_proof9_cold_rows as builder
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_proof9_cold_rows_reference import case,control_files,historical_inputs,words,RESERVATION,REQUEST_CAP,OUTPUT_CAP
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(executable,output):
    executable,output=Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),'cold rows fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof9_cold_rows_matrix.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'cold rows complete committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    built=authenticate(executable,ROOT,builder.TARGET)
    output.mkdir()
    for n,b in names.items():
        path=output/'source'/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build-manifest.json').write_bytes(built[0])
    saved,census,pins=historical_inputs()
    actions=[]

    def invoke(label,query=None,reason=None,existing=False):
        scratch=output/(label+'-storage')
        if existing:
            scratch.mkdir();(scratch/'sentinel.bin').write_bytes(b'unchanged user scratch control')
        argv=[str(executable),'--controls' if query is None else str(query),str(scratch)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(built[0]),'executable_sha256':built[1]['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':None if query is None else sha(query.read_bytes())}))
        receipt=run_bounded_child(argv,b'',output/label,stdout_limit=4096,stderr_limit=4096,timeout=120)
        raw=(output/label/'stdout.bin').read_bytes();err=(output/label/'stderr.bin').read_bytes()
        code=0 if reason is None else 2
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,code,[]) and (bool(raw),bool(err))==(code==0,code==2) and
             (reason is None or reason.encode() in err),'cold rows exact observed native exit and stream '+label)
        if existing:need({p.name for p in scratch.iterdir()}=={'sentinel.bin'} and
                         (scratch/'sentinel.bin').read_bytes()==b'unchanged user scratch control',
                         'cold rows existing directory completely unchanged')
        actions.append({'label':label,'expected_exit':code,'diagnostic':reason})
        return raw,scratch

    raw,scratch=invoke('controls')
    need(raw.splitlines()==[b'COLD_ROWS_CONTROLS_PASS 10 4 3 0'] and
         {p.name:p.read_bytes() for p in scratch.iterdir()}==control_files(),'cold rows exact native transaction/guard physical images')
    results=[]
    for i in range(3):
        label=f'seed{i}'
        report,query,expected,physical,stdout=case(i,saved,census)
        input_path=output/(label+'-input.bin');input_path.write_bytes(query)
        # The independent oracle is retained outside the native owner.
        (output/(label+'-expected-observations.bin')).write_bytes(expected)
        (output/(label+'-expected-banks.bin')).write_bytes(physical)
        native,scratch=invoke(label,input_path)
        need(native.splitlines()==stdout.splitlines() and {p.name for p in scratch.iterdir()}=={'row-banks.bin','observations.bin'} and
            (scratch/'observations.bin').stat().st_size<=OUTPUT_CAP and
             (scratch/'row-banks.bin').read_bytes()==physical and (scratch/'observations.bin').read_bytes()==expected,
             'cold rows exact native committed checkpoint, receipts and full physical two-bank file')
        (output/(label+'-result.json')).write_bytes(encode(report));results.append(report)
        print(encode({k:report[k] for k in ('seed_index','final_receipt','physical_file_bytes','output_bytes')}).decode(),end='',flush=True)
    header=b'OPLCRI01'+words(1,0,32)
    for label,given,message,existing,scratch_expected in (
        ('wrong-magic',b'BAD_____ '+header[9:],'cold row request magic',False,False),
        ('wrong-epochs',b'OPLCRI01'+words(1,0,31),'cold row fixed proof9 storage-only input contract',False,False),
        ('truncated',header+b'OPLCRE01'+words(1,1),'cold row truncated input',False,True),
        ('preexisting-scratch',header,'cold row scratch directory must be fresh',True,True),
    ):
        query=output/(label+'-input.bin');query.write_bytes(given)
        _raw,scratch=invoke(label,query,message,existing)
        need(scratch.exists()==scratch_expected,'cold rows exact scratch publication boundary')
        if label=='truncated':
            need({p.name for p in scratch.iterdir()}=={'row-banks.bin','observations.bin'} and
                 not (scratch/'row-banks.bin').read_bytes() and
                 (scratch/'observations.bin').read_bytes()==b'OPLCRS01'+words(1,0,32,296,*RESERVATION),
                 'cold rows exact private partial state, no public result')
    need(git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()) and
         authenticate(executable,ROOT,builder.TARGET)==built and historical_inputs()[2]==pins,
         'cold rows complete unchanged source, native build and parent evidence')
    report={'status':'verified-native-proof9-cold-rows-storage-only','source_head':head,'source_files':len(names),
        'reservation':RESERVATION,'request_cap':REQUEST_CAP,'private_output_cap':OUTPUT_CAP,'results':results,
        'actions':actions,'native_calls':len(actions),'epochs_verified':sum(len(x['epochs']) for x in results),
        'native_training_calls':0,'native_T32_admitted':False,'quality_gate':False}
    (output/'result.json').write_bytes(encode(report))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.executable,a.output)
