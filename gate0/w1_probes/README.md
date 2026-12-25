# W1 probes — what counts and what does not

**Canonical AC-02 evidence:** `w1-negative-merge2` (project copy) and its before/after snapshots in this directory. See [`docs/w1-real-negative-2026-12-25.md`](../../docs/w1-real-negative-2026-12-25.md) and [`gate0/evidence/w1-ac02-merge-verify.json`](../evidence/w1-ac02-merge-verify.json).

## Canonical chain

- Before (clean Gate 0 v2 state): `w1-merge2-before.snapshot.json`
- Original Gate 0 contract baseline (R1=10k before the allowed change): `v1-before.snapshot.json`
- After block-level primitive wire create: `w1-primitive-merge-after.snapshot.json`
- After close + fresh open + reread: `w1-merge2-reopen.snapshot.json` (byte-identical to the previous file; SHA-256 `d8eb93be…` in the summary JSON)
- Probe: `try-primitive-merge.js` (calls `eda.sch_PrimitiveWire.create` on the **test copy** only)

## Exploratory attempts, not counted as AC-02 evidence

- `../w1-negative-short/`: a `sch_SourcePrimitiveWire.add` loop wire disconnected R1.2 instead of merging two nets. Attempting `remove` did not restore the original connectivity. The snapshot pair `w1-before.snapshot.json` / `w1-after-loop.snapshot.json` records the failure at that time; the directory itself was later rewritten by the editor during the failed undo, so do not treat it as the original loop-state artifact.
- `../w1-negative-merge/`: `sch_SourcePrimitiveWire.add` produced an isolated `$1N6`; pin nets did not change. Not counted.
- `w1-after-undo*.snapshot.json`, `w1-reopen-after-undo*.json`, `w1-after-reopen.snapshot.json`: observations of the failed remove/reopen experiment; not acceptance evidence.

## Lesson recorded from the real runs

- `SCH_SourcePrimitiveWire.add` did not merge the new WIRE group into existing groups in these attempts. `SCH_PrimitiveWire.create` (editor-level API) did merge the two existing named nets in the canonical probe. The source-level API is therefore not a safe "undo" route after a wrong connection.
- A receipt alone was never used as proof: every accepted result comes from a saved normalized snapshot and, for the canonical case, a close + reopen reread.
