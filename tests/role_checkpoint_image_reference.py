"""Independent final-image metrics, exact row data and full-history witnesses."""
from itertools import combinations
import struct

from tests.virtual_role_walk_reference import Q, need
from tests.virtual_role_walk_wire_reference import Reader, quantizer_work
from tests.opponent_role_epoch_reference import allocate

IMAGE_CAP=120824
OUT_CAP=186208
HISTORY_SETUP=1280+4096*1105
HISTORY_CAP=HISTORY_SETUP+408*1800
DECODE_CAP=1024+8*IMAGE_CAP+256*408+512*1632
QWORK_CAP=12000*408
HANDS=tuple(combinations(range(52),2))


def extract(seeded):
    reader=Reader(seeded,285776)
    reader.magic(b'OPLRSE01')
    reader.words(10)
    reader.magic(b'OPLRFC01')
    reader.words(40)
    for epoch in (1,2):
        reader.magic(b'OPLRWO01')
        info=reader.words(18)
        rows,slots,tickets=info[15:]
        need(info[0]==epoch and 0<rows<=204 and 2*rows<=slots<=4*rows and tickets<=204,'bounded raw world extent')
        reader.take(280+48*rows+72*slots+64*tickets)
        reader.magic(b'OPLREN01')
        reader.words(3)
    start=reader.at
    reader.magic(b'OPLRCP01')
    commits,rows,slots,dr,da,q=reader.words(6)
    need((commits,dr,da,q)==(2,365,52,Q) and rows<=408 and 2*rows<=slots<=4*rows and slots<=1632,
         'closed checkpoint image extent')
    reader.take(40*rows+64*slots)
    final=seeded[start:reader.at]
    reader.magic(b'OPLRRC01')
    reader.words(36)
    reader.magic(b'OPLRSR01')
    reader.words(10)
    reader.magic(b'OPLRCF01')
    reader.words(2)
    reader.end()
    return final


def image_rows(image):
    reader=Reader(image,IMAGE_CAP)
    reader.magic(b'OPLRCP01')
    version,nr,ns,dr,da,q=reader.words(6)
    need((version,dr,da,q)==(2,365,52,Q) and 0<nr<=408 and 2*nr<=ns<=4*nr and
         ns<=1632 and len(image)==56+40*nr+64*ns,'bounded compact checkpoint image geometry')
    result=[]
    for _ in range(nr):
        at=reader.at
        descriptor=reader.words(5)
        need(descriptor[0] in (0,1) and descriptor[1]<1326 and descriptor[3]<388 and 2<=descriptor[4]<=4,
             'independent row identity domain')
        values=tuple((reader.integer(6),reader.integer(1,False),reader.words(1)[0]) for _ in range(descriptor[4]))
        result.append((descriptor,values,at))
    reader.end()
    return result,nr,ns


def path_witness(ctx, ordinal):
    path,visible=ordinal>>33,(ordinal>>30)&7
    cards=tuple((ordinal>>(6*i))&63 for i in range(visible))
    need(path<len(ctx.paths) and visible in (0,3,4,5) and (ordinal&((1<<30)-1))>>(6*visible)==0 and
         all(c<52 for c in cards) and len(set(cards))==visible and tuple(sorted(cards[:3]))==cards[:3],
         'independent complete visible prefix domain')
    parent={child:(p,action) for (p,action),child in ctx.children.items()}
    chain=[]
    while path:
        need(path in parent and len(chain)<15,'independent path witness length')
        path,edge=parent[path]
        chain.append((path,edge))
    codes=[]
    reveal_count=seen=0
    for p,edge in reversed(chain):
        node=ctx.nodes[ctx.paths[p]]
        if node.phase=='reveal':
            stop=node.state.board_length
            need(stop in (3,4,5) and seen<stop<=visible,'independent ordered reveal')
            codes.extend(c+1 for c in cards[seen:stop])
            seen=stop
            reveal_count+=1
        else:
            need(node.phase=='decision' and edge<len(node.edges),'independent legal action')
            codes.append(edge+1)
    need(seen==visible and len(codes)<=17,'independent path complete visible prefix')
    return cards,len(chain),reveal_count,tuple(codes+[0]*(17-len(codes)))


