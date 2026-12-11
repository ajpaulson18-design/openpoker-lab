"""Reproducible counter-addressed inputs for the fixed full52 role contract.

This reference component generates tickets, without owning a training epoch.
The seeded mapping is deterministic. Uniformity arguments apply to an ideal
independent-bit source substituted at the same addresses.
"""
from hashlib import blake2b
import struct

GRID = 1 << 52
BOARD_COUNT = 34_246_080
NORMALIZERS = (1_624_350, 25_908_876)
ATTEMPTS = 64
MAX_ROLE_TICKETS = 204
_PERSONALIZATION = b'OPL-role-bits-v1'
_CHANCE_PRIVATE, _CHANCE_BOARD, _TARGET_0, _TARGET_1 = range(4)


def bounded_ticket(bound, blocks):
    """First accepted low-bit candidate, using at most eight 512-bit blocks.

    Unlike reduction modulo the bound, each accepted ticket has an identical
    set of accepted source words. A finite all-rejected sequence raises.
    """
    if type(bound) is not int or not 1 <= bound <= 1 << 64:
        raise ValueError('ticket bound must fit the unsigned word domain')
    if bound == 1:
        return 0
    mask = (1 << (bound-1).bit_length()) - 1
    for block in range(ATTEMPTS//8):
        raw = blocks(block)
        if type(raw) is not bytes or len(raw) != 64:
            raise ValueError('ticket block must be exactly 64 bytes')
        for word in struct.unpack('<8Q', raw):
            value = word & mask
            if value < bound:
                return value
    raise ValueError('bounded ticket rejection exhausted')


class RoleTicketStream:
    """Pure random-access addresses, stable across chunk boundaries and replay."""

    def __init__(self, seed, profile):
        if type(seed) is not bytes or len(seed) != 32:
            raise ValueError('role ticket seed must be exactly 32 bytes')
        if type(profile) is not int or profile not in (0, 1):
            raise ValueError('role ticket range profile is outside the fixed domain')
        self._seed = seed
        self._profile = profile

    @staticmethod
    def _epoch(epoch):
        if type(epoch) is not int or not 0 <= epoch < 1 << 64:
            raise ValueError('absolute epoch must be an unsigned 64-bit integer')

    def _block(self, epoch, purpose, block):
        # profile:u8, purpose:u8, reserved:u16, absolute epoch:u64, block:u32.
        address = struct.pack('<BBHQI', self._profile, purpose, 0, epoch, block)
        return blake2b(address, key=self._seed, person=_PERSONALIZATION, digest_size=64).digest()

    def world(self, epoch):
        self._epoch(epoch)
        private = bounded_ticket(NORMALIZERS[self._profile],
                                 lambda block: self._block(epoch, _CHANCE_PRIVATE, block))
        board = bounded_ticket(BOARD_COUNT, lambda block: self._block(epoch, _CHANCE_BOARD, block))
        return private, board

    def action(self, epoch, target, encounter):
        self._epoch(epoch)
        if type(target) is not int or target not in (0, 1):
            raise ValueError('role target is outside the two-seat domain')
        if type(encounter) is not int or not 0 <= encounter < MAX_ROLE_TICKETS:
            raise ValueError('action encounter exceeds the fixed traversal bound')
        block, lane = divmod(encounter, 8)
        raw = self._block(epoch, _TARGET_0 if target == 0 else _TARGET_1, block)
        return struct.unpack_from('<Q', raw, 8*lane)[0] & (GRID-1)
