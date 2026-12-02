"""Authenticate and reproduce the retained proof9 row-residency census."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
import zipfile

from scripts import joint_evidence_archive as archive, replay_joint_two_epoch_packet as helper
from scripts import replay_joint_cycles_packet as base
from scripts.run_opponent_action_study import ROOT,closure,git,need

PACKET=ROOT/'benchmarks/results/role-proof9-row-residency-v1'
PIN=(1549,'66e5b994a12b742777f22b155d331769764aaf8917517562f3bd19c7e107da47')
ORIGIN='7990bb54a8c80891fb996a67d4d8a00b50de09ba'
REPORT='4163d9742c09baf2600bf4012d302a129166bb9b40f4b5c0d80a57ea26ace374'
SOURCE='scripts/forecast_role_proof9_row_residency.py'


def replay():
    digest=lambda b:sha256(b).hexdigest()
    reader='scripts/replay_role_proof9_row_residency.py'
    initial=base.bootstrap()
    raw=archive.read(ROOT/reader)
    need(not git('status','--porcelain','--untracked-files=all','--',reader) and
         digest(raw) in base.variants(git('show',initial[0]+':'+reader)),'row residency committed reader')

    def load():
        raw=archive.read(PACKET/'manifest.json')
        need((len(raw),digest(raw))==PIN,'row residency exact packet pin')
        manifest=helper.decode(raw)
        receipts=manifest['original_receipts']
        required={f'role-proof9-row-residency-{mode}1.{ext}' for mode in ('normal','optimized') for ext in ('stdout','stderr','exit')}
        need(set(receipts)==required|{'source-identity.json','source.zip'} and
             {p.name for p in PACKET.iterdir()}==set(receipts)|{'manifest.json'} and
             manifest['source_head']==ORIGIN and manifest['source_count']==87 and
             manifest['source_capture_post_run'] is True and manifest['native_calls']==0 and
             manifest['quality_gate'] is False and manifest['native_T32_admitted'] is False,
             'row residency complete packet and scope')
        files={n:archive.read(PACKET/helper.safe_name(n)) for n in receipts}
        need(all({'bytes':len(b),'sha256':digest(b)}==receipts[n] for n,b in files.items()),
             'row residency exact original receipt bytes')
        return files

    files=load()
    original=files['role-proof9-row-residency-normal1.stdout']
    need(digest(original)==REPORT and original==files['role-proof9-row-residency-optimized1.stdout'] and
         all(files[f'role-proof9-row-residency-{m}1.exit'].strip()==b'0' and
             not files[f'role-proof9-row-residency-{m}1.stderr'] for m in ('normal','optimized')),
         'row residency actual normal and optimized process results')
    result=helper.decode(original)
    identity=helper.decode(files['source-identity.json'])
    need(identity['head']==ORIGIN and identity['source_count']==len(identity['files'])==87 and
         identity['capture_kind']=='post-run exact committed checkout source' and result['source_head']==ORIGIN,
         'row residency exact source capture classification')
    obj=helper.GitObjects()
    sources={}
    with zipfile.ZipFile(BytesIO(files['source.zip'])) as z:
        infos=z.infolist()
        need(len(infos)==87 and set(x.filename for x in infos)==set(identity['files']) and
             sum(x.file_size for x in infos)<=8<<20,'row residency bounded source closure')
        for info in infos:
            n=helper.safe_name(info.filename)
            need(n not in sources and stat.S_ISREG(info.external_attr>>16) and info.create_system==3 and
                 not info.flag_bits&1 and info.compress_type==zipfile.ZIP_DEFLATED and
                 0<=info.file_size<=2<<20,'row residency safe source member')
            raw=z.read(info)
            blob=obj.tree(ORIGIN)[n]
            canonical=obj.body(ORIGIN,n)
            need(identity['files'][n]=={'bytes':len(raw),'sha256':digest(raw),'blob':blob} and
                 (helper.source_bytes_match(raw,canonical,n,blob) or
                  (n==SOURCE and raw.replace(b'\r\n',b'\n')==canonical)),
                 'row residency exact source bytes and Git identity')
            sources[n]=raw

    def current():
        names=closure((SOURCE,))
        need(set(names)==set(sources) and not git('status','--porcelain','--untracked-files=all','--',*names) and
             all(b.replace(b'\r\n',b'\n')==sources[n].replace(b'\r\n',b'\n') for n,b in names.items()),
             'row residency current exact math closure')
        return {n:digest(b) for n,b in names.items()}

    before=current()
    from scripts.forecast_role_proof9_row_residency import report
    reproduced=report()
    need(reproduced['source_head']==initial[0] and reproduced['source_files']==87,'row residency current source head')
    reproduced['source_head']=ORIGIN
    need(reproduced==result and base.bootstrap()==initial and current()==before and files==load(),
         'row residency entire independent trajectory reproducible and unchanged evidence')
    return {'status':'independent-proof9-row-residency-saved-replay-passed','source_head':ORIGIN,
        'original_report_sha256':REPORT,'seed_count':3,'epoch_count':32,'source_files':87,
        'geometry':result['geometry'],'forecast_comparison':result['forecast_comparison'],
        'native_calls':0,'native_T32_admitted':False,'quality_gate':False,'archived_source_executed':False}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
