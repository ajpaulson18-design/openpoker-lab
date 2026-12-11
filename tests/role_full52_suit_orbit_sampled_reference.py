"""Prospective suit-orbit sampled training reference for the uniform full52 game.

The literal arithmetic, original physical ticket stream and sampled worlds
are retained. Only the independently transported policy row identity is
quotiented. This is an experimental tied-policy trajectory, not parity
with independently updated physical rows or a native training result.
"""
from hashlib import sha256
from itertools import permutations
from types import FunctionType,SimpleNamespace,MappingProxyType
from math import comb,prod
import json

from scripts import joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper
from scripts import replay_role_full52_uniform_native as prior
from tests.full_deck_public_chance_reference import card_name
from tests.role_full52_uniform_sampled_reference import (Trace1326,Fixture1326,DECK,HOLDING_ROWS,
    HOLDING_INDEX,SEEDS,EPOCHS,expected_training)
from tests.role_checkpoint_continuous_reference import take_world,stage
from tests.role_proof9_budget32_wire_reference import state_image
from tests.role_proof9_cold_training_reference import world_shapes
from tests.role_full52_uniform_forecast_reference import forecast
from tests.virtual_role_walk_wire_reference import Reader
from tests.virtual_role_walk_reference import need
from scripts.preflop_validation import independent_rank
from tests.opponent_role_epoch_reference import uniform
from tests import role_full52_suit_orbit_geometry_reference as geometry

SUITS=tuple(permutations(range(4)))
CARD_IDS={card_name(c):c for c in DECK}


