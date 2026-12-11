"""Prospective bounded control variates for the exact visible-role sampled walk.

No policy row identity, chance law, action sampler, or training state is changed
by this fixed-policy moment study. Baselines use the already sampled world's
terminal sign only inside the value estimator, never as a strategy observation.
"""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
import struct

from tests.role_full52_coupled_response_reference import pinned,load_rows,PublicTree,FixtureOrbit
from tests.role_full52_suit_orbit_sampled_reference import canonical_visible,HOLDING_ROWS,HOLDING_INDEX
from tests.role_full52_suit_orbit_geometry_reference import canonical_visible as independent_visible
from tests.role_checkpoint_continuous_reference import take_world
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.virtual_role_walk_reference import Q,D,need
from tests.virtual_role_walk_wire_reference import Reader

PRECISION=24
SCALES=(F(1),F(1,2),F(1,4),F(1,8),F(0))
REGRET_BITS=365
ROOT_RATIO_MAX=F(4,5)
REGRET_RATIO_MAX=F(9,10)
N=1105


def exact_json(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def fraction_list(values):
    return [str(x) for x in values]


def dyadic_bits(x):
    den=x.denominator
    need(den>0 and den&(den-1)==0,'control variate dyadic value')
    return den.bit_length()-1


def quantize(x,bits):
    return F(round(x*(1<<bits)),1<<bits)


class Geometry:
    def __init__(self):
        need(D==1<<REGRET_BITS,"control variate original fixed exact regret scale")
        self.tree=PublicTree()
        self.nodes=[self.tree.nodes[source] for source in self.tree.paths]
        self.children=self.tree.children
        self.actors=[node.state.player if node.phase=='decision' else None for node in self.nodes]
        self.caps=[]
        for target in (0,1):
            prefix=[None]*N
            prefix[0]=0
            for i,k in enumerate(prefix):
                need(k is not None and 0<=k<=7,'control variate complete target prefix degree')
                for child in self.children[i]:
                    need(prefix[child] is None,'control variate complete literal parent uniqueness')
                    prefix[child]=k+int(self.actors[i]==target)
            self.caps.append([REGRET_BITS-52*k for k in prefix])
            need(min(self.caps[-1])>=1,'control variate unchanged exact D365 exponent')
        self.leaves=[0]*N
        for i in range(N-1,-1,-1):
            self.leaves[i]=sum(self.leaves[c] for c in self.children[i]) if self.children[i] else 1
        self.tables={}
        for sign in (-1,0,1):
            for target in (0,1):
                self.tables[sign,target]=self.baselines(sign,target)

    def baselines(self,sign,target):
        values=[None]*N
        envelopes=[None]*N
        proposals={}
        for i in range(N-1,-1,-1):
            children=self.children[i]
            node=self.nodes[i]
            cap=self.caps[target][i]
            if node.phase in ('fold','showdown'):
                stake,fold=self.tree.payout[self.tree.paths[i]]
                value=stake*(sign if fold is None else fold)*(1 if target==0 else -1)
                values[i]=value
                envelopes[i]=(value,value)
                need(abs(value)<=8 and dyadic_bits(value)<=cap,'control variate exact terminal envelope and width')
            elif node.phase=='reveal':
                need(len(children)==1,'control variate ordered public reveal')
                values[i]=values[children[0]]
                envelopes[i]=envelopes[children[0]]
            else:
                need(node.phase=='decision','control variate exact betting decision')
                width=len(children)
                units=uniform(width)
                values[i]=sum(F(u,Q)*values[c] for u,c in zip(units,children))
                envelopes[i]=(min(envelopes[c][0] for c in children),max(envelopes[c][1] for c in children))
                if self.actors[i]!=target:
                    if cap<52:
                        proposals[i]=((F(0),tuple(F(0) for _ in children)),)
                    else:
                        bits=min(PRECISION,cap-52)
                        proposals[i]=tuple((scale,tuple(quantize(values[c]*scale,bits) for c in children))
                                           for scale in SCALES)
                        need(all(dyadic_bits(b)<=bits and abs(b)<=8 for _,row in proposals[i] for b in row),
                             'control variate dyadic proposal precision')
        return values,envelopes,proposals


def choose(units,children,parent,envelopes,proposals,cap):
    """Pick the first predeclared dyadic proposal preserving every supported child envelope."""
    probs=tuple(F(u,Q) for u in units)
    for count,(scale,row) in enumerate(proposals,1):
        mean=sum(p*b for p,b in zip(probs,row))
        shifts=tuple(mean-b for b in row)
        need(sum(p*s for p,s in zip(probs,shifts))==0,'control variate zero conditional correction')
        direct=all(not p or parent[0]<=envelopes[c][0]+s<=envelopes[c][1]+s<=parent[1]
                   for p,c,s in zip(probs,children,shifts))
        lower=max(b+parent[0]-envelopes[c][0] for p,b,c in zip(probs,row,children) if p)
        upper=min(b+parent[1]-envelopes[c][1] for p,b,c in zip(probs,row,children) if p)
        # Equivalent support-mask-specific interval on the weighted baseline
        # mean. A native implementation can precompute these endpoints.
        need(direct==(lower<=mean<=upper),'control variate independent support interval feasibility')
        if direct:
            need(all(dyadic_bits(s)<=cap for s in shifts),'control variate unchanged D365 correction denominator')
            return shifts,scale,count
    raise ValueError('control variate zero proposal never refused')


def variance_moments(geometry,units,sign,target):
    """Reverse exact moment propagation; each opponent draw is independent conditional on its node."""
    _,env,proposals=geometry.tables[sign,target]
    mean=[F(0)]*N
    direct=[F(0)]*N
    corrected=[F(0)]*N
    shifts={}
    scales={}
    attempts={}
    for i in range(N-1,-1,-1):
        children=geometry.children[i]
        actor=geometry.actors[i]
        if not children:
            mean[i]=env[i][0]
        elif actor is None:
            child=children[0]
            mean[i],direct[i],corrected[i]=mean[child],direct[child],corrected[child]
        else:
            probs=tuple(F(u,Q) for u in units[i])
            need(sum(probs)==1 and len(probs)==len(children),'control variate exact frozen action partition')
            mean[i]=sum(p*mean[c] for p,c in zip(probs,children))
            if actor==target:
                direct[i]=sum(p*p*direct[c] for p,c in zip(probs,children))
                corrected[i]=sum(p*p*corrected[c] for p,c in zip(probs,children))
            else:
                shift,scale,count=choose(units[i],children,env[i],env,proposals[i],geometry.caps[target][i])
                shifts[i],scales[i],attempts[i]=shift,scale,count
                need(sum(p*(mean[c]+s) for p,c,s in zip(probs,children,shift))==mean[i],
                     'control variate exact unchanged conditional expected value')
                direct[i]=sum(p*(direct[c]+(mean[c]-mean[i])**2) for p,c in zip(probs,children))
                corrected[i]=sum(p*(corrected[c]+(mean[c]+s-mean[i])**2)
                                 for p,c,s in zip(probs,children,shift))
        need(env[i][0]<=mean[i]<=env[i][1] and direct[i]>=0 and corrected[i]>=0,
             'control variate exact moment and structural envelope')
    # Separate forward whole-game mean and opponent-only walk-visit law.
    reach=[F(0)]*N
    visits=[F(0)]*N
    reach[0]=visits[0]=F(1)
    terminal_mass=terminal_value=F(0)
    regret_direct=regret_corrected=F(0)
    local_direct=local_corrected=F(0)
    expected_opponent_visits=expected_active=expected_trials=F(0)
    changed=0
    scale_counts=Counter()
    worst_width=F(0)
    per_row=[]
    for i in range(N):
        children=geometry.children[i]
        actor=geometry.actors[i]
        if not children:
            terminal_mass+=reach[i]
            terminal_value+=reach[i]*env[i][0]
        elif actor is None:
            reach[children[0]]=reach[i]
            visits[children[0]]=visits[i]
        else:
            probs=tuple(F(u,Q) for u in units[i])
            for p,c in zip(probs,children):
                reach[c]=reach[i]*p
                visits[c]=visits[i]*(1 if actor==target else p)
            if actor!=target:
                expected_opponent_visits+=visits[i]
                expected_trials+=visits[i]*attempts[i]
                active=any(s for p,s in zip(probs,shifts[i]) if p)
                expected_active+=visits[i]*int(active)
                changed+=int(active)
                scale_counts[str(scales[i])]+=1
                continue
            width=env[i][1]-env[i][0]
            worst_width=max(worst_width,width)
            need(width<=16,'control variate unchanged per-world regret magnitude bound')
            for a,c in enumerate(children):
                coefficients=tuple((1 if j==a else 0)-p for j,p in enumerate(probs))
                mu=mean[c]-mean[i]
                vd=sum(x*x*direct[ch] for x,ch in zip(coefficients,children))
                vc=sum(x*x*corrected[ch] for x,ch in zip(coefficients,children))
                visit=visits[i]
                vd_raw=visit*vd+visit*(1-visit)*mu*mu
                vc_raw=visit*vc+visit*(1-visit)*mu*mu
                local_direct+=visit*vd
                local_corrected+=visit*vc
                regret_direct+=vd_raw
                regret_corrected+=vc_raw
                per_row.append((i,a,str(mu),str(visit),str(vd_raw),str(vc_raw)))
    need(terminal_mass==1 and terminal_value==mean[0],'control variate separate exact forward expected payoff')
    result={'target':target,'showdown_sign':sign,'mean':str(mean[0]),
            'root_direct_variance':str(direct[0]),'root_corrected_variance':str(corrected[0]),
            'raw_regret_direct_marginal_variance_sum':str(regret_direct),
            'raw_regret_corrected_marginal_variance_sum':str(regret_corrected),
            'visited_local_direct_marginal_variance_sum':str(local_direct),
            'visited_local_corrected_marginal_variance_sum':str(local_corrected),
            'expected_opponent_visits':str(expected_opponent_visits),
            'expected_nonzero_control_visits':str(expected_active),'expected_candidate_tests':str(expected_trials),
            'opponent_occurrences_with_nonzero_control':changed,'scale_counts':dict(sorted(scale_counts.items())),
            'worst_structural_regret_width':str(worst_width),'raw_regret_coordinate_count':len(per_row),
            'raw_regret_moments_sha256':digest(exact_json(per_row)),
            'node_moment_sha256':digest(exact_json([fraction_list(v) for v in zip(mean,direct,corrected)]))}
    return result,(mean,direct,corrected,shifts,env)


def literal_controls(geometry,units,sign,target,computed):
    """Enumerate small exact distributions, independently of the moment formula."""
    means,direct,corrected,shifts,env=computed
    cache={}
    def distribution(i,active):
        key=i,active
        if key in cache:
            return cache[key]
        children=geometry.children[i]
        actor=geometry.actors[i]
        if not children:
            result={env[i][0]:F(1)}
        elif actor is None:
            result=distribution(children[0],active)
        elif actor!=target:
            result=Counter()
            for u,c,s in zip(units[i],children,shifts[i]):
                if u:
                    for value,mass in distribution(c,active).items():
                        result[value+(s if active else 0)]+=F(u,Q)*mass
        else:
            result={F(0):F(1)}
            for u,c in zip(units[i],children):
                next_result=Counter()
                for value,mass in result.items():
                    for cv,cm in distribution(c,active).items():
                        next_result[value+F(u,Q)*cv]+=mass*cm
                result=next_result
        need(len(result)<=4096 and sum(result.values())==1 and
             all(env[i][0]<=v<=env[i][1] and dyadic_bits(v)<=geometry.caps[target][i] for v in result),
             'control variate literal complete bounded distribution')
        cache[key]=result
        return result
    chosen=[]
    for actor_kind in (target,1-target):
        candidates=[i for i in range(N) if geometry.actors[i]==actor_kind and geometry.leaves[i]<=8
                    and (direct[i] or corrected[i])]
        for i in candidates[:6]:
            for active,expected in ((False,direct),(True,corrected)):
                law=distribution(i,active)
                mu=sum(v*m for v,m in law.items())
                variance=sum((v-mu)**2*m for v,m in law.items())
                need(mu==means[i] and variance==expected[i],'control variate literal exact independent moment comparison')
            chosen.append(i)
    need(chosen,'control variate nontrivial literal distribution controls')
    return {'checked_occurrences':chosen,'exact_distribution_cases':2*len(chosen),
            'max_distribution_support':max(map(len,cache.values()))}


def worlds(case):
    reader=Reader(case['terminal_stdout'],993184)
    reader.magic(b'OPLR9E15')
    reader.take(192)
    reader.magic(b'OPLRDP01')
    reader.take(13*8+64)
    result=[]
    for epoch in range(33,49):
        raw=take_world(reader,epoch)
        header=struct.unpack_from('<18Q',raw,8)
        hand_indices=header[3:5]
        board=header[9:14]
        sign=header[14]-1
        need(header[0]==epoch and tuple(HOLDING_ROWS[i] for i in hand_indices)==(header[5:7],header[7:9]) and
             len(set((*header[5:9],*board)))==9 and sign in (-1,0,1),
             'control variate exact pinned physical sampled world')
        result.append((epoch,hand_indices,board,sign,digest(raw)))
    return result


def units_for(geometry,rows,world,kind):
    _,holdings,board,_,_=world
    carriers={}
    for seat,index in enumerate(holdings):
        hand=HOLDING_ROWS[index]
        for depth in (0,3,4,5):
            ch,prefix=canonical_visible(hand,board[:depth])
            need((ch,prefix)==independent_visible(hand,board[:depth]),
                 'control variate independent canonical visible strategy observation')
            carriers[seat,depth]=(HOLDING_INDEX[ch],sum(c<<(6*j) for j,c in enumerate(prefix)))
    units={}
    for i,node in enumerate(geometry.nodes):
        if geometry.actors[i] is None:
            continue
        actor=geometry.actors[i]
        k=len(geometry.children[i])
        holding,bits=carriers[actor,node.street]
        row=rows.get((actor,holding,(i<<33)|(node.street<<30)|bits))
        actual=(row[3] if kind=='current' else allocate(row[2])) if row else uniform(k)
        need(len(actual)==k and sum(actual)==Q and all(0<=x<=Q for x in actual),
             'control variate exact visible saved Q52 policy')
        units[i]=tuple(actual)
    return units


def aggregate(rows):
    def totals(name):
        return sum(F(row[name]) for row in rows)
    d=totals('root_direct_variance')
    c=totals('root_corrected_variance')
    rd=totals('raw_regret_direct_marginal_variance_sum')
    rc=totals('raw_regret_corrected_marginal_variance_sum')
    ld=totals('visited_local_direct_marginal_variance_sum')
    lc=totals('visited_local_corrected_marginal_variance_sum')
    need(rd>=ld and rc>=lc and rd-ld==rc-lc,'control variate exact unchanged visit-indicator variance component')
    def ratio(a,b):
        return a/b if b else F(0) if not a else None
    root_ratio=ratio(c,d)
    regret_ratio=ratio(rc,rd)
    need(root_ratio is not None and regret_ratio is not None,'control variate zero variance cannot increase silently')
    return {'root_direct_variance_sum':str(d),'root_corrected_variance_sum':str(c),
            'root_variance_ratio':str(root_ratio),'root_variance_ratio_float':float(root_ratio),
            'raw_regret_direct_variance_sum':str(rd),'raw_regret_corrected_variance_sum':str(rc),
            'raw_regret_variance_ratio':str(regret_ratio),'raw_regret_variance_ratio_float':float(regret_ratio),
            'visit_indicator_variance_sum':str(rd-ld),
            'direct_action_variance_fraction':str(ld/rd if rd else F(0)),
            'corrected_local_variance_sum':str(lc),
            'root_cases_increased':sum(F(x['root_corrected_variance'])>F(x['root_direct_variance']) for x in rows),
            'raw_regret_cases_increased':sum(F(x['raw_regret_corrected_marginal_variance_sum'])>
                                            F(x['raw_regret_direct_marginal_variance_sum']) for x in rows),
            'root_gate_pass':root_ratio<=ROOT_RATIO_MAX,'regret_gate_pass':regret_ratio<=REGRET_RATIO_MAX,
            'expected_nonzero_controls':str(totals('expected_nonzero_control_visits')),
            'expected_opponent_visits':str(totals('expected_opponent_visits')),
            'expected_candidate_tests':str(totals('expected_candidate_tests'))}


def variance_counterexample():
    # A feasible envelope correction does NOT universally reduce variance.
    # Both actual child estimators are deterministically zero, but their
    # structural payoff envelopes differ. The default model predicts
    # different means. A zero-mean correction adds noise.
    env=((F(-1),F(0)),(F(0),F(1)))
    proposal=((F(1),(F(-1,2),F(1,2))),(F(0),(F(0),F(0))))
    shifts,scale,count=choose((Q//2,Q//2),(0,1),(F(-1),F(1)),env,proposal,REGRET_BITS)
    need(shifts==(F(1,2),F(-1,2)) and scale==1 and count==1,'control variate adverse feasible shift')
    var=sum(x*x/2 for x in shifts)
    need(var==F(1,4),'control variate adverse exact variance increase')
    return {'direct_variance':'0','corrected_variance':str(var),
            'universal_variance_nonincrease_claim':False,'shift':fraction_list(shifts)}


def report():
    geometry=Geometry()
    default={i:uniform(len(geometry.children[i])) for i in range(N) if geometry.actors[i] is not None}
    ideal=[]
    for sign in (-1,0,1):
        for target in (0,1):
            row,computed=variance_moments(geometry,default,sign,target)
            ideal.append({**row,'literal_controls':literal_controls(geometry,default,sign,target,computed)})
    fixture=FixtureOrbit()
    cases,pin=pinned()
    observations=[]
    for seed,case in cases.items():
        saved=load_rows(case,fixture)
        for sampled in worlds(case):
            for kind in ('current','average'):
                policy=units_for(geometry,saved,sampled,kind)
                epoch,holding_indices,board,sign,world_sha=sampled
                for target in (0,1):
                    row,computed=variance_moments(geometry,policy,sign,target)
                    if epoch==33:
                        row['literal_controls']=literal_controls(geometry,policy,sign,target,computed)
                    observations.append({'seed':seed,'kind':kind,'epoch':epoch,'holdings':holding_indices,'board':board,
                                         'world_sha256':world_sha,**row})
    need(len(observations)==192,'control variate exact frozen sample inventory')
    summaries={kind:aggregate([r for r in observations if r['kind']==kind]) for kind in ('current','average')}
    return {'status':'prospective-exact-bounded-uniform-continuation-control-variate-moments',
            'scope':'conditional independent opponent-action sampling at fixed physical worlds and fixed saved policies',
            'parent_report_sha256':pin,'native_calls':0,'full52_joint_worlds_enumerated':0,
            'rank_calls':0,'policy_changed':False,'quality_evaluated':False,'native_admission_verified':False,
            'full_game_variance_claim':False,'unchanged_regret_scale_bits':REGRET_BITS,
            'budgeted_baseline_precision':PRECISION,'baseline_scales':fraction_list(SCALES),
            'root_ratio_max':str(ROOT_RATIO_MAX),'raw_regret_ratio_max':str(REGRET_RATIO_MAX),
            'uniform_controls':ideal,'feasible_variance_increase_counterexample':variance_counterexample(),
            'actual_frozen_world_observations':observations,
            'aggregate_by_policy_kind':summaries,
            'variance_gates_pass':all(r['root_gate_pass'] and r['regret_gate_pass'] for r in summaries.values())}
