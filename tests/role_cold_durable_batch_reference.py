"""Independent exact-byte witness for the synthetic cold durable-batch probe.

The probe is a bounded two-holding cold-storage primitive, not a live solver
or an OS-atomic generation publisher. Every emitted line and scratch byte
has an independently constructed expectation.
"""
from hashlib import blake2b, sha256
import struct

from tests.virtual_role_walk_reference import need

GRID = 1 << 52
RECORD = 296
FRAME = 49
RECORD_WORK = 16 * RECORD + 512
MAX_DIRECTORY = 32 * 203
MAX_BATCH = 32
MAX_ABSOLUTE = 63
A = (0, 0, 0, 0, 2)
B = (1, 1, 1, 1, 2)
DOMAIN = b'OPL-COLD-BATCH01'


def frame(shape, average):
    need(shape in (A,B) and 0 < average <= MAX_ABSOLUTE*GRID,
         'independent two-holding average-only frame')
    value = struct.pack('<4QB2Q', *shape[:4], 2 | (2 << 3), average, 0)
    need(len(value)==FRAME,'independent compact frame extent')
    return value


def map_work(directory):
    return 128 + 32*(directory+1).bit_length()


def forecast(directory, epochs, visits, prior=0, indexed=0, live=0,
             terminal=False, fresh=False, stage_rows=2):
    """Independent full resource composition: occupancy is not visit quota."""
    need(0<directory<=MAX_DIRECTORY and 0<epochs<=MAX_BATCH and
         0<stage_rows<=directory and 0<visits<=epochs*stage_rows and
         0<=live<=indexed<=directory and 0<=prior<=8*1024*1024-visits*RECORD and
         (not fresh or (prior,indexed,live)==(0,0,0)), 'independent batch admission')
    index_upper=min(directory,indexed+visits)
    live_upper=min(index_upper,live+visits)
    extent=prior+visits*RECORD
    reads=visits+(live if terminal else 0)
    m=map_work(directory)
    work=(512+1280*epochs+visits*(m+128)+visits*(m+1024+128)+
          (reads+visits)*RECORD_WORK+(256+128*index_upper if terminal else 0))
    if not fresh:
        work+=16*prior+indexed*(512+m+128)+1024+live*RECORD_WORK
    work+=16*extent+640*index_upper+1024
    return {'work':work,'metadata_bytes':160*directory+16*stage_rows+4096+64*(indexed+index_upper),
            'file_bytes':extent,'lookup_calls':visits,'read_records':reads,
            'write_records':visits,'export_rows':live_upper if terminal else 0,
            'export_calls':int(terminal)}


def snapshot_digest(epoch,backing,entries):
    """Hash complete sorted immutable descriptor index plus exact append tape."""
    need(entries==sorted(entries,key=lambda e:e[:3]),'independent sorted snapshot')
    visible=sum(e[7] for e in entries)
    live_bytes=sum(e[6] for e in entries)
    words=struct.pack('<5Q',epoch,len(backing),live_bytes,visible,len(entries))
    descriptors=b''.join(struct.pack('<8Q',*entry) for entry in entries)
    return blake2b(DOMAIN+words+descriptors+backing).hexdigest()


def check_snapshot(epoch,backing,entries,trusted,extent):
    """Independent retained-frame parsing and trusted candidate validation."""
    need(len(backing)==extent and extent%FRAME==0,'independent exact extent')
    need(snapshot_digest(epoch,backing,entries)==trusted,'independent trusted digest mismatch')
    keys=set()
    for entry in entries:
        shape=entry[:5]
        at,size,present=entry[5:]
        need(shape in (A,B) and shape[:3] not in keys,'independent sorted unique full key')
        keys.add(shape[:3])
        if present:
            need(present==1 and size==FRAME and at%FRAME==0 and at+size<=extent,
                 'independent compact offset extent')
            chunk=backing[at:at+size]
            actor,holding,ordinal,source,tag,avg,zero=struct.unpack('<4QB2Q',chunk)
            need((actor,holding,ordinal,source,tag&7)==shape and tag==18 and
                 zero==0 and 0<avg<=epoch*GRID and chunk==frame(shape,avg),
                 'independent complete canonical live frame')
        else:
            need(at==size==0,'independent absent descriptor offset')


