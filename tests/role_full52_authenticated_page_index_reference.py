"""Prospective immutable authenticated page index for exact full52 generations.

A trusted root authenticates the index; touched pages and row records are
verified on demand. Root-only reopen is deliberately NOT a full backing audit.
The byte arrays are the bounded independent historical verification fixture,
not a production page-cache implementation or OS crash-safe publisher.
"""
from collections import Counter,OrderedDict
from dataclasses import dataclass
from hashlib import blake2b,sha256
import json
import struct

from tests.role_full52_durable_sequential_reference import pinned,OUTPUT_CAP
from tests.role_full52_durable_batch_reference import decode,encode
from tests.role_full52_suit_orbit_sampled_reference import FixtureOrbit,HOLDING_INDEX,HOLDING_ROWS,canonical_visible
from tests.role_checkpoint_continuous_reference import take_world,stage
from tests.role_proof9_cold_training_reference import world_shapes
from tests.virtual_role_walk_wire_reference import Reader
from tests.virtual_role_walk_reference import need
from tests.opponent_role_epoch_reference import uniform

PAGE_CAP=4096
LEAF_MAX=30
BRANCH_MAX=32
CACHE_PAGES=8
HEADER=104
LEAF_BYTES=128
REF_BYTES=112
ZERO_HASH=bytes(32)
ZERO_AGG=(0,)*8
INDEX_LIMIT=1600
FILTER_BITS=8192
FILTER_BYTES=FILTER_BITS//8
FILTER_FRAME_BYTES=8+16+REF_BYTES+FILTER_BYTES
PAGE_DOMAIN=b"OPL-ROLE-PAGE-V1"
ROW_DOMAIN=b"OPL-ROLE-PAGE-ROW-V1"
FILTER_DOMAIN=b"OPL-ROLE-PAGE-GENERATION-V1"
MEMBERSHIP_DOMAIN=b"OPL-PAGE-NEGATIVE-V1"


def digest(raw,domain=PAGE_DOMAIN):return blake2b(domain+raw).digest()[:32]


def words(values):return struct.pack('<'+'Q'*len(values),*values)


def read_words(raw,offset,n):return struct.unpack_from('<'+'Q'*n,raw,offset)


def packed(parts):
    actor,holding,ordinal=parts[:3]
    need(actor in (0,1) and 0<=holding<1326 and 0<=ordinal<1<<44,'page index full visible key widths')
    return (actor<<55)|(holding<<44)|ordinal


def add_agg(rows):
    out=tuple(sum(v[i] for v in rows) for i in range(8))
    return out


def valid_agg(a):
    index,live,slots,payload,regrets,averages,policies,extent=a
    need(0<index<=INDEX_LIMIT and 0<=live<=index and 2*live<=slots<=4*live and
         0<=regrets<=slots and 0<=averages<=slots and 0<=policies<=slots and
         49*live<=extent<=289*live and 2048*live+64*slots<=payload<=4096*live,
         'page index exact bounded authenticated aggregate shape')


@dataclass(frozen=True)
class Entry:
    desc:tuple
    record_digest:bytes
    payload:int
    regret_cells:int
    average_cells:int
    policy_cells:int

    @property
    def key(self):return packed(self.desc)

    @property
    def agg(self):
        _,_,_,_,k,_,size,present=self.desc
        return (1,present,k*present,self.payload,self.regret_cells,self.average_cells,self.policy_cells,size)

    def raw(self):
        return words(self.desc)+self.record_digest+words((self.payload,self.regret_cells,self.average_cells,self.policy_cells))

    @staticmethod
    def from_row(desc,record,epoch,fixture):
        if not desc[7]:
            need(desc[5:]==(0,0,0) and record is None,'page index exact absent descriptor')
            return Entry(desc,ZERO_HASH,0,0,0,0)
        need(record is not None and len(record)==desc[6],'page index exact live frame size')
        row=decode(record,epoch,fixture)
        shape,r,a,p=row
        need(shape==desc[:5],'page index exact live compact descriptor')
        k=shape[4]
        payload=2048+64*k+sum(abs(v).bit_length() for v in r)+sum(v.bit_length() for v in a)
        return Entry(desc,digest(record,ROW_DOMAIN),payload,k*bool(any(r)),k*bool(any(a)),k*(tuple(p)!=uniform(k)))


