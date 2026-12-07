"""Independent finite witness for a cold backing reopened by a new process.

The storage protocol authenticates an explicitly trusted candidate. It does not
publish a generation pointer, acquire a writer lock, or promise crash recovery.
"""
from hashlib import blake2b, sha256
import struct

from tests.role_cold_durable_batch_reference import (
    A, B, FRAME, GRID, check_snapshot, frame, snapshot_digest,
)
from tests.virtual_role_walk_reference import need


IDENTITY = bytes(range(32)) + bytes(range(32,64)) + bytes(range(255,223,-1))
FIXED_MANIFEST_BYTES = 232


def generation(epoch):
    """Construct every frame, index word, and digest without a native result."""
    need(epoch in (32,48),'independent finite process epoch')
    backing=b''.join(frame(A,n*GRID) for n in range(1,epoch+1))
    entries=[(*A,(epoch-1)*FRAME,FRAME,1),(*B,0,0,0)]
    cold_digest=snapshot_digest(epoch,backing,entries)
    check_snapshot(epoch,backing,entries,cold_digest,len(backing))
    manifest=(b'OPLDBM01'+struct.pack('<Q',1)+IDENTITY+
              b'OPLDBS01'+struct.pack('<6Q',1,epoch,len(backing),FRAME,1,len(entries))+
              bytes.fromhex(cold_digest)+b''.join(struct.pack('<8Q',*e) for e in entries))
    need(len(manifest)==FIXED_MANIFEST_BYTES+64*len(entries),'independent candidate extent')
    return {'epoch':epoch,'backing':backing,'entries':entries,
            'cold_digest':cold_digest,'manifest':manifest,
            'manifest_digest':blake2b(manifest).hexdigest()}


def _line(*fields):
    return (' '.join(map(str,fields))+'\n').encode('ascii')


def cases():
    """Exact process requests/results and predecessor bytes for every control."""
    first,last=generation(32),generation(48)
    predecessor={'rows.bin':first['backing'],'manifest32.bin':first['manifest']}
    successor={'rows.bin':last['backing'],'manifest32.bin':first['manifest'],
               'manifest48.bin':last['manifest']}
    trusted=first['manifest_digest']
    changed=bytearray(first['manifest'])
    changed[FIXED_MANIFEST_BYTES+56]=2  # first present word is no longer canonical
    malformed={**predecessor,'manifest32.bin':bytes(changed)}
    changed_identity=bytearray(first['manifest'])
    changed_identity[16]^=1
    wrong_identity={**predecessor,'manifest32.bin':bytes(changed_identity)}
    suffix={**predecessor,'rows.bin':first['backing']+b'\x01'}
    corrupt={**predecessor,'rows.bin':bytes([first['backing'][0]^1])+first['backing'][1:]}

    def case(name,mode,digest,before,after,stdout=b'',stderr=b'',status=0,shared=True):
        return {'name':name,'mode':mode,'trusted_digest':digest,'shared_backing':shared,
                'before':before,'after':after,'stdout':stdout,'stderr':stderr,'exit':status}

    return (
        case('start','start',None,{},predecessor,
             _line('CANDIDATE',32,trusted,len(first['backing']),2)+_line('NEGATIVE_CONTROLS_PASS')),
        case('check','check',trusted,predecessor,predecessor,_line('MANIFEST_CHECK_PASS')),
        case('wrong-digest','resume','00'*64,predecessor,predecessor,
             stderr=_line('durable manifest trusted digest or extent'),status=1),
        case('authentic-malformed-boolean','resume',blake2b(malformed['manifest32.bin']).hexdigest(),
             malformed,malformed,stderr=_line('durable snapshot boolean canonical form'),status=1,shared=False),
        case('authentic-wrong-identity','resume',blake2b(wrong_identity['manifest32.bin']).hexdigest(),
             wrong_identity,wrong_identity,stderr=_line('durable manifest game profile seed identity'),status=1,shared=False),
        case('unknown-suffix','resume',trusted,suffix,suffix,
             stderr=_line('cold batch exact input extent'),status=1,shared=False),
        case('corrupt-backing','resume',trusted,corrupt,corrupt,
             stderr=_line('cold batch trusted digest mismatch'),status=1,shared=False),
        case('resume','resume',trusted,predecessor,successor,
             _line('CANDIDATE',48,last['manifest_digest'],len(last['backing']),2,16)),
    )


def inventory(files):
    return {n:{'bytes':len(raw),'sha256':sha256(raw).hexdigest()} for n,raw in sorted(files.items())}


def verify(name,stdout,stderr,before,after,exit_code):
    planned={x['name']:x for x in cases()}
    need(name in planned,'independent named process control')
    spec=planned[name]
    need(exit_code==spec['exit'] and before==spec['before'] and after==spec['after'],
         'independent exact native process exit and complete storage state '+name)
    need(stdout in (spec['stdout'],spec['stdout'].replace(b'\n',b'\r\n')) and
         stderr in (spec['stderr'],spec['stderr'].replace(b'\n',b'\r\n')),
         'independent exact native process transcript '+name)
    return {'name':name,'mode':spec['mode'],'trusted_digest':spec['trusted_digest'],
            'exit':exit_code,'shared_backing':spec['shared_backing'],
            'before':inventory(before),'after':inventory(after),
            'stdout_sha256':sha256(stdout).hexdigest(),'stderr_sha256':sha256(stderr).hexdigest()}


def report(observations):
    planned=cases()
    need([x['name'] for x in observations]==[x['name'] for x in planned],
         'independent complete ordered process controls')
    first,last=generation(32),generation(48)
    need(last['backing'].startswith(first['backing']),'independent exact original backing prefix')
    return {'status':'verified-synthetic-cold-cross-process-continuation',
            'processes':observations,'native_calls':len(planned),
            'start_epoch':32,'end_epoch':48,'resume_hits':16,'frame_bytes':FRAME,
            'first_manifest_digest':first['manifest_digest'],
            'final_manifest_digest':last['manifest_digest'],
            'first_cold_digest':first['cold_digest'],'final_cold_digest':last['cold_digest'],
            'first_extent':len(first['backing']),'final_extent':len(last['backing']),
            'final_index_entries':last['entries'],'shared_backing_preserved':True,
            'probe_internal_refusals_completed':True,'native_production_admitted':False,
            'os_crash_durability_verified':False,'quality_evaluated':False}


if __name__=='__main__':
    for e in (32,48):
        g=generation(e)
        print(e,len(g['backing']),g['manifest_digest'],g['cold_digest'])