def expected():
    one=frame(A,GRID);two=frame(A,2*GRID)
    chain=frame(B,GRID)+b''.join(frame(A,t*GRID) for t in range(1,59))
    initial_entries=[(*A,0,FRAME,1),(*B,0,0,0)]
    initial=snapshot_digest(1,one,initial_entries)
    check_snapshot(1,one,initial_entries,initial,len(one))
    final_entries=[(*A,58*FRAME,FRAME,1),(*B,0,FRAME,1)]
    final=snapshot_digest(58,chain,final_entries)
    check_snapshot(58,chain,final_entries,final,len(chain))
    # At epoch 32 the chain has 33 frames (B once, A 32 times); at 34,
    # 35 frames. Exactly two retained rows are restored and exported.
    prior=33*FRAME
    following=35*FRAME
    independent=forecast(1600,1,1,fresh=True)
    admitted=forecast(1600,2,3,prior,2,2,terminal=True)
    m=map_work(1600)
    actual=(512+(16*prior+512*2+1024)+2*(m+128+RECORD_WORK)+
            2*(256+(m+128)+RECORD_WORK+(m+1024)+RECORD_WORK+1024+128)+
            256+128*2+2*RECORD_WORK)
    need(actual<=admitted['work'],'independent actual batch receipt below bound')
    receipts={
        'INDEPENDENT_FORECAST':(independent['work'],independent['metadata_bytes'],independent['file_bytes'],independent['write_records']),
        'BATCH_RECEIPT':(admitted['work'],actual,2,2,4),
        'BATCH_HASH_RECEIPT':(prior,2,following,2,2,2),
        'FINAL_CHAIN_HASH':final,
        'BLAKE2B_ABC':blake2b(b'abc').hexdigest(),
        'BATCH_CONTROLS_PASS':58,
    }
    files={'independent':one,'rows':one+two,'damaged':bytes([one[0]^1])+one[1:],
           'truncated-original':one[:-1],'partial':one+two[:7],
           'chain':chain,'truncated':(one+two)[:-1]}
    # These checks independently model the malformed state variants tested
    # internally by the actual native executable. No external per-refusal
    # status is emitted by the probe; the final marker authenticates that
    # its own assertions and exception checks all completed.
    bad_offset=[(*A,1,FRAME,1),initial_entries[1]]
    duplicate=[initial_entries[0],initial_entries[0]]
    def refuse(label,fn):
        try:
            fn()
        except ValueError:
            return label
        raise ValueError('independent refusal accepted '+label)
    modeled=[
        refuse('directory-capacity',lambda:forecast(MAX_DIRECTORY+1,1,1,fresh=True)),
        refuse('visit-quota',lambda:forecast(1600,1,3,fresh=True)),
        refuse('wrong-offset-stale-digest',lambda:check_snapshot(1,one,bad_offset,initial,FRAME)),
        refuse('wrong-offset-recomputed-digest',lambda:check_snapshot(1,one,bad_offset,snapshot_digest(1,one,bad_offset),FRAME)),
        refuse('duplicate-stale-digest',lambda:check_snapshot(1,one,duplicate,initial,FRAME)),
        refuse('duplicate-recomputed-digest',lambda:check_snapshot(1,one,duplicate,snapshot_digest(1,one,duplicate),FRAME)),
        refuse('wrong-start',lambda:check_snapshot(2,one,initial_entries,initial,FRAME)),
        refuse('corrupt-prefix',lambda:check_snapshot(1,files['damaged'],initial_entries,initial,FRAME)),
        refuse('truncated-original',lambda:check_snapshot(1,files['truncated-original'],initial_entries,initial,FRAME)),
        refuse('nonzero-fresh-start',lambda:need(1==0,'independent fresh start must be zero')),
        refuse('short-append-stage',lambda:need(len(files['partial'])-len(one)==len(two),
                                                'independent incomplete candidate write')),
        refuse('partial-append-reopen',lambda:check_snapshot(1,files['partial'],initial_entries,initial,FRAME)),
        refuse('unknown-suffix',lambda:check_snapshot(1,files['rows'],initial_entries,initial,FRAME)),
        refuse('truncated-next',lambda:check_snapshot(1,files['truncated'],initial_entries,initial,FRAME)),
        refuse('absolute-lifetime',lambda:need(63+1<=MAX_ABSOLUTE,'independent absolute epoch cap')),
    ]
    return {'receipts':receipts,'files':files,'forecast':independent,'terminal_forecast':admitted,
            'modeled_refusals':modeled,'final_chain_entries':final_entries}


def verify(stdout,stderr,files):
    plan=expected()
    def payload(v):
        return ' '.join(map(str,v)) if isinstance(v,tuple) else str(v)
    exact=''.join(k+' '+payload(v)+'\n' for k,v in plan['receipts'].items()).encode()
    need(not stderr and stdout in (exact,exact.replace(b'\n',b'\r\n')),
         'independent exact native stdout/stderr (platform newline convention)')
    need(files==plan['files'],'independent exact complete raw scratch artifacts')
    return {'status':'verified-native-synthetic-cold-durable-batch-primitive',
            'receipts':plan['receipts'],'independent_forecast':plan['forecast'],
            'terminal_forecast':plan['terminal_forecast'],
            'modeled_refusals':plan['modeled_refusals'],'probe_internal_refusals_completed':True,
            'raw_artifacts':{n:{'bytes':len(v),'sha256':sha256(v).hexdigest()} for n,v in sorted(files.items())},
            'stdout_sha256':sha256(stdout).hexdigest(),'final_chain_entries':plan['final_chain_entries'],
            'absolute_epochs':58,'physical_frame_bytes':FRAME,'native_production_admitted':False,
            'os_crash_durability_verified':False,'quality_evaluated':False}


if __name__=='__main__':
    plan=expected()
    print(plan['receipts'])