@dataclass(frozen=True)
class Ref:
    digest:bytes
    lo:int
    hi:int
    agg:tuple

    def raw(self):return self.digest+words((self.lo,self.hi,*self.agg))

    def check(self):
        need(len(self.digest)==32 and self.digest!=ZERO_HASH and 0<=self.lo<=self.hi<1<<56,
             'page index exact authenticated child reference extent')
        valid_agg(self.agg)


@dataclass(frozen=True)
class Page:
    leaf:bool
    items:tuple

    def descriptor(self):
        need(self.items,'page index nonempty page')
        a=add_agg([v.agg for v in self.items])
        lo=self.items[0].key if self.leaf else self.items[0].lo
        hi=self.items[-1].key if self.leaf else self.items[-1].hi
        raw=(b'OPLMPI01'+words((int(not self.leaf),len(self.items),lo,hi,*a))+
             b''.join(v.raw() for v in self.items))
        need(len(raw)<=PAGE_CAP,'page index bounded immutable page extent')
        return Ref(digest(raw),lo,hi,a),raw


def parse_page(raw,ref,fixture):
    need(HEADER<len(raw)<=PAGE_CAP and raw[:8]==b'OPLMPI01' and digest(raw)==ref.digest,
         'page index authenticated immutable page bytes')
    kind,n,lo,hi,*agg=read_words(raw,8,12)
    need(kind in (0,1) and (lo,hi,tuple(agg))==(ref.lo,ref.hi,ref.agg),
         'page index trusted page range and aggregate')
    items=[]
    if kind==0:
        need(0<n<=LEAF_MAX and len(raw)==HEADER+n*LEAF_BYTES,'page index exact bounded leaf extent')
        for i in range(n):
            pos=HEADER+i*LEAF_BYTES
            desc=read_words(raw,pos,8)
            actor,holding,ordinal,source,k,offset,size,present=desc
            key,actual_source,actual_k=fixture.compact_key(ordinal,actor,holding)
            need(key==desc[:3] and (source,k)==(actual_source,actual_k) and present in (0,1),
                 'page index canonical exact visible descriptor')
            rec=raw[pos+64:pos+96]
            payload,r,a,p=read_words(raw,pos+96,4)
            if present:
                need(49<=size<=289 and rec!=ZERO_HASH and offset+size<=8*1024*1024 and
                     r in (0,k) and a in (0,k) and p in (0,k) and (r or a) and
                     2048+64*k<=payload<=4096,
                     'page index valid live descriptor and typed aggregate')
            else:
                need((offset,size,payload,r,a,p)==(0,0,0,0,0,0) and rec==ZERO_HASH,
                     'page index exact absent descriptor and zero aggregate')
            items.append(Entry(desc,rec,payload,r,a,p))
        keys=[v.key for v in items]
        need(keys==sorted(set(keys)),'page index strictly sorted unique leaf keys')
    else:
        need(0<n<=BRANCH_MAX and len(raw)==HEADER+n*REF_BYTES,'page index exact bounded branch extent')
        for i in range(n):
            pos=HEADER+i*REF_BYTES
            low,high,*a=read_words(raw,pos+32,10)
            child=Ref(raw[pos:pos+32],low,high,tuple(a));child.check()
            items.append(child)
        need(all(a.hi<b.lo for a,b in zip(items,items[1:])),
             'page index strictly disjoint ordered child key ranges')
    page=Page(kind==0,tuple(items))
    calculated,canonical=page.descriptor()
    need(calculated==ref and canonical==raw,'page index exact canonical self-consistent page aggregate')
    return page


