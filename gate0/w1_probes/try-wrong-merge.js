// W1 negative case AC-02: deliberately join two independent nets by routing
// a wire from TP1 (DIV_MID) around the drawing to the existing VIN wire end.
// TEST-ONLY wrong edit. This is expected to merge VIN and DIV_MID.
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const projectId = info.parentProjectUuid;
const identity = { projectId, schematicName: 'Schematic1', pageName: 'P1' };

const added = await eda.sch_SourcePrimitiveWire.add({
  ...identity,
  line: [
    [560, 270], [620, 270], [620, 500], [280, 500], [280, 440],
  ],
});
if (!added.ok) throw new Error(`ADD: ${added.error.code}: ${added.error.message}`);

let persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId, timeoutMs: 30000 });
if (!persisted.ok) throw new Error(`PERSIST: ${persisted.error.code}: ${persisted.error.message}`);
let consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
if (!consistent.ok) throw new Error(`CONSISTENT: ${consistent.error.code}: ${consistent.error.message}`);

return { projectId, added: added.value, persisted: persisted.value, consistent: consistent.value };
