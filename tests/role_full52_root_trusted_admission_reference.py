"""Prospective exact root-trusted whole-game prior admission certificate.

This is a semantic transition proof, not a replacement of the production
Role/State owner. A certificate digest is trusted by the caller only after
an authorized full prior audit or exact authorized successor publication.
A hash alone cannot grant that authority.
"""
from collections import Counter, OrderedDict
from dataclasses import dataclass,fields,is_dataclass,replace
from fractions import Fraction
from hashlib import sha256
import json
import math
import struct

from tests import role_full52_addressed_page_log_reference as page
from tests import role_addressed_page_log_native_reference as native
from tests.opponent_role_epoch_reference import Q,allocate
from tests.virtual_role_walk_reference import need

v1=page.v1
CERT_DOMAIN=b'OPL-ROOT-TRUST-ADMISSION-CERTIFICATE-V1'
AUTHORITY_DOMAIN=b'OPL-ROOT-TRUST-SEMANTIC-AUTHORITY-V1'
TRANSITION_DOMAIN=b'OPL-ROOT-TRUST-EXACT-STAGE-TRANSITION-V1'
CERT_BYTES=352
ROW_LIMIT=1600
SLOT_LIMIT=4200
ZERO=bytes(32)


def stable(value):
    if value is None or isinstance(value,(bool,int,str)):return value
    if isinstance(value,bytes):return {'bytes':value.hex()}
    if isinstance(value,float):
        need(math.isfinite(value),'root-trusted finite exact binary64 semantic field')
        return {'binary64_le':struct.pack('<d',value).hex()}
    if isinstance(value,Fraction):return {'fraction':[value.numerator,value.denominator]}
    if is_dataclass(value):
        return {'type':type(value).__name__,'fields':{f.name:stable(getattr(value,f.name)) for f in fields(value)}}
    if isinstance(value,(tuple,list)):return [stable(v) for v in value]
    if isinstance(value,(set,frozenset)):
        return sorted((stable(v) for v in value),key=lambda x:wire(x))
    if isinstance(value,dict):
        return {'map':sorted(([stable(k),stable(v)] for k,v in value.items()),key=lambda x:wire(x[0]))}
    raise ValueError('unrecognized exact authority field '+type(value).__name__)


