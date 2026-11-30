"""Independent malformed timing frame and phase-gate controls."""
import unittest
from scripts.run_role_proof9_phase_study import parse_timing,summarize,order,TRIPLETS,WARMUPS


def frame():
    lines=[b'ROLE_WALK_NS 1000 ROLE_EXPORT_NS 9',b'ROLE_PHASE_SCOPE 5 50 8192 256 16384 1000']
    for i in range(5):
        lines.append(('ROLE_PHASE_EPOCH '+str(i+1)+' '+' '.join(str(i*100+j*9) for j in range(10))).encode())
    return lines


def encode(lines):
    return b'\n'.join(lines)+b'\n'


class RolePhaseDiagnosticTests(unittest.TestCase):
    def test_complete_nonoverlapping_partition(self):
        result=parse_timing(encode(frame()),'enabled')
        self.assertEqual(result['clock_reads'],50)
        self.assertEqual(sum(result['phase_ns'].values()),1000)
        self.assertEqual(result['phase_ns']['stage'],45)
        self.assertEqual(result['phase_ns']['outer_residual'],595)
        self.assertEqual(parse_timing(encode(frame()[:1]),'direct'),{'walk_ns':1000,'export_ns':9})

    def test_malformed_exact_scope_and_extent(self):
        valid=frame()
        for lines in (valid[:-1],valid+[b'extra'],[valid[0],valid[1].replace(b' 50 ',b' 49 '),*valid[2:]],
                      [valid[0],valid[1].replace(b'8192',b'8193'),*valid[2:]],
                      [valid[0].replace(b'1000',b'0'),*valid[1:]]):
            with self.subTest(lines=lines),self.assertRaises(ValueError):parse_timing(encode(lines),'enabled')
        with self.assertRaises(ValueError):parse_timing(encode(valid),'disabled')

    def test_order_overlap_and_outer_boundary(self):
        valid=frame()
        variants=[]
        first=valid[2].split();first[4],first[5]=first[5],first[4]
        variants.append([*valid[:2],b' '.join(first),*valid[3:]])
        second=valid[3].split();second[2]=b'80'
        variants.append([*valid[:3],b' '.join(second),*valid[4:]])
        last=valid[-1].split();last[-1]=b'1001'
        variants.append([*valid[:-1],b' '.join(last)])
        for lines in variants:
            with self.assertRaises(ValueError):parse_timing(encode(lines),'enabled')

    def test_pooled_gate_cannot_hide_seed_miss(self):
        enabled=parse_timing(encode(frame()),'enabled')
        records=[]
        for i in range(3):
            for j in range(TRIPLETS+WARMUPS):
                direct=800 if i==0 else 1000
                records.append({'seed_index':i,'triplet':j,'warmup':j<WARMUPS,'order':list(order(i,j)),
                    'direct':{'walk_ns':direct,'export_ns':9},'disabled':{'walk_ns':1000,'export_ns':9},'enabled':enabled})
        summary=summarize(records)
        self.assertEqual(summary['pairwise_pooled_medians']['disabled_over_direct'],1)
        self.assertFalse(summary['diagnostic_overhead_gate'])
        for row in records:row['direct']['walk_ns']=1000
        self.assertTrue(summarize(records)['diagnostic_overhead_gate'])
