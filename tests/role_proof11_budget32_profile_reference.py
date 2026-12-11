"""Independent proof11 T32 diagnostic timing parser and predeclared observer gates."""
from statistics import median
import re
import struct

from tests.role_proof9_budget32_reference import forecast
from tests.role_proof9_cold_kernel_reference import timing as cold_timing,PHASES
from tests.virtual_role_walk_reference import need

MODES=('direct','disabled','walk','cold')
TRIPLETS=12
WARMUPS=1
MAX_NS=120000000000
STDERR_CAP=8192
SCOPE=(65536,512,32768)
POSITIONS=('chance_lease_setup','walk_construction','traversal','seal','stage',
           'raw_serialization','lease_finalize','commit','return')
TIMING=re.compile(rb'ROLE_COLD_WALK_NS ([1-9][0-9]*) ROLE_COLD_EXPORT_NS ([1-9][0-9]*)')

def receipt(raw):
    marker=b'OPLCRB01';at=raw.rfind(marker)
    need(at>=0 and raw.find(marker)==at,'T32 profile exact cold footer marker')
    fields='work commits staged lookups hits misses reads read_bytes writes write_bytes flushes directory visible peak_pending file_extent exports export_rows peak_directory'.split()
    r=dict(zip(fields,struct.unpack_from('<18Q',raw,at+8)))
    need(r['commits']==32 and r['reads']==r['hits']+r['visible'] and r['export_rows']==r['visible'] and
         r['lookups']==r['hits']+r['misses'] and r['flushes']==32,'T32 profile parent independently verified cold census')
    return r

def parse(raw,mode,r):
    need(mode in MODES and 0<len(raw)<=STDERR_CAP and raw.endswith(b'\n'),'bounded T32 diagnostic stream')
    lines=raw.splitlines()
    m=TIMING.fullmatch(lines[0]);need(m is not None,'T32 exact inclusive timing frame')
    walk,export=map(int,m.groups())
    need(0<walk<=MAX_NS and 0<export<=MAX_NS,'T32 positive bounded inclusive times')
    result={'walk_ns':walk,'export_ns':export}
    if mode in ('direct','disabled'):
        need(len(lines)==1,'T32 inactive observer exact timing line');return result
    if mode=='cold':
        result=cold_timing(raw,True,r)
        result['unattributed_ns']=walk-sum(v['ns'] for v in result['phases'].values())
        return result
    need(len(lines)==34,'T32 complete role-mark frame count')
    need(lines[1].split()==[b'ROLE_PHASE_SCOPE',b'32',b'320',*(str(x).encode() for x in SCOPE),str(walk).encode()],
         'T32 exact phase recorder extent and reservation')
    previous=0;totals={n:0 for n in POSITIONS};marks=[]
    for i,line in enumerate(lines[2:]):
        tokens=line.split();need(len(tokens)==12 and tokens[:2]==[b'ROLE_PHASE_EPOCH',str(i+1).encode()] and
                                 all(x.isdigit() for x in tokens[2:]),'T32 exact ordered phase epoch')
        values=list(map(int,tokens[2:]));need(previous<=values[0]<=values[-1]<=walk and
              values==sorted(values) and values[-1]>values[0],'T32 monotone nonoverlapping ordered times')
        previous=values[-1];marks.append(values)
        for name,a,b in zip(POSITIONS,values,values[1:]):totals[name]+=b-a
    total=sum(totals.values());need(0<total<=walk,'T32 complete bounded marked epoch time')
    totals['outer_residual']=walk-total
    return {**result,'marks':marks,'phase_ns':totals,'clock_reads':320}

