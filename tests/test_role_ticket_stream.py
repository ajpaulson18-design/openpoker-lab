"""Check unbiased capped rejection under an ideal source and replay addresses."""
from collections import Counter
from itertools import product
import struct
import unittest
from unittest.mock import patch

from scripts.role_ticket_stream import ATTEMPTS, BOARD_COUNT, GRID, NORMALIZERS, RoleTicketStream, bounded_ticket


class TicketStreamTests(unittest.TestCase):
    def test_capped_acceptance_is_balanced(self):
        # Enumerate three 2-bit words for bound three. Fill the rest with
        # rejections so the witness is exact for all three finite positions.
        observed = Counter()
        blocked = struct.pack('<8Q', *([3]*8))
        for words in product(range(4), repeat=3):
            raw = struct.pack('<8Q', *words, 3, 3, 3, 3, 3)
            try:
                value = bounded_ticket(3, lambda block: raw if block == 0 else blocked)
            except ValueError:
                value = 'exhausted'
            observed[value] += 1
        self.assertEqual(observed, {0: 21, 1: 21, 2: 21, 'exhausted': 1})

    def test_finite_bound_and_last_valid_attempt(self):
        bad = struct.pack('<8Q', *(7,)*8)
        final = struct.pack('<8Q', *(7,)*7, 4)
        blocks_seen = []

        def source(block):
            blocks_seen.append(block)
            return final if block == ATTEMPTS//8-1 else bad

        self.assertEqual(bounded_ticket(5, source), 4)
        self.assertEqual(blocks_seen, list(range(ATTEMPTS//8)))
        with self.assertRaisesRegex(ValueError, 'rejection exhausted'):
            bounded_ticket(5, lambda block: bad)
        self.assertEqual(bounded_ticket(1, None), 0)
        with self.assertRaises(ValueError):
            bounded_ticket(5, lambda block: bytes(63))

    def test_address_domains_and_reproducibility(self):
        encoded = []

        def observe(address, *, key, person, digest_size):
            encoded.append((address, key, person, digest_size))
            return type('Digest', (), {'digest': lambda self: bytes(64)})()

        stream = RoleTicketStream(bytes(32), 1)
        with patch('scripts.role_ticket_stream.blake2b', side_effect=observe):
            self.assertEqual(stream.world(256), (0, 0))
            self.assertEqual(stream.action(256, 0, 0), 0)
            self.assertEqual(stream.action(256, 1, 8), 0)
        addresses = [struct.unpack('<BBHQI', item[0]) for item in encoded]
        self.assertEqual(addresses, [(1, 0, 0, 256, 0), (1, 1, 0, 256, 0),
                                     (1, 2, 0, 256, 0), (1, 3, 0, 256, 1)])
        self.assertTrue(all(item[1:] == (bytes(32), b'OPL-role-bits-v1', 64) for item in encoded))

        expected = (((385894, 9523157), 2486874242997825, 1585577292484778),
                    ((13773247, 30332745), 1946247063908337, 1853736226598288))
        for profile, witness in enumerate(expected):
            first = RoleTicketStream(bytes(range(32)), profile)
            second = RoleTicketStream(bytes(range(32)), profile)
            self.assertEqual((first.world(256), first.action(256, 0, 0),
                              first.action(256, 1, 203)), witness)
            for epoch in (0, 1, (1 << 64)-1):
                private, board = first.world(epoch)
                self.assertEqual((private, board), second.world(epoch))
                self.assertTrue(0 <= private < NORMALIZERS[profile] and 0 <= board < BOARD_COUNT)
                for target, i in product((0, 1), (0, 7, 8, 203)):
                    ticket = first.action(epoch, target, i)
                    self.assertEqual(ticket, second.action(epoch, target, i))
                    self.assertTrue(0 <= ticket < GRID)

    def test_closed_domain(self):
        for seed, profile in ((bytes(31), 0), (bytearray(32), 0), (bytes(32), True), (bytes(32), 2)):
            with self.assertRaises(ValueError):
                RoleTicketStream(seed, profile)
        stream = RoleTicketStream(bytes(32), 0)
        for bad in (True, -1, 0, (1 << 64)+1):
            with self.assertRaises(ValueError):
                bounded_ticket(bad, None)
        for epoch, target, encounter in ((-1, 0, 0), (1 << 64, 0, 0), (True, 0, 0),
                                         (0, True, 0), (0, 2, 0), (0, 0, 204), (0, 0, -1)):
            with self.assertRaises(ValueError):
                stream.action(epoch, target, encounter)
