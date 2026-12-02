"""Round-trip authenticated T56 append records through an exact compact reference format."""
from collections import Counter
from hashlib import sha256
import json
import struct

from scripts.run_role_proof11_t56_stage_study import parent
from tests.opponent_role_epoch_reference import allocate, uniform
from tests.role_proof11_t56_wire_reference import EPOCHS, forecast
from tests.virtual_role_walk_reference import D, Q, need

RECORD = 296
KEY_BYTES = 32
HEADER = struct.Struct('<5Q')
WORD = struct.Struct('<Q')
WIDTHS = (48, 8, 8)
MAX_RECORD = KEY_BYTES + 1 + 4*sum(WIDTHS)


def encode(raw):
    need(len(raw) == RECORD, 'compact reference fixed source record extent')
    actor, holding, ordinal, source, actions = HEADER.unpack_from(raw)
    need(actor < 2 and holding < 3 and ordinal >> 33 < 1105 and source < 388 and 2 <= actions <= 4
         and not any(raw[40+actions*64:]), 'compact reference exact source shape and padding')
    cells = [(raw[at:at+48], raw[at+48:at+56], raw[at+56:at+64])
             for at in range(40,40+actions*64,64)]
    regrets = [int.from_bytes(cell[0],'little',signed=True) for cell in cells]
    averages = [WORD.unpack(cell[1])[0] for cell in cells]
    policy = tuple(WORD.unpack(cell[2])[0] for cell in cells)
    need((any(regrets) or any(averages)) and max(map(abs,regrets)) <= 16*EPOCHS*D
         and sum(averages) <= EPOCHS*Q and policy == allocate(regrets),
         'compact reference exact retained families and policy')
    flags = int(any(regrets)) | 2*int(any(averages)) | 4*int(policy != uniform(actions))
    head = raw[:KEY_BYTES]+bytes((actions | (flags<<3),))
    return head+b''.join(cell[f] for cell in cells for f in range(len(WIDTHS)) if flags & (1<<f))


def decode(tape, start):
    need(0 <= start <= len(tape)-KEY_BYTES-1, 'compact reference complete header')
    tag = tape[start+KEY_BYTES]
    actions, flags = tag & 7, tag >> 3
    need(2 <= actions <= 4 and flags < 8 and flags & 3, 'compact reference canonical tag')
    cursor = start+KEY_BYTES+1
    end = cursor+actions*sum(width for f,width in enumerate(WIDTHS) if flags & (1<<f))
    need(end <= len(tape), 'compact reference complete fields')
    raw = bytearray(tape[start:start+KEY_BYTES]+WORD.pack(actions))
    for share in uniform(actions):
        for index, width in enumerate(WIDTHS):
            if flags & (1<<index):
                raw.extend(tape[cursor:cursor+width])
                cursor += width
            else:
                raw.extend(WORD.pack(share) if index==2 else bytes(width))
    restored = bytes(raw)+bytes(RECORD-len(raw))
    need(cursor == end and encode(restored) == tape[start:end], 'compact reference canonical retained data')
    return restored, end


def controls():
    def fixed(regret, average):
        actions = len(regret)
        payload = b''.join(r.to_bytes(48,'little',signed=True)+WORD.pack(a)+WORD.pack(p)
                           for r,a,p in zip(regret,average,allocate(regret)))
        raw = HEADER.pack(1,2,0,387,actions)+payload
        return raw+bytes(RECORD-len(raw))

    def explicit(raw, flags):
        actions = HEADER.unpack_from(raw)[-1]
        offsets = (0,48,56)
        payload = b''.join(raw[at+offset:at+offset+width]
                           for at in range(40,40+actions*64,64)
                           for f,(offset,width) in enumerate(zip(offsets,WIDTHS)) if flags & (1<<f))
        return raw[:KEY_BYTES]+bytes((actions | (flags<<3),))+payload

    extremal = fixed((16*EPOCHS*D,-16*EPOCHS*D,D,0),(EPOCHS*Q,0,0,0))
    encoded = encode(extremal)
    need(len(encoded) == MAX_RECORD and decode(encoded,0) == (extremal,MAX_RECORD),
         'compact reference exact maximum frame and signed endpoints')
    average = fixed((0,0,0),(Q,0,0))
    valid = encode(average)
    need(decode(valid,0) == (average,len(valid)), 'compact reference implicit three-action policy')
    tests = (
        ('truncated-header', valid[:KEY_BYTES]),
        ('truncated-field', valid[:-1]),
        ('reserved-tag-bit', valid[:KEY_BYTES]+bytes((valid[KEY_BYTES]|128,))+valid[KEY_BYTES+1:]),
        ('unsupported-menu', valid[:KEY_BYTES]+bytes((valid[KEY_BYTES]&248,))+valid[KEY_BYTES+1:]),
        ('empty-families', explicit(average,0)),
        ('explicit-zero-regrets', explicit(average,3)),
        ('explicit-default-policy', explicit(average,6)),
        ('wrong-descriptor', WORD.pack(2)+valid[8:]),
        ('regret-overbound', explicit(fixed((16*EPOCHS*D+1,0),(Q,0)),7)),
        ('wrong-policy', explicit(extremal[:96]+WORD.pack(0)+extremal[104:],7)),
    )
    refused = []
    for label, bad in tests:
        try:
            decode(bad,0)
        except ValueError:
            refused.append(label)
        else:
            raise ValueError('invalid compact record accepted '+label)
    return refused


def report():
    bad = controls()
    model = forecast()
    cap = model['quotas']['rows']
    need(MAX_RECORD*cap <= model['cold']['file_bytes'] == RECORD*cap, 'compact reference unchanged file ceiling')
    data, _, _ = parent()
    rows = []
    for index, (_, backing, _, _) in enumerate(data):
        tape, offsets = bytearray(), []
        extents = Counter()
        need(len(backing)%RECORD == 0 and 0 < len(backing)//RECORD <= cap, 'compact reference exact append count')
        for at in range(0,len(backing),RECORD):
            packed = encode(backing[at:at+RECORD])
            offsets.append(len(tape))
            extents[len(packed)] += 1
            tape.extend(packed)
        offsets.append(len(tape))
        fingerprint = sha256()
        for row, (start,end) in enumerate(zip(offsets,offsets[1:])):
            decoded, next_record = decode(tape,start)
            need(next_record == end and decoded == backing[row*RECORD:(row+1)*RECORD],
                 'compact reference byte-exact append and next offset')
            fingerprint.update(decoded)
        need(len(tape) == sum(extent*count for extent,count in extents.items())
             and fingerprint.hexdigest() == sha256(backing).hexdigest(), 'compact reference total immutable tape')
        rows.append({'seed': index,'records':len(offsets)-1,'extent_histogram':dict(sorted(extents.items())),
                     'original_bytes':len(backing),'compact_bytes':len(tape),'saved_bytes':len(backing)-len(tape),
                     'compact_sha256':sha256(tape).hexdigest(),'restored_sha256':fingerprint.hexdigest()})
    return {'status':'verified-t56-reference-compact-append-roundtrip','malformed_record_controls':bad,
            'maximum_compact_record_bytes':MAX_RECORD,'fixed_record_bytes':RECORD,
            'same_quota_worst_compact_bytes':MAX_RECORD*cap,'same_quota_fixed_bytes':RECORD*cap,
            'native_execution_attempted':False,'results':rows}


if __name__ == '__main__':
    print(json.dumps(report(),indent=2))
