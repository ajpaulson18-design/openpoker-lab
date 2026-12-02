# Seeded native role training and final checkpoint

The seeded checkpoint target performs both complete four-street role passes
in each of two epochs. It derives chance and opponent-action tickets from
the experiment seed and absolute epoch as the shared walk needs them. The
supplied-tape target uses the same walk, chance, History, Catalog, numerical
Store and final encoder. Both working paths retain complete information row
identity and all raw sampled updates.

Across twelve matched requests, seeded input totaled 864 bytes versus 4,712
for the supplied tapes. Each seeded output adds 176 bytes for the seed,
absolute epoch coordinates and source receipts. The complete logical source
charge ranged from 19,600 to 32,848 units in these cases. These observations
measure transfer size and logical work for matched policies.

## Framing, resources and ownership

The 72-byte `OPLRSI01` request contains version, profile, epoch count,
first absolute epoch, and the 32-byte seed. Setup accepts profiles 0 and 1,
exactly two epochs, and a first index at most `2^64-3` so the next epoch
coordinate remains representable. Malformed frames fail before constructing
the betting template, ranges or Store. The caller's first epoch sets the
stream coordinates for a fresh Store. Continuing a saved Store requires a
separate import contract.

The `OPLRSE01` prefix binds the source data and resource declaration to
the existing `OPLRFC01` body. Both `OPLRWO01` raw transcript formats and
the compact final image are carried verbatim for the same draws.
`OPLRSR01` records four chance-block counts, four action-block counts,
the action ticket count and stream work. The final footer reflects both
source work and the complete byte length. Output remains private until both
native commits and all receipts pass.

A ticket cursor binds to the active chance certificate, takes the next item
for the current target only, and retains one eight-ticket block per seat.
It checks both target receipts and at most 204 combined encounters per
world. The request reserves one initial keyed compression and at most
43 address compressions per world, 16 for chance and 27 for actions.
Each modeled compression costs 2,048 units, each action ticket 16, and
source setup 1,024. Together the 185,728-unit source reserve and
157,184-unit final encoder reserve fit the existing 398,624-unit parent
observer/expansion reserve. The complete wire bound is 285,776 bytes
against the existing 549,280-byte output reservation. The source draws
use the old input/scratch envelope after removing the four external tapes.
The overall conservative ceilings are maintained.

The seed stream supplies reproducible words. The first-accepted rejection
law and conditional independence argument for ideal independent words are
documented separately. [Ticket stream](role-ticket-stream.md).

## Exact acceptance and saved results

The independent reference computes both chance selectors and all action
tickets, evaluates the literal joint world and Fraction reach calculation,
and recomputes the intermediate and final R/A/policies. The adapter replaces
only the ticket lookup using a private function environment. It leaves the
maintained literal reference and its module globals intact.

In each Python mode, twelve full52 cases cover both profiles, five seed
patterns, shared adjacent absolute coordinates, and the upper epoch
boundary. The independent comparison checks 12,270 raw/intermediate/final
coordinates, including 9,927 coordinates on the emitted wire. It verifies
all actual source and core work terms except the already bounded History
and Store payload terms. Seeded and independently supplied core wires match
exactly after removing the seed/receipt framing and adjusting the final
source/size ledgers. Both modes retain eight actual no-output input refusals
and seven altered frames. In a separate rebuilt regression, all twelve
historical supplied checkpoint streams and seven input refusals pass.

Build source `a6aca3fd9092ce6fee9b4da078ca432e47e0a367` captures 41 seeded
and 37 supplied sources. Study source
`a6db5184e2a90a2ed688eae5dbe91cc5a4fb6768` captures 63 seeded comparison
sources and 97 historical regression sources. The
[immutable packet](../benchmarks/results/role-seeded-checkpoint-v1/manifest.json)
preserves 83 original native processes, both builds, exact invocations,
complete captured sources, raw policies and failures. Its 1,521-byte
manifest SHA256 is
`9b31ea7dd97ecbeef9abbafe04aab60dabaaa576e0aebd51918f851cac20724d`.
It stores 141 pooled objects and 4,124,027 expanded bytes.

`python -m scripts.replay_role_seeded_checkpoint` verifies original source,
build and process closure before current math. Both Python modes pass at
`80f338a2a844f08898276cadef85159a66a1ff96` with identical report SHA256
`e6a6096a6f78acb04aa9b99d1f31f3ea88b1e744b289df42e6c28bfa76414a52`.
They make zero native and archived-source calls.
[Replay receipts](../benchmarks/results/role-seeded-checkpoint-replay-v1/replay-scope.json).

The target covers a fresh deterministic two-epoch run. Checkpoint import,
longer lifetime, independently measured policy quality and the eleven-card
exhaustive capacity gate remain separate work.
