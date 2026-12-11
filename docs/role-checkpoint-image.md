# Native validation of compact checkpoint rows

The native checkpoint validator reconstructs the exported compact rows in a
private, fresh History and Catalog. It reads the exact `OPLRCP01` image
from the seeded checkpoint. Every original holding, complete action/reveal
history, source menu, signed regret, average and Q52 current policy is
checked. All twelve original images passed against the maintained
independent full52 reference. [Seeded checkpoint](role-seeded-checkpoint.md).

## Validation boundary

Before constructing owners, the probe checks the version, two committed
epochs, carrier powers 365/52, Q52 grid and complete image size. The
largest admitted image is 120,824 bytes for 408 rows and 1,632 slots.
Each row decodes six little-endian signed words per regret, an unsigned
average word, and the serialized policy unit. It checks signed magnitudes,
whole nonnegative average mass of zero, one or two grids, and a nonempty
sparse row.

The History owner decodes the ordinal, identifies its literal parent route,
then replays every normal action and reveal from its root. Cursor identity,
actor, source and legal action order must agree. The original holding
index decodes through the full52 lexicographic pair order. Any conflict
with visible board cards rejects. Catalog creates new handles in this
owner and rejects duplicate full information keys. The Quantizer
recomputes every current policy from the retained signed regrets, including
uniform fallback and exact remainder order.

Validation feeds checked rows to a private callback. The probe keeps its
response private until the terminal row and slot totals, byte length,
and actual owner ledgers pass. This is a validation boundary for future
Store installation. It relies on authenticated source/range/seed provenance
from the enclosing request and evidence chain. A locally consistent image
alone cannot establish that its regret values came from the desired
training trajectory.

The independent reader verifies the exact History, Catalog, Quantizer and
decode ledgers. The respective maximum work allowances are 5,261,760,
4,975,360, 4,896,000 and 1,907,648 units, plus the already bounded template
construction. The restore probe uses these separate component reservations.
Combining import and continued training requires a new whole-request
ledger before either step can publish.

## Native validation evidence

Both Python modes match every value and the complete forward path witness
for 634 rows and 1,643 slots across twelve distinct images. Each mode
checks sixteen native refusals, including malformed framing, a visible-card
holding collision, duplicate full keys, incorrect carrier and regret
width, zero sparse rows and a valid simplex that disagrees with the
regrets in the last row. Every rejected child exits with no output. Both
successful sets are byte-identical.

`python -m scripts.build_role_checkpoint_image --output-dir ../fresh-build`
builds the explicit native validator. The executed build captures 36 files at
`da1a677272aebb0bf876c33fe39dce344999b8f5`. The two original matrix
executions from `6fc942085c8da7a5f2bc723b0846a1cd97dd6bcc` capture 105
sources per mode before preparation. They preserve 56 actual native
processes, raw input and output, and refusal diagnostics.

The [immutable packet](../benchmarks/results/role-checkpoint-image-v1/manifest.json)
has 118 exact pooled objects totaling 3,810,658 expanded bytes. Its
1,502-byte manifest SHA256 is
`bc4cbb2cd0596cb0b9a2b1b63096f967b72e6e9fec5c96297d1e3157f45f7456`.
`python -m scripts.replay_role_checkpoint_image` authenticates every
original build, invocation, raw Git closure and actual exit before
recomputing both the parent trace and every restored row. Both modes pass
at `984b08597245474b9f2c18738b1e36ccb0591222`, with identical report SHA256
`8e23d1b3f869014e3d28460330a00283f183cc51929ec34df08f6b7c82557690`.
[Replay receipts](../benchmarks/results/role-checkpoint-image-replay-v1/replay-scope.json).

Installation into the numerical Store, native split/one-shot parity,
and independently measured quality remain separate gates. The eleven-card
exhaustive resource refusal stays in force.

The [four-epoch split reference](role-checkpoint-split-reference.md)
already matches one-shot updates and policies across ten original native
input images. It supplies the expected native continuation result.
