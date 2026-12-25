// W1 negative test: deliberately draw a wire across R2's two pins.
// Expected: DIV_MID and GND become one net. This is a test-only wrong edit.
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const projectId = info.parentProjectUuid;
const identity = { projectId, schematicName: 'Schematic1', pageName: 'P1' };

const added = await eda.sch_SourcePrimitiveWire.add({
  ...identity,
  line: [[280, 180], [320, 180]],
});
if (!added.ok) throw new Error(`${added.error.code}: ${added.error.message}`);

const persisted = await eda.sch_SourceDocument.waitForPersistReady({
  projectId,
  timeoutMs: 30000,
});
if (!persisted.ok) throw new Error(`PERSIST: ${persisted.error.code}: ${persisted.error.message}`);

const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
if (!consistent.ok) throw new Error(`CONSISTENT: ${consistent.error.code}: ${consistent.error.message}`);

return { projectId, added: added.value, persisted: persisted.value, consistent: consistent.value };