def verify(image, raw, ctx):
    inputs,nr,ns=image_rows(image)
    reader=Reader(raw,OUT_CAP)
    reader.magic(b'OPLRVI01')
    need(reader.words(7)==(1,nr,ns,IMAGE_CAP,DECODE_CAP,HISTORY_CAP,QWORK_CAP),'independent image restoration resource header')
    final=ctx.records[-1]
    lookup={key:(*final['numeric'][identity],final['policy'].get(identity,allocate(final['numeric'][identity][0])))
            for key,(identity,_,_k) in ctx.transport.items() if identity in final['numeric']}
    metadata={row[:3]:row[:5] for record in ctx.records for row in record['raw']}
    need(len(lookup)==nr,'independent final owner image census')
    history_work=HISTORY_SETUP
    masses=quantizer=0
    blocks=set()
    menus=set()
    depths=set()
    keys=set()
    for descriptor,values,_ in inputs:
        actor,holding,ordinal,source,k=descriptor
        key=descriptor[:3]
        cards,depth,reveals,order=path_witness(ctx,ordinal)
        hole=HANDS[holding]
        need(key not in keys and metadata.get(key)==descriptor and key in lookup and not set(cards)&set(hole),
             'independent exact unique full history and physical holding')
        keys.add(key)
        depths.add(len(cards))
        need(reader.words(8)==(*descriptor,*hole,depth) and reader.words(17)==order,
             'checkpoint candidate replayed complete literal path')
        regret,average,units=map(tuple,zip(*values))
        need((tuple(r<<260 for r in regret),tuple(a<<312 for a in average),units)==lookup[key] and
             units==allocate(regret),'independent restored policy, signed regret and average')
        need(tuple((reader.integer(6),reader.integer(1,False),reader.words(1)[0]) for _ in values)==values,
             'candidate exact decoded image values')
        need(sum(average)%Q==0 and sum(average)<=2*Q,'independent complete average mass')
        masses+=sum(average)//Q
        quantizer+=quantizer_work(regret)
        block=(ordinal,actor)
        history_work+=504+56*depth+32*reveals+16*k
        if block not in blocks:
            history_work+=56+16*k
            blocks.add(block)
        menus.add(source)
    reader.magic(b'OPLRVF01')
    lookups=2*nr
    catalog_work=1024+16*408+lookups*(512+256*20+32*(409).bit_length()+8*21)
    decode_work=1024+8*len(image)+256*nr+512*ns
    need(reader.words(11)==(nr,ns,masses,decode_work,history_work,catalog_work,lookups,len(blocks),len(menus),quantizer,nr),
         'independent exact row restoration owner and work receipts')
    reader.end()
    need(len(raw)==160+200*nr+64*ns,'independent complete output byte extent')
    return {'rows':nr,'slots':ns,'image_bytes':len(image),'board_sizes':sorted(depths),
            'quantizer_work':quantizer,'history_work':history_work,'catalog_work':catalog_work,'decode_work':decode_work}


def malformed(image, ctx):
    rows,nr,ns=image_rows(image)
    first,first_values,at=rows[0]
    last,last_values,end=rows[-1]
    visible_row=next((row for row in rows if (row[0][2]>>30)&7),None)
    need(visible_row is not None,'checkpoint guard witness visible board')
    descriptor,_,board_at=visible_row
    cards,_,_,_=path_witness(ctx,descriptor[2])
    foreign_holding=next(i for i,candidate in enumerate(HANDS) if cards[0] in candidate)

    def word(offset,value):
        changed=bytearray(image)
        struct.pack_into('<Q',changed,offset,value)
        return bytes(changed)

    def zero_cells(offset,k):
        changed=bytearray(image)
        changed[offset+40:offset+40+64*k]=bytes(64*k)
        return changed

    yield 'magic',b'OLDRCP01'+image[8:],'version'
    yield 'carrier',word(32,364),'preflight'
    yield 'truncated',image[:-1],'preflight'
    yield 'trailing',image+b'\0','preflight'
    yield 'oversize',bytes(IMAGE_CAP+1),'byte ceiling'
    yield 'late-actor',word(end,1-last[0]),'full-history'
    yield 'wrong-source',word(at+24,(first[3]+1)%388),'full-history'
    yield 'ordinal',word(at+16,1<<63),'directory key shape'
    yield 'visible-holding-collision',word(board_at+8,foreign_holding),'blocks a visible card'
    bad_cards=(descriptor[2]&~(63<<6))|((descriptor[2]&63)<<6)
    yield 'duplicate-flop',word(board_at+16,bad_cards),'flop order'
    yield 'invalid-holding',word(at+8,1326),'actor, hand, menu'
    yield 'wide-regret',word(at+40+5*8,1<<62),'signed regret'
    yield 'invalid-average-mass',word(at+40+48,first_values[0][1]^1),'average mass'
    sparse_orphan=zero_cells(end,last[4])
    for i,unit in enumerate(allocate((0,)*last[4])):
        struct.pack_into('<Q',sparse_orphan,end+40+64*i+56,unit)
    if all(r==a==0 for r,a,_ in last_values):
        raise ValueError('late sparse witness required')
    yield 'orphan-sparse-row',bytes(sparse_orphan),'sparse row'
    changed=bytearray(image)
    alternative=next(i for i in range(last[4]) if last_values[i][2]!=Q)
    for i in range(last[4]):
        struct.pack_into('<Q',changed,end+40+64*i+56,Q if i==alternative else 0)
    yield 'late-simplex-policy',bytes(changed),'exact regret matching'
    pair=next(((a,b) for a in rows for b in rows if a[0][4]==b[0][4] and a[2]<b[2]),None)
    need(pair is not None,'checkpoint duplicate exact row witness')
    a,b=pair
    size=40+64*a[0][4]
    yield 'duplicate-full-key',image[:b[2]]+image[a[2]:a[2]+size]+image[b[2]+size:],'duplicate full information row'
