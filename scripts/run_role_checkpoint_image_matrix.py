"""Run original compact checkpoint images through the bounded native import gate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from scripts import build_role_checkpoint_image as builder
from scripts.run_opponent_action_study import ROOT, closure, git, need


def run(executable,output):
    executable,output=Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'checkpoint image fresh external study')
    builder.register()
    names=closure(('scripts/run_role_checkpoint_image_matrix.py','tests/role_checkpoint_image_reference.py',
                   'tests/test_native_exact_reach.py','tests/virtual_frozen_run_control.py'))
    for name in (*builder.SOURCES,'scripts/build_native_exact_four_street.py',
                 'third_party/boost-multiprecision-1.92.0/manifest.json',
                 'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt',
                 'third_party/boost-multiprecision-1.92.0/headers.zip'):
        names[name]=(ROOT/name).read_bytes()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'checkpoint image frozen committed sources')
    head=git('rev-parse','HEAD').decode().strip()
    blobs={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    output.mkdir()
    digest=lambda raw:sha256(raw).hexdigest()

    def write(path,obj):
        (output/path).write_bytes((json.dumps(obj,indent=2)+'\n').encode())

    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    write('source-identity.json',{'head':head,'python_optimized':sys.flags.optimize,'python_version':sys.version,
          'raw_sha256':{n:digest(b) for n,b in names.items()},'committed_blobs':{n:blobs[n] for n in names}})
    from scripts import joint_evidence_archive as archive, replay_joint_two_epoch_packet as helper
    from scripts import replay_role_seeded_checkpoint as parent
    from scripts.run_role_seeded_checkpoint_matrix import cases
    from tests.test_native_exact_reach import authenticate
    from tests.virtual_frozen_run_control import run_bounded_child
    from tests.role_seeded_checkpoint_reference import SeededContext, verify as verify_seeded
    from tests.role_checkpoint_image_reference import OUT_CAP, extract, malformed, verify

    identity=authenticate(executable,ROOT,builder.TARGET)
    (output/'native-build-manifest.json').write_bytes(identity[0])
    def load():
        return archive.load(parent.PACKET,helper,pin=parent.PIN,version='role-seeded-checkpoint',
                            labels=('observations','builds','objects'),packager='package_role_seeded_checkpoint1.py.txt')
    _,saved,pins=load()
    records=saved['observations']

    def invoke(case,label,raw,diagnostic=None):
        path=output/case/(label+'-image.bin')
        path.write_bytes(raw)
        command=[str(executable),str(path)]
        write(case/(label+'-invocation.json'),{'argv':command,'cwd':str(ROOT),'source_head':head,
              'executable_sha256':identity[1]['executable_sha256'],'build_manifest_sha256':digest(identity[0]),
              'request_sha256':digest(raw),'stdin_bytes':0,'automatic_retries':0})
        receipt=run_bounded_child(command,b'',output/case/label,stdout_limit=OUT_CAP,timeout=120)
        exit_status=0 if diagnostic is None else 2
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,exit_status,[]),'checkpoint image actual native exit '+label)
        native=(output/case/label/'stdout.bin').read_bytes()
        stderr=(output/case/label/'stderr.bin').read_bytes()
        need((bool(native),bool(stderr))==(exit_status==0,exit_status!=0) and
             (diagnostic is None or diagnostic.encode() in stderr),'checkpoint image matched private refusal '+label)
        return native

    results=[]
    for label,profile,seed,start in cases():
        path=Path(label)
        (output/path).mkdir()
        ctx=SeededContext(profile,seed,start)
        ctx.run()
        source=records['normal/'+label+'/seeded/stdout.bin']
        metrics,tape_wire=verify_seeded(source,ctx,seeded=True)
        need(records['normal/'+label+'/supplied/stdout.bin']==tape_wire and
             ctx.seeded_request==records['normal/'+label+'/seeded-request.bin'],
             'checkpoint image trusted independently verified parent trace')
        raw=extract(source)
        restored=invoke(path,'validated',raw)
        result=verify(raw,restored,ctx)
        guards={}
        if label=='profile-0-ascending':
            for name,bad,expected in malformed(raw,ctx):
                invoke(path,'reject-'+name,bad,expected)
                guards[name]=expected
        result.update(case=label,refusals=guards,parent_pin=parent.PIN,parent_sha256=digest(source),
                      output_sha256=digest(restored),image_sha256=digest(raw),parent_coordinates=metrics['all_numeric_coordinates'])
        write(path/'result.json',result)
        results.append(result)
        print(json.dumps({k:result[k] for k in ('case','rows','slots','board_sizes','quantizer_work')}),flush=True)
    need(authenticate(executable,ROOT,builder.TARGET)==identity and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in names.items()) and load()[2]==pins,'checkpoint image final source/parent drift')
    summary={'status':'compact-checkpoint-image-matrix-passed','source_head':head,'source_files':len(names),'cases':results,
             'native_calls':12+sum(len(x['refusals']) for x in results),
             'rows':sum(x['rows'] for x in results),'slots':sum(x['slots'] for x in results),
             'training_calls':0,'quality_gate':None}
    write('result.json',summary)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    run(a.executable,a.output)
