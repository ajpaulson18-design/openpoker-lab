"""Verify a native five-world request and its independent typed-cell admission."""
import struct

from tests.opponent_role_epoch_reference import forecast as role_forecast, uniform
from tests.role_checkpoint_continuous_reference import CHANCE_TICKET, stage, take_world
from tests.role_checkpoint_resume_reference import STAGE_SLOT
from tests.role_fifth_world_reference import MAX_START, ROWS, SLOTS, TICKETS, encode_state, words
from tests.role_seeded_checkpoint_reference import chance_reference
from tests.virtual_joint_two_epoch_forecast_reference import copy, row_map
from tests.virtual_role_walk_reference import Q, need, resources
from tests.virtual_role_walk_wire_reference import Reader

COUNT=5
OUT=505064
IN=4096
ROWS_TOTAL=COUNT*ROWS
SLOTS_TOTAL=COUNT*SLOTS
FAMILIES=(198,352,198)
COMMITTED=tuple(COUNT*x for x in FAMILIES)
RESIDENT=tuple((2*COUNT-1)*x for x in FAMILIES)
CATALOG_LOOKUP=512+256*20+32*(ROWS_TOTAL+1).bit_length()+8*21
CATALOG_INIT=1024+8*(ROWS_TOTAL+388)
CATALOG_WORDS=1024+(32+21)*ROWS_TOTAL+320*388
SEED_CAP=1024+(1+COUNT*43)*2048+COUNT*204*16


def request(profile,seed,start,count=COUNT):
    need(type(profile) is int and 0<=profile<1<<64 and type(seed) is bytes and len(seed)==32 and
         type(start) is int and 0<=start<1<<64 and type(count) is int and 0<=count<1<<64,
         'five-world role request extent')
    return b'OPLR5I01'+words(1,profile,count,start)+seed


def forecast():
    old=resources()
    former=role_forecast()
    role=role_forecast(ROWS,SLOTS,204,ROWS_TOTAL)
    n,k=ROWS_TOTAL,SLOTS_TOTAL
    m=row_map(n)
    history=(old['history_work']-former[1]-former[10]+COUNT*(role[1]+role[10])//2
             +(COUNT-2)*(48*327+80*41+16+8*367+8*204))
    catalog=CATALOG_INIT+4*n*CATALOG_LOOKUP
    chance=old['chance_work']+(COUNT-2)*CHANCE_TICKET
    read=n*(160+128+2*m+128)
    stage_charge=COUNT*(1024+ROWS*(512+2*row_map(ROWS)+2*m+4*STAGE_SLOT+256+192+256))
    commit_charge=COUNT*(2048+ROWS*(256+m+128+256+128))
    enum=n*(256+row_map(ROWS))
    export=128*COUNT+15*ROWS*(256+4*(copy(649)+copy(382)+8))
    facade=512+COUNT*(role[0]-512)//2
    component=2048+128*COUNT+read+stage_charge+commit_charge+enum+export+12000*n+facade
    parent=1044096+COUNT*sum(old['raw'])+512+128*n+64*k+SEED_CAP+256
    work=43000000+catalog+history+chance+component+parent+16*(OUT+IN)
    entries=(old['entries']-old['catalog_words']-former[5]-old['output']+CATALOG_WORDS+
             256+48*n+16*k+2048+role[3]+OUT)
    payload=(old['payload']-64*old['catalog_words']-former[6]-8*old['output']+64*CATALOG_WORDS+
             2*2564*(649+382+64)+2*n*2048+64*64000+role[4]+8*OUT)
    need(work<=500000000 and entries<=2000000 and payload<=1<<30 and catalog<=42000000 and history<=42000000 and
         chance<=110000000 and component<=75000000 and parent<=115000000 and max(RESIDENT)<=2*2564,
         'five-world complete unchanged global and resident ceilings')
    return work,entries,payload,OUT,IN,catalog,history,chance,component,parent,sum(old['raw']),0,ROWS,SLOTS,n,k


def read_state(r):
    r.magic(b'OPLRCP03')
    epochs,n,k,rr,aa,grid=r.words(6)
    need((epochs,rr,aa,grid)==(COUNT,365,52,Q) and 0<n<=ROWS_TOTAL and 2*n<=k<=min(SLOTS_TOTAL,4*n),
         'five-world exact final image geometry')
    result={}
    for _ in range(n):
        row=r.words(5)
        need(row[:3] not in result and 2<=row[4]<=4,'five-world unique final row shape')
        values=[(r.integer(6),r.integer(1,False),r.words(1)[0]) for _ in range(row[4])]
        result[row[:3]]=(row,*map(tuple,zip(*values)))
    need(sum(x[0][4] for x in result.values())==k,'five-world final image action slots')
    return result


def sizes(record):
    if record is None:
        return 0,0,0
    m,r,a,p=record
    k=m[4]
    return k*any(r),k*any(a),k*(p!=uniform(k))


def add(*values):
    return tuple(map(sum,zip(*values)))


def tally(owned):
    return add((0,0,0),*(sizes(rec) for rec in owned.values()))