class Store:
    def __init__(self,fixture,objects=None):
        self.fixture=fixture
        self.objects={} if objects is None else dict(objects)
        self.cache=OrderedDict()
        self.receipt=Counter()

    def put(self,page):
        ref,raw=page.descriptor()
        # New page construction also validates its complete canonical wire.
        need(parse_page(raw,ref,self.fixture)==page,'page index independently validated new immutable page')
        if ref.digest in self.objects:
            need(self.objects[ref.digest]==raw,'page index immutable content-address collision')
            self.receipt['deduplicated_page_writes']+=1
        else:
            self.objects[ref.digest]=raw
            self.receipt['new_page_writes']+=1
            self.receipt['new_page_bytes']+=len(raw)
        return ref

    def open(self,ref):
        ref.check()
        if ref.digest in self.cache:
            saved,page=self.cache[ref.digest]
            need(saved==ref,'page index exact cached authenticated reference')
            self.cache.move_to_end(ref.digest)
            self.receipt['page_cache_hits']+=1
            return page
        need(ref.digest in self.objects,'page index missing authenticated page')
        raw=self.objects[ref.digest]
        self.receipt['page_read_misses']+=1
        self.receipt['page_read_bytes']+=len(raw)
        page=parse_page(raw,ref,self.fixture)
        if len(self.cache)==CACHE_PAGES:
            self.cache.popitem(last=False)
        self.cache[ref.digest]=(ref,page)
        self.receipt['peak_cached_pages']=max(self.receipt['peak_cached_pages'],len(self.cache))
        return page

    def record(self,entry,backing,epoch):
        if entry is None or not entry.desc[7]:
            return None
        offset,size=entry.desc[5:7]
        need(offset<=len(backing) and size<=len(backing)-offset,'page index bounded referenced record extent')
        raw=bytes(backing[offset:offset+size])
        self.receipt['live_record_reads']+=1
        self.receipt['live_record_read_bytes']+=size
        need(digest(raw,ROW_DOMAIN)==entry.record_digest,'page index authenticated accessed live record')
        expected=Entry.from_row(entry.desc,raw,epoch,self.fixture)
        need(expected==entry,'page index exact accessed numeric and family census')
        return decode(raw,epoch,self.fixture)


def groups(items,cap):
    count=(len(items)+cap-1)//cap
    need(count>0,'page index nonempty balanced partition')
    base,extra=divmod(len(items),count)
    at=0
    for i in range(count):
        take=base+(i<extra)
        yield tuple(items[at:at+take])
        at+=take
    need(at==len(items),'page index exact complete balanced partition')


def bulk(store,entries):
    need(entries and [x.key for x in entries]==sorted(set(x.key for x in entries)),
         'page index exact bulk sorted entries')
    refs=[store.put(Page(True,g)) for g in groups(entries,LEAF_MAX)]
    while len(refs)>1:
        refs=[store.put(Page(False,g)) for g in groups(refs,BRANCH_MAX)]
    return refs[0]


def child_at(refs,key):
    # A new key in a gap is assigned to the next child; after the last
    # interval it extends that child. Existing keys have exactly one route.
    for i,ref in enumerate(refs):
        if key<=ref.hi:return i
    return len(refs)-1


def lookup(store,root,key):
    ref=root
    depth=0
    while True:
        depth+=1
        need(depth<=16,'page index bounded lookup depth')
        page=store.open(ref)
        if page.leaf:
            result=next((x for x in page.items if x.key==key),None)
            return result,depth
        ref=page.items[child_at(page.items,key)]


