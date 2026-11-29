# Reproducible ticket stream for role training

The reference ticket stream makes future chance selectors and Q52 action
tickets reproducible by absolute epoch. Shortening or resuming a chunk
does not shift the addresses for an unchanged trajectory. The current native
producer still uses supplied tapes.

The [seeded checkpoint target](role-seeded-checkpoint.md) now consumes the
same stream through the shared native walk and checks its complete source
ledger. The historical supplied-tape target remains available for parity.

The reference uses a 32-byte experiment seed and a fixed profile. Keyed
BLAKE2b maps a 16-byte little-endian address to eight 64-bit words.
The address contains the profile, purpose, two reserved zero bytes, absolute
epoch and block index. The purposes are private selector, board selector and
one stream per target seat. Both target passes use the same world. Each pass
uses its own encounter stream and an earlier pass cannot advance the other
pass's ticket index. The format and personalization string are fixed in
`scripts.role_ticket_stream`.

The native component specializes the two compression calls for the fixed
key and address sizes. It computes the padded key block once and reuses
that state. Each address then needs one final compression. This follows
the [BLAKE2b compression specification](https://www.rfc-editor.org/rfc/rfc7693.html#section-3)
and the [BLAKE2b personalization layout](https://github.com/BLAKE2/BLAKE2/blob/master/ref/blake2.h).
It exposes selectors and bounded blocks of eight action lanes to a future
training owner. Its comparison reference uses Python's independent
standard-library implementation.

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
the complete chance rejection envelope before entering the epoch. Across
both targets, at most 204 successive encounters from index zero require
at most 27 action blocks, including the split between the two seats.
Chance needs at most 16 blocks. A cached reader can therefore budget
one keyed compression at setup and at most 43 address compressions per
world. This is a structural count for the future reader. It must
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

The two original native controls at `f57ce0383bd4b6ed9278a2e2042d25e6d5dcde92`
pass 48 chance-selector coordinates and 960 action tickets, plus 192 unused
tail lanes and two refusal guards. They cover three seeds, both range
profiles and four epoch addresses through the last unsigned 64-bit epoch.
Both raw native streams are identical. Each comparison captures 20
complete source files and the executed build captures eight. A first
compiled build at `ad9dddb` remains unexecuted after tightening the source
adapter to require eight words per block.

The [packet](../benchmarks/results/role-ticket-stream-v2/manifest.json)
retains both builds, two native processes, both complete source captures,
Python controls and exact streams. Its 1,450-byte manifest SHA256 is
`d6e2b87e6e71bbf686484a6e6ea3c7fc372b2983dfbde367c62a55b2a1f9f51d`.
It stores 22 pooled objects and 879,985 expanded bytes. The
[first packet](../benchmarks/results/role-ticket-stream-v1/manifest.json)
placed build sources outside the declared archive subtree. The corrected
packet retains those same source bytes and runs with the intended layout.
Run
`python -m scripts.replay_role_ticket_stream` to authenticate original
processes and sources before current independent recomputation.
At reader `1d064ed`, both Python modes pass with identical report SHA256
`d4e6ffaeffe126c93102de03564e16ca2fbffb6d78930d83f900e7ff0b5ea1be`.
The [replay receipts](../benchmarks/results/role-ticket-stream-replay-v1/replay-scope.json)
retain both initial path failures and both passing replays.