def typed_stage(world,before,after,peak):
    r=Reader(world,57776)
    r.magic(b'OPLRWO01')
    header=r.words(18)
    n=header[15]
    r.take(280)
    retained=tally(before)
    pending=growth=(0,0,0)
    count=0
    for _ in range(n):
        m=r.words(6)
        k=m[4]
        cells=[(r.words(1)[0],r.integer(7),r.words(1)[0]) for _ in range(k)]
        prior=sizes(before.get(m[:3]))
        delta_r=any(x[1] for x in cells)
        request=(k*bool(prior[0] or delta_r),k*bool(prior[1] or any(x[2] for x in cells)),k*bool(prior[2] or delta_r))
        growth=add(growth,tuple(a-b for a,b in zip(request,prior)))
        live=add(retained,pending,request)
        need(all(x<=b for x,b in zip(growth,FAMILIES)) and all(x<=b for x,b in zip(live,RESIDENT)),
             'five-world independently bounded requested cells before stage')
        peak=tuple(map(max,zip(peak,live)))
        if m[:3] in after:
            count+=1
            actual=sizes(after[m[:3]])
            need(all(x<=y for x,y in zip(actual,request)),'five-world actual row fits its staged request')
            pending=add(pending,actual)
    return peak,count


def verify(raw,profile,seed,start,fourth,expected):
    need(0<=start<=MAX_START,'five-world exact absolute successor')
    model=forecast()
    r=Reader(raw,OUT)
    r.magic(b'OPLR5E01')
    need(r.words(20)==(1,profile,start,start+COUNT,*model) and r.take(32)==seed,'five-world exact complete header')
    baseline=Reader(fourth,404088)
    baseline.take(200)
    seen,owned={},{}
    steps=[]
    pending_counts=[]
    peak=(0,0,0)
    need(row_map(812)==row_map(ROWS_TOTAL),'five-world shared fixed map-work expression')
    for epoch in range(1,COUNT+1):
        raw_world=take_world(r,epoch)
        prior=take_world(baseline,epoch) if epoch<COUNT else expected[0]
        need(raw_world==prior,'five-world exact whole-world raw trajectory at '+str(epoch))
        previous=owned.copy()
        steps.append(stage(raw_world,seen,owned))
        peak,num=typed_stage(raw_world,previous,owned,peak)
        pending_counts.append(num)
    final=read_state(r)
    need(final==owned and encode_state(final)==expected[1],'five-world exact independently continued final strategy')
    n,k=len(final),sum(row[0][4] for row in final.values())
    rows,slots=sum(x[0] for x in steps),sum(x[1] for x in steps)
    encounters=sum(sum(x[2][4]) for x in steps)
    raw_work,store_work,quantized,qwork=(sum(x[i] for x in steps) for i in range(3,7))
    store_work+=2048+128+256*n+k*(copy(649)+copy(382)+8)+512*rows+48*slots+128*sum(pending_counts)
    facade_work=512+COUNT*1280+256+1024*encounters+4224*rows
    lookups=3*rows+n
    block_count=len({(m[0],m[2]) for m in seen.values()})
    menu_count=len({m[3] for m in seen.values()})
    r.magic(b'OPLRRC01')
    receipt=r.words(36)
    facade=(facade_work,encounters,rows,encounters-rows,rows,slots,COUNT,max(x[0] for x in steps),max(x[1] for x in steps))
    store=(store_work,rows,rows,slots,COUNT,qwork,quantized,1,n,k,n,0,k,0)
    catalog=(CATALOG_INIT+lookups*CATALOG_LOOKUP,lookups,block_count,len(seen),sum(m[4] for m in seen.values()),
             menu_count,CATALOG_WORDS,64*CATALOG_WORDS)
    need(receipt[:23]==facade+store and receipt[24:32]==catalog and receipt[33:]==(model[7],COUNT*2,COUNT) and
         receipt[23]<=model[2] and receipt[32]<=model[6] and facade_work+store_work+qwork<=model[8],
         'five-world exact owner accounting')
    r.magic(b'OPLR5S01')
    used=tally(final)
    need(r.words(12)==(*COMMITTED,*RESIDENT,*used,*peak) and all(a<=b for a,b in zip(used,COMMITTED)),
         'five-world exact current and requested peak cell receipts')
    r.magic(b'OPLRSR03')
    tickets=tuple(n for step in steps for n in step[2][6])
    chance_blocks=tuple(n for i in range(COUNT) for n in chance_reference(seed,profile,start+i)[1])
    action_blocks=tuple((n+7)//8 for n in tickets)
    source=1024+2048*(1+sum(chance_blocks)+sum(action_blocks))+16*sum(tickets)
    need(source<=SEED_CAP and r.words(22)==(*chance_blocks,*action_blocks,sum(tickets),source),
         'five-world exact seed source and consume census')
    r.magic(b'OPLR5F01')
    parent,length=r.words(2)
    r.end()
    need(length==len(raw) and parent==1044096+raw_work+512+128*n+64*k+source+256 and parent<=model[9],
         'five-world complete parent accounting')
    return {'coordinates':3*(slots+k)+2*COUNT,'final_rows':n,'final_slots':k,'staged_rows':rows,
            'staged_slots':slots,'typed_cells':used,'requested_peak_cells':peak,'store_work':store_work,
            'parent_work':parent,'output_bytes':length}
