# Reproducible ticket stream for role training

The reference ticket stream makes future chance selectors and Q52 action
tickets reproducible by absolute epoch. Shortening or resuming a chunk
does not shift the addresses for an unchanged trajectory. The current native
producer still uses supplied tapes.

The reference uses a 32-byte experiment seed and a fixed profile. Keyed
BLAKE2b maps a 16-byte little-endian address to eight 64-bit words.
The address contains the profile, purpose, two reserved zero bytes, absolute
epoch and block index. The purposes are private selector, board selector and
one stream per target seat. Both target passes use the same world. Each pass
uses its own encounter stream and an earlier pass cannot advance the other
pass's ticket index. The format and personalization string are fixed in
`scripts.role_ticket_stream`.

Each chance selector takes the first low-bit candidate below its exact
bound, with 64 attempts. There is no modulo reduction. For a domain of
size `n` and `M = 2^ceil(log2(n))`, each ticket has probability
`sum((1-n/M)^i/M, i=0..63)` under ideal independent words. Consequently
the selector is uniform conditional on success. The failure probability is
`(1-n/M)^64`, below `2^-64` for each nontrivial admitted selector. An ideal
run of `N` epochs has at most `2*N*2^-64` probability of any chance
exhaustion by the union bound. Action tickets use 52 low bits and require
no rejection. Under the same ideal model, adaptive traversal may choose
whether it requests the next lane but cannot inspect that lane beforehand.
This independence argument concerns ideal words. For a fixed seed, the
implemented stream is deterministic and supports exact replay.

The Python reference rederives the current block for each action call.
A future bounded native reader can retain one 64-byte action block per
active role, enforce the combined 204-encounter reservation, and charge
the complete chance rejection envelope before entering the epoch. It must
bind the seed, format, source/range profile and next absolute epoch to a
validated checkpoint. Count only committed epochs in a published image and
fail a whole requested transition on exhausted chance words. Validate
arbitrary chunk boundaries and the existing literal/Fraction policy checks
before turning this reference into a training mode.

The controls enumerate 64 finite source sequences for a three-ticket
domain and recover 21 occurrences of each ticket plus one exhaustion.
They also cover the 64th attempt, complete exhaustion, unsigned boundaries,
source encodings and exact reproducibility vectors for both named profiles.
Run `python -m unittest tests.test_role_ticket_stream -v`.
