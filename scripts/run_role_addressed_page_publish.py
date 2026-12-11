"""Source-frozen local process-crash/exclusive publication matrix."""
import argparse
from hashlib import sha256
from pathlib import Path
import queue
import subprocess
import sys
import threading

from scripts import build_role_addressed_page_publish as builder
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_addressed_page_publication_reference import matrix,OUTPUT_CAP,inventory
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

NAMES={'current.bin','pages.bin','rows.bin','writer.lock','current.next'}
MAX_BYTES=4<<20
HOLDER_LIMIT=8192


def check(items):
    need(set(items)<=NAMES and {'current.bin','pages.bin','rows.bin','writer.lock'}<=set(items) and
         sum(map(len,items.values()))<=MAX_BYTES,'publisher bounded exact local state inventory')


def storage(path,skip_lock=False):
    need(path.is_dir() and not path.is_symlink(),'publisher regular state directory')
    result={};total=0
    for item in path.iterdir():
        need(item.name in NAMES and item.is_file() and not item.is_symlink(),
             'publisher regular named state artifact')
        if skip_lock and item.name=='writer.lock':continue
        size=item.stat().st_size
        need(total+size<=MAX_BYTES,'publisher bounded state size before reading')
        raw=item.read_bytes()
        need(len(raw)==size,'publisher exact state file extent')
        result[item.name]=raw;total+=size
    if skip_lock:
        need((path/'writer.lock').is_file() and not (path/'writer.lock').is_symlink(),
             'publisher actual persistent held lock path')
    else:check(result)
    return result


def preserve(path,items):
    check(items);path.mkdir(exist_ok=False)
    for name,raw in items.items():
        with (path/name).open('xb') as out:out.write(raw)


def label_ok(label):
    return label and all(c.isascii() and (c.isalnum() or c in '-_') for c in label)


def bounded_holder(argv,ready_action,release=b'R'):
    """Observe the real lock holder while the contender runs; cap both streams."""
    proc=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=ROOT)
    events=queue.Queue();out=bytearray();err=bytearray();failures=[]
    def stdout():
        try:
            first=proc.stdout.readline(256)
            out.extend(first);events.put(first)
            while True:
                data=proc.stdout.read(4096)
                if not data:break
                if len(out)+len(data)>HOLDER_LIMIT:
                    failures.append('stdout_limit');proc.kill();return
                out.extend(data)
        except (OSError,ValueError) as error:
            failures.append('stdout:'+str(error));events.put(b'')
    def stderr():
        try:
            while True:
                data=proc.stderr.read(4096)
                if not data:break
                if len(err)+len(data)>HOLDER_LIMIT:
                    failures.append('stderr_limit');proc.kill();return
                err.extend(data)
        except (OSError,ValueError) as error:failures.append('stderr:'+str(error))
    threads=[threading.Thread(target=f,daemon=True) for f in (stdout,stderr)]
    for t in threads:t.start()
    ready=b'';live_before=live_after=False;actual_exit=False;forced=False;code=None
    try:
        ready=events.get(timeout=30)
        need(ready.splitlines()==[b'OPL_LOCK_READY'] and proc.poll() is None,
             'publisher actual live exclusive holder readiness')
        live_before=True
        ready_action()
        need(proc.poll() is None,'publisher holder still live after actual contender')
        live_after=True
        proc.stdin.write(release);proc.stdin.flush();proc.stdin.close()
        code=proc.wait(timeout=30);actual_exit=True
    except Exception as error:
        failures.append(type(error).__name__+': '+str(error))
    finally:
        if proc.poll() is None:
            forced=True
            try:proc.kill()
            except OSError as error:failures.append('holder kill: '+str(error))
        try:
            code=proc.wait(timeout=30);actual_exit=True
        except subprocess.TimeoutExpired:failures.append('holder termination not observed')
        for t in threads:t.join(timeout=30)
        for stream in (proc.stdin,proc.stdout,proc.stderr):
            if stream and not stream.closed:stream.close()
    if any(t.is_alive() for t in threads):failures.append('holder drainer not terminal')
    if not (live_before and live_after and code==0 and actual_exit and not forced and not err and
            bytes(out).splitlines()==[b'OPL_LOCK_READY',b'OPL_LOCK_RELEASED']):
        failures.append('holder exact ready/release/exit contract mismatch')
    return bytes(out),bytes(err),{'status':'exited' if actual_exit else 'unobserved','actual_exit_observed':actual_exit,
        'returncode':code,'automatic_retries':0,'forced_termination':forced,
        'holder_live_before_contender':live_before,'holder_live_after_contender':live_after,
        'ready_bytes':len(ready),'ready_sha256':sha(ready),'release_request_sha256':sha(release),
        'stdout_bytes':len(out),'stdout_sha256':sha(out),'stderr_bytes':len(err),'stderr_sha256':sha(err),
        'failures':failures}


