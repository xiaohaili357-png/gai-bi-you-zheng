// W1 diagnosis step: remove the first unattached wire, then deliberately
// miswire R2 pin 1 (DIV_MID) to pin 2 (GND) by routing around the body.
// Test-only wrong edit. This is expected to merge two nets.
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const projectId = info.parentProjectUuid;
const identity = { projectId, schematicName: 'Schematic1', pageName: 'P1' };

const removed = await eda.sch_SourcePrimitiveWire.remove({
  ...identity,
  primitiveId: '13f79d510e174c05',
});
if (!removed.ok) throw new Error(`REMOVE: ${removed.error.code}: ${removed.error.message}`);

let persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId, timeoutMs: 30000 });
if (!persisted.ok) throw new Error(`PERSIST_REMOVE: ${persisted.error.code}: ${persisted.error.message}`);
let consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
if (!consistent.ok) throw new Error(`CONSISTENT_REMOVE: ${consistent.error.code}: ${consistent.error.message}`);

const added = await eda.sch_SourcePrimitiveWire.add({
  ...identity,
  // Leave pin 1 outward (left), go around body, enter pin 2 from the right.
  line: [
    [280, 180], [260, 180], [260, 240], [360, 240], [360, 180], [320, 180],
  ],
});
if (!added.ok) throw new Error(`ADD: ${added.error.code}: ${added.error.message}`);

persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId, timeoutMs: 30000 });
if (!persisted.ok) throw new Error(`PERSIST_ADD: ${persisted.error.code}: ${persisted.error.message}`);
consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
if (!consistent.ok) throw new Error(`CONSISTENT_ADD: ${consistent.error.code}: ${consistent.error.message}`);

return {
  projectId,
  removed: removed.value,
  added: added.value,
  persisted: persisted.value,
  consistent: consistent.value,
};
