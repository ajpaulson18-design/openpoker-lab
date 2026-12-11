"""Source-frozen seeded/tape parity and full literal/Fraction math."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from scripts import build_role_final_checkpoint as tape_build, build_role_seeded_checkpoint as seed_build
from scripts.run_opponent_action_study import ROOT, closure, git, need


def cases():
    for profile in (0,1):
        for label,seed,start in (
            ('zero',bytes(32),0),('ascending',bytes(range(32)),256),('ones',bytes([255])*32,1<<32),
            ('near-end',bytes(range(31,-1,-1)),(1<<64)-3),
            ('repeat-seed-adjacent',bytes(range(32)),257),
            ('mixed',bytes([0x55,0xAA])*16,70001),
        ):
            yield f'profile-{profile}-{label}',profile,seed,start


def run(seeded, supplied, output):
    seeded,supplied,output=Path(seeded).resolve(),Path(supplied).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'seeded checkpoint fresh external evidence')
    seed_build.register()
    names=closure(('scripts/run_role_seeded_checkpoint_matrix.py','tests/role_seeded_checkpoint_reference.py',
                   'tests/test_native_exact_reach.py','tests/virtual_frozen_run_control.py'))
    for name in (*seed_build.SOURCES,'scripts/build_native_exact_four_street.py',
                 'third_party/boost-multiprecision-1.92.0/manifest.json',
                 'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt',
                 'third_party/boost-multiprecision-1.92.0/headers.zip'):
        names[name]=(ROOT/name).read_bytes()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'seeded checkpoint frozen clean source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    output.mkdir()

    def write(path,value):
        (output/path).write_bytes((json.dumps(value,indent=2)+'\n').encode())

    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    digest=lambda raw:sha256(raw).hexdigest()
    write('source-identity.json',{'head':head,'python_optimized':sys.flags.optimize,'python_version':sys.version,
          'raw_sha256':{n:digest(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}})
    from tests.test_native_exact_reach import authenticate
    from tests.virtual_frozen_run_control import run_bounded_child
    from tests.role_seeded_checkpoint_reference import SeededContext,verify,OUTPUT

    options={'seeded':(seeded,seed_build.TARGET),'supplied':(supplied,tape_build.TARGET)}
    identities={name:authenticate(exe,ROOT,target) for name,(exe,target) in options.items()}
    for name,(raw,_manifest) in identities.items():
        (output/(name+'-build.json')).write_bytes(raw)

    def invoke(prefix,label,mode,input_name,exit_code):
        path=output/prefix/input_name
        args=[str(options[mode][0]),str(path)]
        build=identities[mode]
        write(prefix/(label+'-invocation.json'),{'argv':args,'cwd':str(ROOT),'source_head':head,'mode':mode,
              'build_manifest_sha256':digest(build[0]),'executable_sha256':build[1]['executable_sha256'],
              'request_sha256':digest(path.read_bytes()),'stdin_bytes':0,'automatic_retries':0})
        receipt=run_bounded_child(args,b'',output/prefix/label,stdout_limit=OUTPUT,timeout=180)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,exit_code,[]),'seeded checkpoint actual child exit: '+label)
        raw=(output/prefix/label/'stdout.bin').read_bytes()
        error=(output/prefix/label/'stderr.bin').read_bytes()
        need((bool(raw),bool(error))==(exit_code==0,exit_code!=0),'seeded checkpoint private stream: '+label)
        return raw

    results=[]
    for index,(label,profile,seed,start) in enumerate(cases()):
        path=Path(label)
        (output/path).mkdir()
        write(path/'spec.json',{'case':label,'profile':profile,'seed_hex':seed.hex(),'first_epoch':start})
        ctx=SeededContext(profile,seed,start)
        ctx.run()
        (output/path/'seeded-request.bin').write_bytes(ctx.seeded_request)
        (output/path/'supplied-request.bin').write_bytes(ctx.request())
        raw=invoke(path,'seeded','seeded','seeded-request.bin',0)
        supplied_raw=invoke(path,'supplied','supplied','supplied-request.bin',0)
        metrics,normalized=verify(raw,ctx,seeded=True)
        need(normalized==supplied_raw,'seeded and independently supplied tickets exact core bytes')
        mutations=[]
        refusals=[]
        if index==0:
            def tweak(value,offset,word):
                output=bytearray(value)
                struct.pack_into('<Q',output,offset,word)
                return bytes(output)
            request=ctx.seeded_request
            for name,bad in (
                ('foreign-format',ctx.request()),('version',tweak(request,8,2)),('profile',tweak(request,16,2)),
                ('lifetime',tweak(request,24,3)),('epoch-overflow',tweak(request,32,(1<<64)-2)),
                ('truncated',request[:-1]),('trailing',request+b'\0'),('oversize',bytes(4097)),
            ):
                name='reject-'+name
                (output/path/(name+'-request.bin')).write_bytes(bad)
                invoke(path,name,'seeded',name+'-request.bin',2)
                refusals.append(name)
            for name,offset in (('seed',48),('epoch',32),('source-reservation',80),
                                ('logical-raw-root',568),('hash-block-receipt',len(raw)-104),
                                ('source-work',len(raw)-32),('parent-work',len(raw)-16)):
                bad=bytearray(raw);bad[offset]^=1
                (output/path/(name+'-mutant.bin')).write_bytes(bad)
                try: verify(bytes(bad),ctx,seeded=True)
                except ValueError: mutations.append(name)
                else: raise ValueError('seeded checkpoint altered wire accepted: '+name)
        result={'case':label,'seeded_sha256':digest(raw),'supplied_sha256':digest(supplied_raw),
                'native_refusals':refusals,'wire_mutations':mutations,**metrics}
        write(path/'result.json',result)
        results.append(result)
        print(json.dumps({k:result[k] for k in ('case','exported_numeric_coordinates','action_tickets','source_work','tape_request_bytes')}),flush=True)
    need(all(authenticate(exe,ROOT,target)==identities[mode] for mode,(exe,target) in options.items()) and
         head==git('rev-parse','HEAD').decode().strip() and all((ROOT/n).read_bytes()==b for n,b in names.items()),
         'seeded checkpoint final exact source/build drift')
    result={'status':'seeded-checkpoint-matrix-complete','source_head':head,'source_files':len(names),'cases':results,
            'native_calls':24+sum(len(x['native_refusals']) for x in results),
            'all_coordinates':sum(x['all_numeric_coordinates'] for x in results),
            'exported_coordinates':sum(x['exported_numeric_coordinates'] for x in results),
            'seeded_requests_bytes':sum(x['seeded_request_bytes'] for x in results),
            'tape_requests_bytes':sum(x['tape_request_bytes'] for x in results),'quality_gate':None}
    write('result.json',result)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('seeded',type=Path)
    p.add_argument('supplied',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    run(a.seeded,a.supplied,a.output)