def run(trainer,output):
    trainer=Path(trainer).resolve();output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'publisher fresh sibling evidence root')
    builder.register();names=closure(('scripts/run_role_addressed_page_publish.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'publisher committed exact source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    need(set(names)<=set(tree),'publisher committed source membership')
    manifest,meta=authenticate(trainer,ROOT,builder.TARGET)
    output.mkdir(exist_ok=False);states=output/'states';states.mkdir()
    for name,raw in names.items():
        dest=output/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build.json').write_bytes(manifest)
    calls=[];retained={}

    def prepare(fixture,before):
        need(label_ok(fixture),'publisher bounded fixture name')
        state=states/fixture
        if fixture not in retained:
            preserve(state,before)
        need(storage(state)==before and (fixture not in retained or retained[fixture]==before),
             'publisher exact same-directory before state '+fixture)
        return state

    def request_file(label,given,state,stdin=b''):
        need(label_ok(label) and label not in calls,'publisher unique actual process label')
        file=output/(label+'-request.bin')
        with file.open('xb') as f:f.write(given)
        argv=[str(trainer),str(file),str(state)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),
            'source_head':head,'build_manifest_sha256':sha(manifest),'executable_sha256':meta['executable_sha256'],
            'stdin_bytes':len(stdin),'stdin_sha256':sha(stdin),'automatic_retries':0,'request_sha256':sha(given)}))
        return argv

    def observe(label,fixture,given,before,status):
        state=prepare(fixture,before)
        preserve(output/(label+'-before'),before)
        argv=request_file(label,given,state)
        child=output/label
        receipt=run_bounded_child(argv,b'',child,stdout_limit=OUTPUT_CAP,stderr_limit=8192,timeout=60)
        after=storage(state);preserve(output/(label+'-after'),after)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,status,[]),'publisher exact observed process exit '+label)
        retained[fixture]=after;calls.append(label);print(label,flush=True)
        return (child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),after,receipt['returncode']

    def lock_observe(label,before,hold_request,contender_request):
        state=prepare(label,before);preserve(output/(label+'-before'),before)
        holder=label+'-holder';contender=label+'-contender'
        release=b'R';argv=request_file(holder,hold_request,state,release)
        contender_argv=request_file(contender,contender_request,state)
        without={n:raw for n,raw in before.items() if n!='writer.lock'}
        observed={}
        def run_contender():
            need(storage(state,True)==without,'publisher prior non-lock files unchanged under held lock')
            receipt=run_bounded_child(contender_argv,b'',output/contender,stdout_limit=OUTPUT_CAP,stderr_limit=8192,timeout=30)
            raw=(output/contender/'stdout.bin').read_bytes();err=(output/contender/'stderr.bin').read_bytes()
            need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
                 ('exited',True,2,[]) and not raw and err.splitlines()==[b'addressed publisher writer lock busy'] and
                 storage(state,True)==without,'publisher actual simultaneous contender refused and state unchanged')
            observed['contender_exit']=2
        raw,err,receipt=bounded_holder(argv,run_contender,release)
        child=output/holder;child.mkdir(exist_ok=False)
        (child/'stdout.bin').write_bytes(raw);(child/'stderr.bin').write_bytes(err);(child/'request.bin').write_bytes(release)
        (child/'holder-receipt.json').write_bytes(encode(receipt))
        after=storage(state);preserve(output/(label+'-after'),after)
        need(observed=={'contender_exit':2} and after==before and receipt['status']=='exited' and
             receipt['actual_exit_observed'] is True and receipt['returncode']==0 and not receipt['forced_termination'] and
             receipt['holder_live_before_contender'] and receipt['holder_live_after_contender'] and not receipt['failures'],
             'publisher exact holder/contender/immutable state receipt')
        retained[label]=after;calls.extend((holder,contender));print(holder,flush=True);print(contender,flush=True)
        return after

    result=matrix(observe,lock_observe)
    need(len(calls)==len(set(calls))==98 and all(storage(states/name)==raw for name,raw in retained.items()) and
         authenticate(trainer,ROOT,builder.TARGET)==(manifest,meta) and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==raw for n,raw in names.items()),'publisher complete exact source and process evidence')
    (output/'result.json').write_bytes(encode({'source_head':head,'source_files':len(names),**result}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('trainer',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.trainer,a.output)