def update_many(store,root,updates):
    need(updates and [x.key for x in updates]==sorted(set(x.key for x in updates)),
         'page index exact sorted unique epoch upserts')
    def visit(ref,rows,depth):
        need(depth<=16,'page index bounded copy-on-write update depth')
        page=store.open(ref)
        if page.leaf:
            merged={x.key:x for x in page.items}
            for row in rows:
                old=merged.get(row.key)
                need(old is None or old.desc[:5]==row.desc[:5],'page index immutable descriptor shape on upsert')
                merged[row.key]=row
            entries=[v for _,v in sorted(merged.items())]
            return [store.put(Page(True,g)) for g in groups(entries,LEAF_MAX)]
        distributed={}
        for row in rows:
            distributed.setdefault(child_at(page.items,row.key),[]).append(row)
        children=[]
        for i,child in enumerate(page.items):
            children.extend(visit(child,distributed[i],depth+1) if i in distributed else [child])
        return [store.put(Page(False,g)) for g in groups(children,BRANCH_MAX)]
    refs=visit(root,updates,1)
    while len(refs)>1:
        refs=[store.put(Page(False,g)) for g in groups(refs,BRANCH_MAX)]
    return refs[0]


def audit(store,root,backing,epoch):
    entries={}
    rows={}
    heights=set()
    pages=set()
    def walk(ref,depth,is_root):
        need(depth<=16 and ref.digest not in pages,'page index acyclic unique page path')
        pages.add(ref.digest)
        page=store.open(ref)
        if page.leaf:
            need(is_root or len(page.items)>=LEAF_MAX//2,'page index nonroot leaf minimum occupancy')
            heights.add(depth)
            for row in page.items:
                key=row.desc[:3]
                need(key not in entries,'page index full audit unique descriptor')
                entries[key]=row
                numeric=store.record(row,backing,epoch)
                if numeric is not None:rows[key]=numeric
        else:
            need(len(page.items)>=2 if is_root else len(page.items)>=BRANCH_MAX//2,
                 'page index nonroot branch minimum occupancy')
            for child in page.items:walk(child,depth+1,False)
    walk(root,1,True)
    need(len(heights)==1 and add_agg([e.agg for e in entries.values()])==root.agg,
         'page index full independent uniform-depth audited aggregate')
    return entries,rows,next(iter(heights)),len(pages)


def manifest(raw,epoch,backing,fixture):
    need(len(raw)>=232 and raw[:8]==b'OPLDBM01','page index exact trusted historical native manifest')
    end,extent,live_bytes,live,indexed=read_words(raw,128,5)
    need(end==epoch and len(backing)==extent and len(raw)==232+64*indexed and indexed<=INDEX_LIMIT,
         'page index exact historical native manifest census')
    entries={}
    for i in range(indexed):
        desc=read_words(raw,232+64*i,8)
        key=desc[:3]
        need(key not in entries,'page index complete historical unique key')
        record=backing[desc[5]:desc[5]+desc[6]] if desc[7] else None
        entries[key]=Entry.from_row(desc,record,epoch,fixture)
    need(list(entries)==sorted(entries) and sum(x.agg[1] for x in entries.values())==live and
         sum(x.agg[7] for x in entries.values())==live_bytes,'page index exact historical entry and byte census')
    return entries


def raw_worlds(case):
    r=Reader(case['sequential_stdout'],case['sequential_proof']['header'][7])
    r.magic(b'OPLR9E17');r.take(192);r.magic(b'OPLRDP01');r.take(13*8+64)
    return [take_world(r,i) for i in range(33,49)]


def controls(fixture,objects,root,backing,epoch,expected):
    def fail(name,fn,match):
        try:fn()
        except ValueError as e:
            need(match in str(e),'page index exact adverse control reason '+name+': '+str(e))
            return name
        raise ValueError('page index adverse control accepted '+name)

    s=Store(fixture,objects)
    page=s.open(root)
    need(not page.leaf,'page index nontrivial authenticated child control')
    child=page.items[0]
    store=Store(fixture,objects)
    raw=bytearray(store.objects[child.digest]);raw[-1]^=1;store.objects[child.digest]=bytes(raw)
    # Root-only acceptance deliberately does not claim untouched descendants
    # or records are verified.
    need(store.open(root)==page and store.receipt['page_read_misses']==1,'page index root-only intended scope')
    offpath=fail('access-corrupt-child',lambda:lookup(store,root,child.lo),'authenticated immutable page bytes')
    altered=Store(fixture,objects)
    raw=bytearray(altered.objects[root.digest]);raw[-1]^=1;altered.objects[root.digest]=bytes(raw)
    bad_root=fail('corrupt-root',lambda:altered.open(root),'authenticated immutable page bytes')
    missing=Store(fixture,objects)
    missing_ref=Ref(bytes([0xff])*32,root.lo,root.hi,root.agg)
    wrong=fail('wrong-trusted-root',lambda:missing.open(missing_ref),'missing authenticated page')
    live=next(e for e in expected.values() if e.desc[7])
    raw=bytearray(backing);raw[live.desc[5]]^=1
    record_store=Store(fixture,objects)
    entry,_=lookup(record_store,root,live.key)
    need(entry==live,'page index tampered record exact metadata')
    record=fail('access-corrupt-live-record',lambda:record_store.record(entry,raw,epoch),'authenticated accessed live record')
    absent=next(e for e in expected.values() if not e.desc[7])
    absent_entry,_=lookup(s,root,absent.key)
    need(absent_entry==absent and s.record(absent_entry,backing,epoch) is None,
         'page index authenticated known absent descriptor')
    absent_key=None
    for hand in HOLDING_ROWS:
        h,_=canonical_visible(hand,())
        candidate=(0,HOLDING_INDEX[h],0)
        if candidate not in expected:
            fixture.compact_key(0,0,candidate[1])
            absent_key=packed(candidate)
            break
    need(absent_key is not None and lookup(s,root,absent_key)[0] is None,'page index authenticated unseen legal key absence')
    # Reauthenticate a malformed duplicate leaf with a new trusted digest.
    leaf_ref=child
    leaf=s.open(leaf_ref)
    while not leaf.leaf:
        leaf_ref=leaf.items[0];leaf=s.open(leaf_ref)
    need(len(leaf.items)>1,'page index duplicate leaf control')
    dup=Page(True,(leaf.items[0],*leaf.items[:-1]))
    ref_bad,raw=dup.descriptor()
    malformed=Store(fixture,{ref_bad.digest:raw})
    duplicate=fail('reauthenticated-duplicate-leaf',lambda:malformed.open(ref_bad),'strictly sorted unique leaf keys')
    return {'refusals':[offpath,bad_root,wrong,record,duplicate],
            'offpath_corruption_not_detected_on_root_only_open':True,
            'known_absent_descriptor_proved':True,'unseen_legal_key_proved_absent':True}


class NegativeFilter:
    """Monotone all-descriptor membership filter; never authorizes presence."""
    def __init__(self,bits=None):
        self.bits=bytearray(FILTER_BYTES) if bits is None else bytearray(bits)
        need(len(self.bits)==FILTER_BYTES,'page index bounded negative filter extent')

    @staticmethod
    def positions(key):
        raw=digest(struct.pack('<Q',key),MEMBERSHIP_DOMAIN)
        return tuple(int.from_bytes(raw[i:i+2],'little')%FILTER_BITS for i in range(0,8,2))

    def add(self,key):
        for bit in self.positions(key):
            self.bits[bit//8]|=1<<(bit%8)

    def may_contain(self,key):
        return all(self.bits[bit//8]&(1<<(bit%8)) for bit in self.positions(key))

    @classmethod
    def from_entries(cls,entries):
        result=cls()
        for e in entries:
            result.add(e.key)
        need(all(result.may_contain(e.key) for e in entries),'page index independently constructed no-false-negative set')
        return result

    def frame(self,root,epoch,extent):
        need(32<=epoch<=48 and 0<extent<=8*1024*1024,'page index named generation epoch and extent')
        raw=b'OPLMPG01'+words((epoch,extent))+root.raw()+bytes(self.bits)
        need(len(raw)==FILTER_FRAME_BYTES,'page index root-bound negative filter frame')
        return raw

    @classmethod
    def reopen(cls,raw,root,epoch,extent,trusted):
        need(len(raw)==FILTER_FRAME_BYTES and raw[:8]==b'OPLMPG01' and digest(raw,FILTER_DOMAIN)==trusted and
             read_words(raw,8,2)==(epoch,extent) and raw[24:24+REF_BYTES]==root.raw(),
             'page index authenticated root-bound negative filter')
        return cls(raw[24+REF_BYTES:])


def case_study(case,fixture,emit=None):
    before=case['before'];after=case['sequential_after']
    initial=manifest(before['manifest32.bin'],32,before['rows.bin'],fixture)
    final=manifest(after['manifest48.bin'],48,after['rows.bin'],fixture)
    builder=Store(fixture)
    root=bulk(builder,list(initial.values()))
    old_root=root
    old_objects=dict(builder.objects)
    initial_build=dict(builder.receipt)
    pre_audit=Store(fixture,old_objects)
    entries,rows,height,pages=audit(pre_audit,root,before['rows.bin'],32)
    need(entries==initial,'page index complete exact predecessor offline audit')
    initial_rows=dict(rows)
    mutable=dict(entries)
    seen={k:v.desc[:5] for k,v in entries.items()}
    backing=bytearray(before['rows.bin'])
    store=Store(fixture,old_objects)
    root_page=store.open(root)
    reopen=dict(store.receipt)
    filtered_store=Store(fixture,old_objects)
    filtered_root=root
    filtered_store.open(filtered_root)
    initial_filter=NegativeFilter.from_entries(list(initial.values()))
    initial_frame=initial_filter.frame(root,32,len(before['rows.bin']))
    expected_filter_digest=digest(initial_frame,FILTER_DOMAIN)
    member_filter=NegativeFilter.reopen(initial_frame,root,32,len(before['rows.bin']),expected_filter_digest)
    filter_reopen={**dict(filtered_store.receipt),'authenticated_filter_frame_bytes':len(initial_frame)}
    negative_counts=Counter()
    naive_store=Store(fixture,old_objects)
    naive_root=root
    visits=0;max_depth=0
    epochs=[]
    generation_frames={32:initial_frame}
    lookup_plan=[]
    for epoch,raw in enumerate(raw_worlds(case),33):
        shapes=world_shapes(raw)
        for shape in shapes:
            key=shape[:3]
            entry,depth=lookup(store,root,packed(key))
            need(entry==mutable.get(key) and store.record(entry,backing,epoch-1)==rows.get(key),
                 'page index independent actual per-stage prior lookup')
            if member_filter.may_contain(packed(key)):
                alternative,_=lookup(filtered_store,filtered_root,packed(key))
                negative_counts['positive_candidates']+=1
                negative_counts['false_positives']+=int(alternative is None)
            else:
                alternative=None
                negative_counts['authenticated_negative_skips']+=1
                need(key not in mutable,'page index negative filter may not omit any known descriptor')
            need(alternative==entry and filtered_store.record(alternative,backing,epoch-1)==rows.get(key),
                 'page index filtered and baseline exact prior lookup')
            lookup_plan.append({'generation':epoch-1,'key':packed(key),'descriptor':None if entry is None else entry.desc,
                                'record_digest':None if entry is None else entry.record_digest.hex(),
                                'entry_wire':None if entry is None else entry.raw().hex()})
            visits+=1;max_depth=max(max_depth,depth)
        stage(raw,seen,rows)
        changes=[]
        for shape in shapes:
            key=shape[:3]
            if key in rows:
                frame=encode(rows[key],epoch,fixture)
                offset=len(backing)
                need(after['rows.bin'][offset:offset+len(frame)]==frame,'page index exact actual new compact append frame')
                backing.extend(frame)
                desc=(*shape,offset,len(frame),1)
                updated=Entry.from_row(desc,frame,epoch,fixture)
            else:
                updated=Entry.from_row((*shape,0,0,0),None,epoch,fixture)
            mutable[key]=updated;changes.append(updated)
        ordered=sorted(changes,key=lambda x:x.key)
        root=update_many(store,root,ordered)
        filtered_root=update_many(filtered_store,filtered_root,ordered)
        need(filtered_root==root,'page index filter cannot alter exact update or root')
        for row in ordered:
            member_filter.add(row.key)
            naive_root=update_many(naive_store,naive_root,[row])
        need(root.agg==naive_root.agg==add_agg([x.agg for x in mutable.values()]),
             'page index exact per-epoch batched and naive authenticated aggregate')
        filter_frame=member_filter.frame(root,epoch,len(backing))
        generation_frames[epoch]=filter_frame
        epochs.append({'epoch':epoch,'root':root.digest.hex(),'aggregate':root.agg,
                       'root_bound_generation_digest':digest(filter_frame,FILTER_DOMAIN).hex(),'changed_descriptors':len(changes)})
    need(bytes(backing)==after['rows.bin'] and mutable==final,'page index exact complete actual T48 backing and descriptor state')
    final_audit=Store(fixture,store.objects)
    entries,actual,final_height,final_pages=audit(final_audit,root,backing,48)
    need(entries==final and actual==rows,'page index complete independent final offline audit')
    naive_audit=Store(fixture,naive_store.objects)
    naive_entries,naive_rows,_,_=audit(naive_audit,naive_root,backing,48)
    need(naive_entries==final and naive_rows==rows,'page index independently audited per-row copy-on-write variant')
    expected_bits=NegativeFilter.from_entries(list(final.values()))
    need(member_filter.bits==expected_bits.bits and all(member_filter.may_contain(e.key) for e in final.values()),
         'page index exact monotone filter and full final no-false-negative audit')
    final_filter_frame=member_filter.frame(root,48,len(backing))
    need(NegativeFilter.reopen(final_filter_frame,root,48,len(backing),digest(final_filter_frame,FILTER_DOMAIN)).bits==expected_bits.bits,
         'page index exact candidate root-bound filter frame')
    tampered=bytearray(final_filter_frame);tampered[-1]^=1
    try:
        NegativeFilter.reopen(bytes(tampered),root,48,len(backing),digest(final_filter_frame,FILTER_DOMAIN))
    except ValueError as e:
        need('authenticated root-bound negative filter' in str(e),'page index exact filter tamper refusal')
    else:raise ValueError('page index corrupt negative filter accepted')
    need(negative_counts['authenticated_negative_skips']+negative_counts['positive_candidates']==visits and
         filtered_store.receipt['live_record_reads']==store.receipt['live_record_reads'],
         'page index exact negative and positive lookup inventory')
    old_audit=Store(fixture,store.objects)
    old_entries,old_rows,_,_=audit(old_audit,old_root,before['rows.bin'],32)
    need(old_entries==initial and old_rows==initial_rows and
         all(store.objects[d]==raw for d,raw in old_objects.items()),'page index immutable prior root and all page bytes')
    artifacts={'rows32.bin':before['rows.bin'],'rows48.bin':bytes(backing),
               'lookup-plan.json':(json.dumps(lookup_plan,sort_keys=True,separators=(',',':'))+'\n').encode()}
    artifacts.update({f'generation{epoch}.bin':frame for epoch,frame in generation_frames.items()})
    artifacts.update({f'pages/{mark.hex()}.bin':raw for mark,raw in store.objects.items()})
    inventory=[{'name':name,'bytes':len(data),'sha256':sha256(data).hexdigest()} for name,data in sorted(artifacts.items())]
    need(len(artifacts)<=1024 and sum(len(data) for data in artifacts.values())<=4*1024*1024,
         'page index bounded complete handoff artifact inventory')
    if emit is not None:
        emit(artifacts)
    return {'seed':case['seed'],'artifact_inventory':inventory,'prior_root':old_root.digest.hex(),
            'prior_generation_digest':expected_filter_digest.hex(),
            'candidate_generation_digest':digest(final_filter_frame,FILTER_DOMAIN).hex(),'candidate_root':root.digest.hex(),
            'prior_aggregate':old_root.agg,'candidate_aggregate':root.agg,'initial_height':height,
            'initial_reachable_pages':pages,'final_height':final_height,'final_reachable_pages':final_pages,
            'initial_bulk_build':initial_build,'root_only_reopen':reopen,'lookup_and_batched_updates_including_reopen':dict(store.receipt),
            'negative_filter_root_only_reopen':filter_reopen,
            'filtered_lookup_and_batched_updates_including_reopen':dict(filtered_store.receipt),
            'filter_lookup_counts':dict(negative_counts),'filter_final_frame_bytes':len(final_filter_frame),
            'filter_bits_set_final':sum(v.bit_count() for v in member_filter.bits),'filter_tamper_refused':True,
            'naive_per_row_copy_on_write_updates':dict(naive_store.receipt),
            'naive_candidate_root':naive_root.digest.hex(),'naive_final_offline_audit':dict(naive_audit.receipt),
            'batched_vs_naive_new_page_bytes':(store.receipt['new_page_bytes'],naive_store.receipt['new_page_bytes']),
            'normal_lookup_visits':visits,'max_lookup_depth':max_depth,'exact_immutable_predecessor':True,
            'old_full_prefix_bytes':len(before['rows.bin']),'old_full_manifest_bytes':len(before['manifest32.bin']),
            'old_live_record_bytes':old_root.agg[7],'final_backing_extent':len(backing),
            'offline_final_audit':dict(final_audit.receipt),'epochs':epochs,
            'adverse_controls':controls(fixture,store.objects,root,backing,48,final)}


def forecast_bound(n):
    height=1
    while 2*(LEAF_MAX//2)*(BRANCH_MAX//2)**(height-1)<=n:
        height+=1
    return {'indexed_keys':n,'maximum_balanced_lookup_page_count':height,
            'maximum_uncached_lookup_page_bytes':height*PAGE_CAP,
            'maximum_single_record_bytes':289,'cache_page_bytes_upper':CACHE_PAGES*PAGE_CAP}


def report(emit=None):
    fixture=FixtureOrbit()
    cases,pin=pinned()
    rows=[case_study(case,fixture,None if emit is None else lambda items,index=index:emit(index,items))
          for index,case in cases.items()]
    return {'status':'prospective-exact-immutable-authenticated-page-index',
            'scope':'bounded historical actual T32+16 full52 generations, logical page/record reads and COW writes',
            'parent_native_report_sha256':pin,'native_calls':0,'native_admission_verified':False,
            'filesystem_atomic_publication_verified':False,'power_loss_recovery_verified':False,
            'full_prefix_authenticated_at_reopen':False,'full_offline_audits_verified':True,
            'externally_trusted_root_reference_bytes':REF_BYTES,'negative_filter_bytes':FILTER_BYTES,
            'negative_filter_frame_bytes':FILTER_FRAME_BYTES,'fixed_filter_large_index_scalability_claim':False,'hash_contract':'BLAKE2b-512 truncated to first 32 bytes with distinct page, row, generation and membership domains',
            'resident_page_cache_cap':CACHE_PAGES,'page_bytes_cap':PAGE_CAP,'leaf_max':LEAF_MAX,'branch_max':BRANCH_MAX,
            'seeds':rows,'structural_forecasts':[forecast_bound(n) for n in (1600,1000000,1000000000,686363758366)]}
