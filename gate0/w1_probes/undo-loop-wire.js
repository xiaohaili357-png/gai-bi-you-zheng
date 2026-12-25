// W1 cleanup: remove the first deliberately wrong wire so we can record a
// second negative case with a clean starting state.
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const projectId = info.parentProjectUuid;
const identity = { projectId, schematicName: 'Schematic1', pageName: 'P1' };

const removed = await eda.sch_SourcePrimitiveWire.remove({
  ...identity,
  primitiveId: '859ad0f6070a7ae4',
});
if (!removed.ok) throw new Error(`REMOVE: ${removed.error.code}: ${removed.error.message}`);

let persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId, timeoutMs: 30000 });
if (!persisted.ok) throw new Error(`PERSIST: ${persisted.error.code}: ${persisted.error.message}`);
let consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
if (!consistent.ok) throw new Error(`CONSISTENT: ${consistent.error.code}: ${consistent.error.message}`);

return { projectId, removed: removed.value, persisted: persisted.value, consistent: consistent.value };