def wire(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()


def authority(fixture,identity):
    need(len(identity)==96 and len(fixture.nodes)==388 and len(fixture.paths)==1105 and len(v1.HOLDING_ROWS)==1326,
         'root-trusted exact named whole-game authority extent')
    # This binds the independently constructed full betting template
    # (including states, edges and occurrence routes), physical holding
    # order and arithmetic/card/seat semantics. It is not an assertion
    # that a self-supplied hash authenticates arbitrary executable code.
    semantic={'schema':'full52-common-suit-uniform-role-root-trusted-semantic-authority-v1',
        'original_game_profile_identity':identity[:64].hex(),
        'deck_order':'rank-major-with-four-fixed-suit-indices-0-through-51',
        'global_seat_order':['SB','BB'],'physical_holdings':stable(v1.HOLDING_ROWS),
        'nodes':stable(fixture.nodes),'occurrence_sources':stable(fixture.paths),
        'occurrence_routes':[[a,b,c] for (a,b),c in sorted(fixture.children.items())],
        'chance':'uniform compatible global seat holdings and unordered flop, ordered turn/river with physical blockers',
        'carrier':'common suit canonical own holding and exact visible ordered history only, no hidden future cards',
        'arithmetic':{'grid_bits':52,'signed_regret_denominator_bits':365,'signed_regret_width_bits':375,
                      'average_numerator_width_bits':58,'conservative_absolute_lifetime':63,
                      'stage':'frozen role sampled exact D365 raw updates; existing exact Q52 regret allocation',
                      'ticket_domain':6},
        'admitted_indexed_rows':ROW_LIMIT,'admitted_live_slots':SLOT_LIMIT,
        'semantic_authority_requires_audited_issuer':True}
    raw=wire(semantic)
    need(len(raw)<=2<<20,'root-trusted bounded exact semantic authority description')
    return raw,page.digest(raw,AUTHORITY_DOMAIN)


def shape(fixture,desc):
    need(len(desc)==5,'root-trusted exact complete descriptor shape extent')
    actor,holding,ordinal,source,actions=desc
    key,expected_source,expected_actions=fixture.compact_key(ordinal,actor,holding)
    need(key==desc[:3] and (source,actions)==(expected_source,expected_actions),
         'root-trusted exact whole-game History source/action identity')
    return v1.packed(key)


def strict_record(fixture,entry,raw,epoch):
    need(v1.Entry.from_row(entry.desc,raw,epoch,fixture)==entry,'root-trusted exact compact record and family census')
    numeric=v1.decode(raw,epoch,fixture)
    need(sum(numeric[2])%Q==0 and numeric[3]==allocate(numeric[1]),
         'root-trusted exact durable average mass and Q52 policy')
    return numeric


def census(aggregate):
    indexed,live,slots,payload,regrets,averages,policies,bytes_live=aggregate
    v1.valid_agg(aggregate)
    need(indexed<=ROW_LIMIT and slots<=SLOT_LIMIT and all(v<=SLOT_LIMIT for v in (regrets,averages,policies)),
         'root-trusted unchanged admitted indexed/typed slot bounds')
    return {'indexed':indexed,'live':live,'slots':slots,'payload_bits':payload,'regret_cells':regrets,
            'average_cells':averages,'policy_cells':policies,'live_record_bytes':bytes_live}


@dataclass(frozen=True)
class Certificate:
    epoch:int
    initial:int
    changed:int
    new_live:int
    pages:int
    rows:int
    aggregate:tuple
    identity:bytes
    authority:bytes
    generation:bytes
    predecessor:bytes
    transition:bytes

    def check(self):
        need(32<=self.epoch<=48 and self.initial in (0,1) and len(self.identity)==96 and
             0<self.pages<=page.PAGE_LOG_CAP and 0<self.rows<=page.ROW_LOG_CAP and
             all(type(x) is bytes and len(x)==32 for x in (self.authority,self.generation,self.predecessor,self.transition)) and
             all(x!=ZERO for x in (self.authority,self.generation,self.transition)),
             'root-trusted exact named certificate fields')
        need((self.initial==1 and self.epoch==32 and self.changed==self.new_live==0 and self.predecessor==ZERO) or
             (self.initial==0 and self.epoch>32 and self.predecessor!=ZERO and 1<=self.changed<=64 and 0<=self.new_live<=self.changed),
             'root-trusted exact certificate issuer transition shape')
        census(self.aggregate)
        need(self.aggregate[7]<=self.rows,'root-trusted live record census inside certified extent')

    def raw(self):
        self.check()
        raw=b'OPLMRC01'+v1.words((1,self.epoch,self.initial,self.changed,self.new_live,self.pages,self.rows,*self.aggregate))+self.identity+self.authority+self.generation+self.predecessor+self.transition
        need(len(raw)==CERT_BYTES,'root-trusted exact certificate wire extent')
        return raw

    @property
    def mark(self):return page.digest(self.raw(),CERT_DOMAIN)

    @classmethod
    def read(cls,raw,trust,g,authority_mark,expected_predecessor=None,expected_transition=None):
        need(len(raw)==CERT_BYTES and raw[:8]==b'OPLMRC01' and page.digest(raw,CERT_DOMAIN)==trust and
             v1.read_words(raw,8,1)==(1,),'root-trusted exact externally authenticated certificate')
        epoch,initial,changed,new_live,pages,rows,*agg=v1.read_words(raw,16,14)
        result=cls(epoch,initial,changed,new_live,pages,rows,tuple(agg),raw[128:224],raw[224:256],
                   raw[256:288],raw[288:320],raw[320:352])
        result.check()
        need(result.authority==authority_mark and result.identity==g.identity and result.generation==g.mark and
             (result.epoch,result.pages,result.rows,result.aggregate)==(g.epoch,g.pages,g.rows,g.root.agg) and result.raw()==raw,
             'root-trusted exact semantic authority, generation and root census binding')
        need((expected_predecessor is None or result.predecessor==expected_predecessor) and
             (expected_transition is None or result.transition==expected_transition),
             'root-trusted exact authorized predecessor and stage transition binding')
        return result


class ReadOnlyPages(page.Store):
    """The admission borrows a read-only buffer and copies only the requested page."""

    def __init__(self, fixture, raw):
        need(len(raw) <= page.PAGE_LOG_CAP, 'root-trusted bounded read-only backing')
        self.fixture = fixture
        # Keep a view of the producer's existing buffer. Extent and page access
        # are the only operations during admission.
        self.log = memoryview(raw).toreadonly()
        self.cache = OrderedDict()
        self.receipt = Counter()


def admit(fixture,page_bytes,row_bytes,gen_raw,gen_trust,certificate_raw,certificate_trust,authority_mark,identity,epoch,
          predecessor=None,transition=None):
    g=page.Generation.read(gen_raw,gen_trust,identity,epoch,len(row_bytes),len(page_bytes))
    cert=Certificate.read(certificate_raw,certificate_trust,g,authority_mark,predecessor,transition)
    store=ReadOnlyPages(fixture,page_bytes)
    store.open(g.root,g.pages,g.rows)
    # There is no full preceding descriptor scan, no row read and no
    # fabricated legacy receipt. The caller's trust in the issuer is
    # indispensable and the independent complete audit remains separate.
    need(store.receipt['page_reads']==1 and not store.receipt['record_reads'],
         'root-trusted one-root selective reopen receipt')
    return g,cert,census(g.root.agg),dict(store.receipt)


def independent_full_audit(fixture,g,pages,rows):
    entries,values,height,count=page.audit(page.Store(fixture,pages),g.root,rows,g.epoch,g.pages,g.rows)
    for key,e in entries.items():
        need(shape(fixture,e.desc[:5])==e.key and key==e.desc[:3],'root-trusted exact complete authorized key inventory')
        if e.desc[7]:
            offset,size=e.desc[5:7]
            need(strict_record(fixture,e,rows[offset:offset+size],g.epoch)==values[key],
                 'root-trusted exact complete independent numerical state')
    need(v1.add_agg([e.agg for e in entries.values()])==g.root.agg,'root-trusted exact independent additive census')
    return entries,values,height,count


def group_mark(epoch,keys,updates,segment):
    raw=b'OPLMST01'+v1.words((epoch,len(keys),len(updates),len(segment),*keys))+b''.join(e.raw() for e in updates)+segment
    return page.digest(raw,TRANSITION_DOMAIN)


def genesis_certificate(fixture,g,pages,rows,authority_mark,legacy_manifest):
    actual=independent_full_audit(fixture,g,pages,rows)
    mark=page.digest(b'OPLMGEN1'+legacy_manifest+g.raw()+
        page.digest(bytes(pages[:g.pages]),page.PAGE_DELTA_DOMAIN)+page.digest(bytes(rows[:g.rows]),page.ROW_DELTA_DOMAIN),
        TRANSITION_DOMAIN)
    return Certificate(g.epoch,1,0,0,g.pages,g.rows,g.root.agg,g.identity,authority_mark,g.mark,ZERO,mark),actual


def authorized_lookup(store,fixture,root,g,rows,expected_shape):
    key=shape(fixture,expected_shape)
    e,depth=page.lookup(store,root,key,g.pages,g.rows)
    if e is None:return None,None,depth
    need(e.desc[:5]==expected_shape,'root-trusted accessed descriptor equals authorized current History key and menu')
    value=store.record(e,rows,g.rows,g.epoch)
    if e.desc[7]:
        offset,size=e.desc[5:7]
        need(strict_record(fixture,e,rows[offset:offset+size],g.epoch)==value,
             'root-trusted accessed row exact durable numerical policy')
    return e,value,depth


def authorize_updates(fixture,g,next_epoch,updates,segment):
    need(updates and [e.key for e in updates]==sorted(set(e.key for e in updates)) and len(updates)<=64,
         'root-trusted exact authorized sorted upserts')
    live=[]
    for e in updates:
        need(shape(fixture,e.desc[:5])==e.key,'root-trusted every new descriptor whole-game authority')
        if e.desc[7]:live.append(e)
    at=0
    for e in sorted(live,key=lambda x:x.desc[5]):
        offset,size=e.desc[5:7]
        need(offset==g.rows+at and size<=len(segment)-at,'root-trusted exact authorized contiguous row delta')
        strict_record(fixture,e,segment[at:at+size],next_epoch);at+=size
    need(at==len(segment),'root-trusted complete authorized row append inventory')
    return len(live)


def old_reopen_work(g,source):
    # Old actual 16-epoch native continuation has a full exact scan and a
    # complete restored-shape walk. Report its independently validated
    # receipt and modeled work, not new timing or a relaxed resource cap.
    indexed,live,slots,_,_,_,_,live_bytes=g.root.agg
    batch=source['proof']['batch_receipt']
    need(tuple(batch[:2])==(g.rows,indexed) and tuple(batch[4:8])==(indexed,live,2048*live,indexed),
         'root-trusted actual original legacy full hash/census/shape receipt')
    need(source['sequential_proof']['sequential_physical_bytes']==g.rows and
         source['sequential_proof']['added_order_modeled_work']==8192+128*live,
         'root-trusted actual original sequential reopen byte/sort receipt')
    cmap=128+32*(ROW_LIMIT+1).bit_length()
    cold=512+16*g.rows+indexed*(512+cmap+128)+1024+live*(16*296+512+2048)+8192+128*live
    shape_work=128*indexed;role_work=4608*indexed;history_work=2048*indexed
    return {'actual_full_reopen_row_bytes':g.rows,'actual_hash_entries':indexed,'actual_validated_live_records':live,
            'actual_full_restored_history_shape_visits':indexed,'actual_restored_census_modeled_work':2048*live,
            'prior_live_record_bytes':live_bytes,'prior_slots':slots,'legacy_cold_initial_work':cold,
            'legacy_cold_shape_work':shape_work,'legacy_role_key_work':role_work,'legacy_history_key_work':history_work,
            'legacy_combined_initial_linear_modeled_work':cold+shape_work+role_work+history_work,
            'new_path_full_training_work_or_timing_claim':False}



def controls(fixture,authority_mark,frames,certs,pages,rows,case):
    old=frames[0];cert=certs[0];new=frames[1];next_cert=certs[1]
    refusals=[]
    def refuse(label,fn,match=None):
        try:fn()
        except ValueError as error:
            if match is not None:need(match in str(error),'root-trusted exact adverse reason '+label+': '+str(error))
            refusals.append({'label':label,'reason':str(error)})
        else:raise ValueError('root-trusted adverse case accepted '+label)
    def open_case(g,c,*,ct=None,gt=None,auth=None,pp=None,rr=None,previous=None,transition=None):
        return admit(fixture,pages if pp is None else pp,rows if rr is None else rr,g.raw(),g.mark if gt is None else gt,
                     c.raw(),c.mark if ct is None else ct,authority_mark if auth is None else auth,g.identity,g.epoch,
                     previous,transition)
    refuse('wrong-external-certificate',lambda:open_case(old,cert,ct=ZERO),'externally authenticated certificate')
    refuse('wrong-semantic-authority',lambda:open_case(old,cert,auth=bytes([0xff])*32),'semantic authority, generation and root census')
    refuse('wrong-external-generation',lambda:open_case(old,cert,gt=ZERO),'externally authenticated generation')
    refuse('certificate-from-other-epoch',lambda:open_case(new,cert),'semantic authority, generation and root census')
    agg=list(cert.aggregate);agg[0]+=1
    forged=replace(cert,aggregate=tuple(agg))
    refuse('reauthenticated-wrong-root-census',lambda:open_case(old,forged),'semantic authority, generation and root census')
    forged=replace(next_cert,predecessor=bytes([0xff])*32)
    refuse('reauthenticated-wrong-previous-authorized-certificate',
           lambda:open_case(new,forged,previous=cert.mark),'authorized predecessor and stage transition binding')
    forged=replace(next_cert,transition=bytes([0xff])*32)
    refuse('reauthenticated-wrong-stage-transition',
           lambda:open_case(new,forged,transition=next_cert.transition),'authorized predecessor and stage transition binding')
    altered=replace(cert,identity=bytes(96))
    refuse('reauthenticated-wrong-game-profile-seed-certificate',
           lambda:open_case(old,altered),'semantic authority, generation and root census binding')
    entries,_,_,_=independent_full_audit(fixture,old,pages,rows)
    e=next(iter(entries.values()));d=e.desc[:5]
    bad=(*d[:3],(d[3]+1)%388,d[4])
    refuse('wrong-scalar-valid-History-source',lambda:shape(fixture,bad),'whole-game History source/action identity')
    bad=(*d[:4],2 if d[4]!=2 else 3)
    refuse('wrong-scalar-valid-action-menu',lambda:shape(fixture,bad),'whole-game History source/action identity')
    bad=(1-d[0],*d[1:])
    refuse('wrong-global-seat-for-visible-history',lambda:shape(fixture,bad))
    pre=next(e for e in entries.values() if ((e.desc[2]>>30)&7)==0)
    d=pre.desc[:5];bad=(*d[:2],d[2]|(3<<30)|1|(2<<6)|(3<<12),*d[3:])
    refuse('wrong-visible-street-for-History-occurrence',lambda:shape(fixture,bad))
    # A reauthenticated local shape with a valid scalar range must not
    # become an authorized successor just by being packed into a leaf.
    changed=case['groups'][0][2][0]
    invalid=v1.Entry.from_row((*changed.desc[:3],(changed.desc[3]+1)%388,changed.desc[4],0,0,0),None,33,fixture)
    refuse('unauthorized-rehashed-successor-descriptor',
           lambda:authorize_updates(fixture,old,33,(invalid,),b''),'whole-game History source/action identity')
    groups=case['groups'][0]
    live=None
    for x in groups[2]:
        if not x.desc[7]:continue
        av=v1.decode(groups[3][x.desc[5]-old.rows:x.desc[5]-old.rows+x.desc[6]],33,fixture)[2]
        if any(av) and sum(av)<33*Q:live=x;break
    need(live is not None,'root-trusted actual valid fractional-average adverse witness')
    at=live.desc[5]-old.rows
    _,regrets,averages,units=v1.decode(groups[3][at:at+live.desc[6]],33,fixture)
    altered=list(averages);altered[0]+=1
    raw=v1.encode((live.desc[:5],regrets,tuple(altered),units),33,fixture)
    entry=v1.Entry.from_row(live.desc,raw,33,fixture)
    refuse('unauthorized-rehashed-nonintegral-average-mass',
           lambda:strict_record(fixture,entry,raw,33),'exact durable average mass and Q52 policy')
    # Root-only selection intentionally does not prove that every offpath
    # byte remains readable after a trusted publisher issued the root.
    root=page.Store(fixture,pages).open(old.root,old.pages,old.rows)
    need(not root.leaf,'root-trusted actual nontrivial prior scope witness')
    child=root.items[0];bad_pages=bytearray(pages);bad_pages[child.offset+child.size-1]^=1
    admitted=open_case(old,cert,pp=bad_pages)
    need(admitted[2]==census(old.root.agg) and admitted[3]['page_reads']==1,
         'root-trusted deliberate offpath corruption selective scope')
    refuse('independent-full-audit-refuses-unread-corrupt-child',
           lambda:independent_full_audit(fixture,old,bad_pages,rows),'exact bytes at authenticated physical address')
    live=next(e for e in entries.values() if e.desc[7])
    bad_rows=bytearray(rows);bad_rows[live.desc[5]]^=1
    refuse('accessed-live-record-corruption',
           lambda:authorized_lookup(page.Store(fixture,pages),fixture,old.root,old,bad_rows,live.desc[:5]),
           'authenticated live record')
    return {'refusals':refusals,'offpath_root_only_scope_success':True,
            'counterfeit_self_hashed_issuer_authority_admitted':False,
            'external_trust_is_indispensable':True}


def case_study(case,source,fixture,emit=None):
    items=case['parent_items'];identity=case['identity']
    semantic,authority_mark=authority(fixture,identity)
    old=page.Generation.read(case['prior']['generation32.bin'],case['trust'],identity,32,
                            len(case['prior']['rows32.bin']),len(case['prior']['pages32.bin']))
    store=page.Store(fixture,case['prior']['pages32.bin']);backing=bytearray(case['prior']['rows32.bin'])
    cert,full=genesis_certificate(fixture,old,store.log,backing,authority_mark,source['before']['manifest32.bin'])
    entries,values,_,_=full
    need(entries==case['initial_entries'] and values==case['initial_values'] and
         entries==v1.manifest(source['before']['manifest32.bin'],32,source['before']['rows.bin'],fixture),
         'root-trusted actual complete initial old native descriptor and numeric parity')
    entries=dict(entries);values=dict(values)
    legacy=old_reopen_work(old,source)
    frames=[old];certs=[cert];store.open(old.root,old.pages,old.rows)
    plan=case['plan'];cursor=0;changes=0;records=0;accessed=0;admissions=[];epoch_proofs=[]
    for epoch,keys,updates,segment in case['groups']:
        g=frames[-1];c=certs[-1]
        initial=admit(fixture,store.log,backing,g.raw(),g.mark,c.raw(),c.mark,authority_mark,identity,g.epoch,
                      ZERO if g.epoch==32 else certs[-2].mark,c.transition)
        need(initial[2]==census(g.root.agg),'root-trusted exact prior root-only mapped census')
        admissions.append({'epoch':g.epoch,'page_bytes':initial[3]['page_read_bytes'],
                           'generation_bytes':page.FRAME_BYTES,'certificate_bytes':CERT_BYTES,
                           'full_prior_descriptor_visits':0,'full_prior_record_reads':0,
                           'root_census':initial[2]})
        shapes={e.key:e.desc[:5] for e in updates}
        need(set(keys)==set(shapes) and len(keys)==len(shapes),'root-trusted actual Stage query and upsert identity census')
        authorized=[]
        for key in keys:
            e,value,depth=authorized_lookup(store,fixture,g.root,g,backing,shapes[key])
            row=plan[cursor]
            need(row['generation']==g.epoch and row['key']==key and
                 row['entry_wire']==(None if e is None else e.raw().hex()) and
                 value==values.get(shapes[key][:3]),
                 'root-trusted exact already observed authorized lookup')
            authorized.append({'shape':shapes[key],'key':key,'prior_record_present':value is not None,'depth':depth})
            cursor+=1;accessed+=int(value is not None)
        n=authorize_updates(fixture,g,epoch,updates,segment)
        old_pages=bytes(store.log);old_rows=bytes(backing)
        backing.extend(segment)
        for e in updates:
            key=e.desc[:3];entries[key]=e
            if e.desc[7]:
                offset,size=e.desc[5:7];values[key]=strict_record(fixture,e,backing[offset:offset+size],epoch)
            else:values.pop(key,None)
        root=page.update(store,g.root,updates,g.pages,g.rows,len(backing))
        next_g=page.frame(epoch,identity,root,backing,store.log,g)
        need(next_g.raw()==items[f'generation{epoch}.bin'] and store.log[:len(old_pages)]==old_pages and
             backing[:len(old_rows)]==old_rows,'root-trusted exact inductive immutable authorized generation')
        transition=group_mark(epoch,keys,updates,segment)
        next_cert=Certificate(epoch,0,len(updates),n,next_g.pages,next_g.rows,root.agg,identity,
                              authority_mark,next_g.mark,c.mark,transition)
        # Issuance above checks only touched previously trusted and new rows;
        # full audit below is independent proof, not an admission cost.
        verified,decoded,_,_=independent_full_audit(fixture,next_g,store.log,backing)
        need(verified==entries and decoded==values and census(root.agg)==census(next_cert.aggregate),
             'root-trusted full independent successor authority and numeric invariant')
        frames.append(next_g);certs.append(next_cert);changes+=len(updates);records+=n
        epoch_proofs.append({'epoch':epoch,'certificate_digest':next_cert.mark.hex(),
                             'generation_digest':next_g.mark.hex(),'previous_certificate_digest':c.mark.hex(),
                             'stage_transition_digest':transition.hex(),'authorized_queries':authorized,
                             'authorized_upserts':len(updates),'authorized_new_live_records':n})
    g=frames[-1];c=certs[-1]
    final=admit(fixture,store.log,backing,g.raw(),g.mark,c.raw(),c.mark,authority_mark,identity,g.epoch,certs[-2].mark,c.transition)
    admissions.append({'epoch':g.epoch,'page_bytes':final[3]['page_read_bytes'],'generation_bytes':page.FRAME_BYTES,
                       'certificate_bytes':CERT_BYTES,'full_prior_descriptor_visits':0,'full_prior_record_reads':0,
                       'root_census':final[2]})
    need(cursor==len(plan) and bytes(store.log)==items['pages48.bin'] and bytes(backing)==items['rows48.bin'],
         'root-trusted exact actual final packed and numerical state')
    page.check_chain(frames,backing,store.log,identity)
    for i,(g,c) in enumerate(zip(frames,certs)):
        expected=ZERO if i==0 else certs[i-1].mark
        need(Certificate.read(c.raw(),c.mark,g,authority_mark,expected,c.transition)==c,
             'root-trusted exact complete authorized certificate chain')
    prior=independent_full_audit(fixture,frames[0],store.log,backing)
    need(prior==full,'root-trusted original audited predecessor immutable')
    artifacts={'authority.json':semantic,'admission-plan.json':wire(epoch_proofs)}
    artifacts.update({f'certificate{c.epoch}.bin':c.raw() for c in certs})
    if emit is not None:emit(artifacts)
    return {'seed':case['seed'],'semantic_authority_digest':authority_mark.hex(),'authority_description_bytes':len(semantic),
            'prior_legacy_receipt_and_work':legacy,'actual_authorized_stage_queries':cursor,
            'actual_authorized_upserts':changes,'actual_verified_accessed_live_records':accessed,
            'actual_authorized_new_live_records':records,'initial_full_audit':True,'independent_successor_full_audits':16,
            'root_only_admissions':admissions,'epoch_proofs':epoch_proofs,
            'final_certificate_digest':certs[-1].mark.hex(),'explicit_adverse_controls':controls(
                fixture,authority_mark,frames,certs,store.log,backing,case),
            'artifacts':[{'name':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest()} for name,raw in sorted(artifacts.items())]}


def report(emit=None):
    cases,pin,fixture=native.pinned();source,_=v1.pinned()
    results=[case_study(cases[i],source[i],fixture,None if emit is None else lambda items,i=i:emit(i,items)) for i in cases]
    need(len({r['semantic_authority_digest'] for r in results})==1 and
         sum(r['actual_authorized_stage_queries'] for r in results)==940 and
         sum(r['actual_authorized_upserts'] for r in results)==940,
         'root-trusted three actual complete matched authority trajectories')
    return {'status':'prospective-exact-root-trusted-whole-game-admission-contract','native_calls':0,
            'parent_packed_page_report_sha256':pin,'certificate_bytes':CERT_BYTES,'existing_index_limit':ROW_LIMIT,
            'existing_slot_limit':SLOT_LIMIT,'requires_externally_trusted_audited_issuer':True,
            'complete_independent_prior_and_successor_audits':True,
            'legacy_full_prior_scan_contract_retained':True,'native_training_admission_verified':False,
            'new_native_training_work_or_timing_verified':False,'automatic_trust_discovery_verified':False,
            'structural_old_linear_key_work_forecast':[{'indexed_rows':n,'role_and_history_and_cold_shape_linear_work':n*(4608+2048+128),
                'full_materialization_or_training_admitted':False} for n in (1600,850866,686363758366)],
            'seeds':results}