def canonical_visible(hand,prefix):
    """One common suit permutation; own cards and flop are unordered sets."""
    need(len(hand)==2 and tuple(sorted(hand))==tuple(hand) and len(prefix) in (0,3,4,5)
         and len(set((*hand,*prefix)))==len(hand)+len(prefix)
         and set((*hand,*prefix))<=set(DECK) and tuple(sorted(prefix[:3]))==tuple(prefix[:3]),
         'orbit exact visible physical support')
    result=None
    for sigma in SUITS:
        def card(c):return 4*(c//4)+sigma[c%4]
        transformed=(tuple(sorted(map(card,hand))),
                     tuple(sorted(map(card,prefix[:3])))+tuple(map(card,prefix[3:])))
        if result is None or transformed<result:result=transformed
    return result


def packed_key(actor,holding,ordinal):
    occurrence,length=ordinal>>33,(ordinal>>30)&7
    need(actor in (0,1) and 0<=holding<len(HOLDING_ROWS) and occurrence<1105
         and length in (0,3,4,5) and ordinal&(((1<<30)-1)^((1<<(6*length))-1))==0,
         'orbit physical packed key shape')
    board=tuple((ordinal>>(6*i))&63 for i in range(length))
    hand,visible=canonical_visible(HOLDING_ROWS[holding],board)
    need((hand,visible)==geometry.canonical_visible(HOLDING_ROWS[holding],board),
         'orbit independent canonicalizers agree')
    return (actor,HOLDING_INDEX[hand],(occurrence<<33)|(length<<30)|sum(c<<(6*i) for i,c in enumerate(visible)))


class FixtureOrbit(Fixture1326):
    def compact_key(self,ordinal,actor,holding):
        _,source,actions=super().compact_key(ordinal,actor,holding)
        key=actor,holding,ordinal
        need(packed_key(*key)==key,'orbit canonical retained row representative')
        return key,source,actions


class FrozenLift:
    def __init__(self,owner,frozen):
        self.owner=owner;self.frozen=frozen

    def get(self,physical,default):
        canonical=self.owner.map_physical(physical)[1]
        return self.frozen.get(canonical,default)


class TraceOrbit(Trace1326):
    def __init__(self,seed,fixture):
        super().__init__(seed,fixture)
        self.physical_to_orbit={}
        self.lookup_calls=0
        self.carrier_evaluations=0
        self.peak_carrier_cache_entries=0
        self.epoch_maps=[]
        self.raw_epochs=[]

    def sample(self,epoch):
        world=super().sample(epoch)
        self._visible_key_cache={}
        self._carrier_cache={}
        self.epoch_maps.append({})
        return world

    def step_wire(self,epoch):
        raw,summary=super().step_wire(epoch)
        self.raw_epochs.append(raw)
        return raw,summary

    def map_physical(self,key):
        if key in self._visible_key_cache:return self._visible_key_cache[key]
        actor,holding,history=key
        path=0;visible=()
        for token in history:
            node=self.nodes[self.paths[path]]
            if node.phase=='reveal':
                n=node.state.board_length
                prefix_label={3:'flop@',4:'turn@',5:'river@'}[n]
                need(token.startswith(prefix_label),'orbit exact visible reveal token')
                cards=token[len(prefix_label):]
                need(len(cards)==2*(3 if n==3 else 1),'orbit reveal token length')
                drawn=tuple(CARD_IDS[cards[i:i+2]] for i in range(0,len(cards),2))
                visible=(*visible,*drawn)
                need(len(visible)==n,'orbit reveal chronology')
                path=self.children[path,0]
            else:
                need(node.phase=='decision','orbit exact betting action history')
                matches=[a for a,edge in enumerate(node.edges) if edge.token==token]
                need(len(matches)==1,'orbit exact action token')
                path=self.children[path,matches[0]]
        node=self.nodes[self.paths[path]]
        need(node.phase=='decision' and node.street==len(visible) and node.state.player==actor
             and holding==self.latest_world.holding_indices[actor]
             and visible==self.latest_world.board[:len(visible)],
             'orbit actual physical observation certificate')
        ordinal=(path<<33)|(len(visible)<<30)|sum(c<<(6*i) for i,c in enumerate(visible))
        physical=(actor,holding,ordinal)
        # The suit-canonical carrier depends on only this actual seat's
        # own holding and current visible prefix, not the betting occurrence.
        # At most eight distinct carriers exist in one sampled world.
        carrier_key=(actor,holding,visible)
        if carrier_key not in self._carrier_cache:
            hand,board=canonical_visible(HOLDING_ROWS[holding],visible)
            need((hand,board)==geometry.canonical_visible(HOLDING_ROWS[holding],visible),
                 'orbit independent cached carrier identity')
            self._carrier_cache[carrier_key]=(HOLDING_INDEX[hand],sum(c<<(6*i) for i,c in enumerate(board)))
            self.carrier_evaluations+=1
            self.peak_carrier_cache_entries=max(self.peak_carrier_cache_entries,len(self._carrier_cache))
            need(len(self._carrier_cache)<=8,'orbit current physical world carrier cache bound')
        ch,board_bits=self._carrier_cache[carrier_key]
        canonical=(actor,ch,(path<<33)|(len(visible)<<30)|board_bits)
        prior=self.physical_to_orbit.setdefault(physical,canonical)
        need(prior==canonical,'orbit same physical history has one representative')
        self.epoch_maps[-1][physical]=canonical
        self.lookup_calls+=1
        self._visible_key_cache[key]=(physical,canonical)
        return physical,canonical

    def transcript(self,world,target,epoch,frozen):
        # The underlying independent literal Fraction walk reads only its
        # physical history keys. Lift the orbit policy to those observations.
        # Capture actual physical metadata before adapting the storage key.
        saved_transport=self.transport
        self.transport={}
        try:
            physical=super().transcript(world,target,epoch,FrozenLift(self,frozen))
            observed_transport=self.transport
        finally:
            self.transport=saved_transport
        observed={}
        key_map={}
        public_map={}
        for key,(meta,units) in physical['observed'].items():
            public,canonical=self.map_physical(key)
            need(meta[:3]==public and observed_transport[public]==(key,meta[3],meta[4])
                 and canonical not in observed,'orbit actual physical and quotient row transport')
            # No second distinct physical member of the same orbit can
            # occur at one literal occurrence within this sampled world.
            signature=(canonical,meta[3],meta[4])
            need(self.transport.setdefault(canonical,signature)==signature,'orbit stable quotient descriptor')
            observed[canonical]=((*canonical,meta[3],meta[4]),units)
            key_map[key]=canonical
            public_map[public]=canonical
        new=dict(physical)
        new['observed']=observed
        for family in ('regrets','averages'):
            new[family]={key_map[k]:v for k,v in physical[family].items()}
            need(len(new[family])==len(physical[family]),'orbit no within-world physical update lost')
        choices=[]
        for target,actor,holding,ordinal,source,action,ticket,unit in physical['choices']:
            canonical=public_map[(actor,holding,ordinal)]
            choices.append((target,*canonical,source,action,ticket,unit))
        new['choices']=choices
        self.latest_samples[-1]=new
        return new


def digest(raw):return sha256(raw).hexdigest()


def coalescence(keys):
    by_street={}
    for key in keys:
        visible=(key[2]>>30)&7
        bucket=by_street.setdefault(visible,[set(),set()])
        bucket[0].add(key);bucket[1].add(packed_key(*key))
    return {str(street):{'physical':len(physical),'orbit':len(canonical),
                        'coalesced':len(physical)-len(canonical)}
            for street,(physical,canonical) in sorted(by_street.items())}


def original():
    _,packet,pins=archive.load(prior.PACKET,helper,pin=prior.PIN,version=prior.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_uniform_native1.py.txt')
    files=packet['observations']
    raw=files['normal/result.json']
    need(raw==files['optimized/result.json'] and digest(raw)==prior.REPORT,'orbit exact prior actual full-range parent')
    return files,helper.decode(raw)


def closed_fixed(permutation,rank_count,length,pairs=False):
    """Independent closed cycle-multiplicity count, separate from the DP."""
    # Count fixed points, transpositions and 3-cycles by direct suit cycles.
    f=sum(permutation[s]==s for s in range(4))*rank_count
    twos=sum(permutation[s]!=s and permutation[permutation[s]]==s for s in range(4))*rank_count//2
    threes=sum(permutation[s]!=s and permutation[permutation[s]]!=s and
               permutation[permutation[permutation[s]]]==s for s in range(4))*rank_count//3
    def choose(n,k):return comb(n,k) if 0<=k<=n else 0
    total=0
    for own in ((2,0,0),(0,1,0)):
        first=prod(choose(n,k) for n,k in zip((f,twos,threes),own))
        if not first:continue
        remain=tuple(n-k for n,k in zip((f,twos,threes),own))
        if not pairs and length==0:
            total+=first
            continue
        second_groups=((2,0,0),(0,1,0)) if pairs else ((3,0,0),(1,1,0),(0,0,1))
        for second in second_groups:
            next_ways=prod(choose(n,k) for n,k in zip(remain,second))
            if not next_ways:continue
            tail=0 if pairs else length-3
            left=remain[0]-second[0]
            if left>=tail:total+=first*next_ways*prod(left-a for a in range(tail))
    return total


def geometry_checks():
    result=geometry.report()
    for length in (0,3,4,5):
        expected=[closed_fixed(sigma,13,length) for sigma in SUITS]
        need(result['full52_carriers'][str(length)]['fixed_counts_by_permutation']==expected,
             'orbit independent closed versus DP full52 fixed counts')
    pairs=[closed_fixed(sigma,13,0,True) for sigma in SUITS]
    need(pairs==result['validation']['full_pair_fixed_counts_by_permutation'],
         'orbit independent full52 ordered private-pair fixed counts')
    h=(0,4);a=(8,12,16);b=(9,13,17)
    # Independent per-street or independent holding/board suit transforms
    # would lose the relation between own suit and the public suit.
    need(canonical_visible(h,a)!=canonical_visible(h,b) and
         min(tuple(sorted(4*(c//4)+sigma[c%4] for c in a)) for sigma in SUITS)==
         min(tuple(sorted(4*(c//4)+sigma[c%4] for c in b)) for sigma in SUITS),
         'orbit independent component canonicalization counterexample')
    physical_rows=15_875_591_230_356
    physical_slots=36_989_542_282_290
    need(result['occurrence_lifted_orbit_rows']==686_363_758_366 and
         result['occurrence_lifted_action_slots']==1_599_246_365_847,
         'orbit full range exact reduced carrier census')
    return {**result,'independent_closed_fixed_counts':True,
            'independent_component_canonicalization_counterexample':{'holding':h,'flops':(a,b)},
            'physical_information_rows':physical_rows,'physical_action_slots':physical_slots,
            'row_geometry_ratio':physical_rows/result['occurrence_lifted_orbit_rows'],
            'slot_geometry_ratio':physical_slots/result['occurrence_lifted_action_slots']}


def invariant_transcript_control(seed,fixture,epoch_row,frozen):
    """Same frozen orbit policy, every globally suit-renamed physical world."""
    physical_hands=tuple(HOLDING_ROWS[h] for h in epoch_row['holding_indices'])
    original_board=tuple(epoch_row['board'])
    original_sign=epoch_row['showdown_sign']
    baseline=None;nonuniform=0
    for sigma in SUITS:
        def transform(c):return 4*(c//4)+sigma[c%4]
        hands=tuple(tuple(sorted(map(transform,hand))) for hand in physical_hands)
        board=tuple(sorted(map(transform,original_board[:3])))+tuple(map(transform,original_board[3:]))
        ranks=[independent_rank(tuple(card_name(c) for c in (*hand,*board))) for hand in hands]
        sign=(ranks[0]>ranks[1])-(ranks[0]<ranks[1])
        need(sign==original_sign and len(set((*hands[0],*hands[1],*board)))==9,
             'orbit physical suit transform preserves payoff and blockers')
        world=SimpleNamespace(holding_indices=tuple(HOLDING_INDEX[h] for h in hands),holdings=hands,
                              board=board,showdown_sign=sign)
        probe=TraceOrbit(seed,fixture)
        probe.latest_world=world;probe.latest_samples=[];probe._visible_key_cache={};probe._carrier_cache={};probe.epoch_maps=[{}]
        actual=tuple(probe.transcript(world,t,0,MappingProxyType(frozen)) for t in (0,1))
        for sample in actual:
            nonuniform += sum(u!=uniform(meta[4]) for meta,u in sample['observed'].values())
        if baseline is None:baseline=actual,probe.seed_blocks,probe.seed_action_words
        else:need((actual,probe.seed_blocks,probe.seed_action_words)==baseline,
                  'orbit exact frozen-path update under every suit rename')
        # Every previous public prefix of a canonical representative must
        # map to the same preceding quotient observation.
        for physical,canonical in probe.physical_to_orbit.items():
            actor,h,ordinal=physical;_,ch,cordinal=canonical
            length=(ordinal>>30)&7
            prefix=tuple((ordinal>>(6*i))&63 for i in range(length))
            cprefix=tuple((cordinal>>(6*i))&63 for i in range(length))
            need(ordinal>>33==cordinal>>33,'orbit literal betting occurrence unchanged')
            for n in (0,3,4,5):
                if n<=length:
                    need(canonical_visible(HOLDING_ROWS[h],prefix[:n])==
                         canonical_visible(HOLDING_ROWS[ch],cprefix[:n]),
                         'orbit predecessor observation recall')
    return {'globally_permuted_worlds':len(SUITS),'exact_two_traversal_transcripts':2*len(SUITS),
            'observed_nonuniform_frozen_rows':nonuniform,'physical_rank_and_blocker_invariant':True,
            'preceding_visible_observation_invariant':True}


def report():
    files,historical=original()
    fixture=FixtureOrbit()
    rows=[]
    for index,seed in enumerate(SEEDS):
        captured=[]
        def make(seed,fixture):
            trace=TraceOrbit(seed,fixture);captured.append(trace);return trace
        oracle=FunctionType(expected_training.__code__,{**expected_training.__globals__,'Trace1326':make})
        quotient,quotient_policy=oracle(seed,fixture)
        trace=captured[0]
        published=historical['training'][index]
        prior_epochs=published['reference']['epochs']
        need(all(tuple(row[k] for k in ('private_ticket','board_rank','holding_indices','board','showdown_sign'))==
                 tuple(parent[k] for k in ('private_ticket','board_rank','holding_indices','board','showdown_sign'))
                 for row,parent in zip(quotient['epochs'],prior_epochs)),
             'orbit exact same physical sampled chance sequence')
        raw=files[f'normal/seed{index}/stdout.bin']
        need(raw==files[f'optimized/seed{index}/stdout.bin'] and digest(raw)==published['native_sha256'],
             'orbit actual physical saved native sample parent')
        reader=Reader(raw,forecast()['output_disk_bytes'])
        reader.magic(b'OPLR9E13');reader.words(20);reader.take(32)
        physical_keys=set();first_raw=None
        for epoch in range(1,EPOCHS+1):
            world=take_world(reader,epoch)
            if epoch==1:first_raw=world
            physical_keys.update(shape[:3] for shape in world_shapes(world))
        state,checkpoint=state_image(reader)
        need(digest(checkpoint)==published['canonical_state_sha256'],'orbit actual original saved rows')
        # Before the first update both physical and orbit owners are
        # uniform. Verify exact integer Stage parity after a pure rekey.
        old_seen,old_owned,new_seen,new_owned={}, {}, {}, {}
        stage(first_raw,old_seen,old_owned)
        stage(trace.raw_epochs[0],new_seen,new_owned)
        rekey={}
        for key,(desc,r,a,units) in old_owned.items():
            canonical=packed_key(*key)
            need(canonical not in rekey,'orbit one-sample distinct physical rows')
            rekey[canonical]=((*canonical,desc[3],desc[4]),r,a,units)
        need(new_owned==rekey,'orbit first exact integer Stage pure rekey parity')
        need(trace.lookup_calls==quotient['totals']['rows'] and 0<trace.carrier_evaluations<=8*EPOCHS
             and trace.carrier_evaluations<trace.lookup_calls,'orbit counted bounded cached physical carriers')
        control=invariant_transcript_control(seed,fixture,quotient['epochs'][0],trace.policy.copy())
        # A tied-policy trajectory may visit different betting paths after
        # its first repeated orbit row. Report both the fixed physical
        # trace coalescence and the actual prospective quotient updates.
        rows.append({'seed_index':index,'physical_trace_visited':coalescence(physical_keys),
                     'physical_trace_final':coalescence(state.keys()),
                     'physical_native_final_rows':published['final_rows'],
                     'physical_native_final_slots':published['final_slots'],
                     'prospective_orbit_trajectory':quotient,
                     'quotient_observed_physical_keys':len(trace.physical_to_orbit),
                     'quotient_observed_canonical_keys':len(set(trace.physical_to_orbit.values())),
                     'quotient_trace_coalescence':coalescence(trace.physical_to_orbit.keys()),
                     'quotient_policy_sha256':digest(quotient_policy),
                     'physical_to_orbit_sha256':digest(json.dumps([[list(k),list(v)] for k,v in sorted(trace.physical_to_orbit.items())],
                                                               separators=(',',':')).encode()),
                      'all_original_chance_tickets_identical':True,
                      'first_stage_pure_rekey_parity':True,'observation_key_lookups':trace.lookup_calls,
                     'canonical_carrier_evaluations':trace.carrier_evaluations,
                     'peak_carrier_cache_entries':trace.peak_carrier_cache_entries,
                     'naive_per_observation_suit_images':24*trace.lookup_calls,
                     'cached_suit_images_evaluated':24*trace.carrier_evaluations,
                     'invariance_control':control})
    need(sum(row['invariance_control']['observed_nonuniform_frozen_rows'] for row in rows)>0,
         'orbit nonuniform frozen policy actually exercised')
    return {'status':'prospective-independent-full52-suit-tied-sampled-trajectories', 'geometry':geometry_checks(),
            'parent_packet':list(prior.PIN),'physical_address_domain':6,'seeds':rows,
            'native_calls':0,'native_quotient_admitted':False,'quality_evaluated':False,
            'full_nlhe_quality_claim':False,
            'scope':'Uniform full52 suit-invariant domain only; quotient policy rows share sampled increments, physical chance unchanged.'}


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