def order(seed,rep):
    need(0<=seed<3 and 0<=rep<TRIPLETS+WARMUPS,'T32 diagnostic fixed repetition address')
    position=max(rep-1,0)
    base=MODES if (position//4+seed)%2==0 else MODES[::-1]
    i=(position+seed)%4
    return base[i:]+base[:i]

def controls(r):
    head=b'ROLE_COLD_WALK_NS 1000 ROLE_COLD_EXPORT_NS 100'
    scope=b'ROLE_PHASE_SCOPE 32 320 65536 512 32768 1000'
    marks=[('ROLE_PHASE_EPOCH '+str(i+1)+' '+' '.join(str(i*25+j*2) for j in range(10))).encode() for i in range(32)]
    full=[head,scope,*marks]
    samples=(
        ('missing-epoch','walk',full[:-1]),
        ('bad-scope','walk',[head,scope.replace(b'320',b'319'),*marks]),
        ('unordered-marks','walk',[head,scope,marks[0].replace(b' 0 2 ',b' 2 0 '),*marks[1:]]),
        ('inactive-extra','direct',[head,b'unexpected']),
        ('cold-wrong-count','cold',[head,b'ROLE_COLD_PHASES'+b' 0 0'*7]),
        ('nonpositive','disabled',[head.replace(b'1000',b'0')]),
    )
    labels=[]
    for label,mode,lines in samples:
        try:parse(b'\n'.join(lines)+b'\n',mode,r)
        except ValueError:labels.append(label)
        else:raise ValueError('T32 malformed diagnostic accepted '+label)
    return labels

def summarize(records):
    need(len(records)==3*(TRIPLETS+WARMUPS),'T32 complete fixed diagnostic record census')
    thresholds={'disabled_over_direct':(1.05,1.10),'walk_over_disabled':(1.05,1.10),
                'cold_over_disabled':(1.05,1.10),'walk_over_direct':(1.10,1.15),'cold_over_direct':(1.10,1.15)}
    pairs={name:tuple(name.split('_over_')) for name in thresholds};pooled={name:[] for name in pairs}
    seeds=[]
    for i in range(3):
        rows=[r for r in records if r['seed_index']==i and not r['warmup']]
        need(len(rows)==TRIPLETS and all(r['order']==list(order(i,r['rep'])) for r in rows),'T32 fixed balanced diagnostic sequence')
        for m in MODES:need(all(sum(r['order'][p]==m for r in rows)==3 for p in range(4)),'T32 measured order positional balance')
        ratios={n:[r[a]['walk_ns']/r[b]['walk_ns'] for r in rows] for n,(a,b) in pairs.items()}
        for n,v in ratios.items():pooled[n]+=v
        walk={n:sum(r['walk']['phase_ns'][n] for r in rows) for n in (*POSITIONS,'outer_residual')}
        cold={n:sum(r['cold']['phases'][n]['ns'] for r in rows) for n in PHASES}
        cold['unattributed']=sum(r['cold']['unattributed_ns'] for r in rows)
        need(sum(walk.values())==sum(r['walk']['walk_ns'] for r in rows) and
             sum(cold.values())==sum(r['cold']['walk_ns'] for r in rows),'T32 separate nonoverlapping diagnostic perspectives')
        seeds.append({'seed_index':i,'median_walk_ns':{m:median(r[m]['walk_ns'] for r in rows) for m in MODES},
                      'median_export_ns':{m:median(r[m]['export_ns'] for r in rows) for m in MODES},
                      'median_observer_ratios':{n:median(v) for n,v in ratios.items()},
                      'observed_walk_phase_shares':{n:v/sum(walk.values()) for n,v in walk.items()},
                      'observed_cold_phase_shares':{n:v/sum(cold.values()) for n,v in cold.items()}})
    ratios={n:median(v) for n,v in pooled.items()}
    gates={n:ratios[n]<=a and all(s['median_observer_ratios'][n]<=b for s in seeds) for n,(a,b) in thresholds.items()}
    return {'seeds':seeds,'pooled_median_ratios':ratios,'observer_gates':gates,
            'walk_attribution_qualified':gates['disabled_over_direct'] and gates['walk_over_disabled'] and gates['walk_over_direct'],
            'cold_attribution_qualified':gates['disabled_over_direct'] and gates['cold_over_disabled'] and gates['cold_over_direct'],
            'thresholds':{n:{'pooled':a,'each_seed':b} for n,(a,b) in thresholds.items()},
            'measured_native_calls':3*TRIPLETS*len(MODES),'warmup_native_calls':3*WARMUPS*len(MODES),
            'scope':'same T32 write_seeded_worlds inclusive native walk, final export separate, two mutually exclusive observers'}

def reservation():
    f=forecast();direct={'work':1024,'entries':32,'payload_bits':2048}
    profile={'work':1000000,'entries':1024,'payload_bits':65536}
    need(profile['work']>=64*(7*f['quotas']['rows']+32)+SCOPE[0] and
         all(f[k]+profile[k]<=f['caps'][k] for k in ('work','entries','payload_bits')),
         'T32 explicit diagnostic reservation unchanged global caps')
    return {'native':f,'direct_diagnostic':direct,'profile_diagnostic':profile,'stderr_bytes':STDERR_CAP,
            'maximum_study_complete_original_bytes':3*(TRIPLETS+WARMUPS)*len(MODES)*(2*f['output_disk_bytes']+f['cold']['file_bytes']+STDERR_CAP)}
