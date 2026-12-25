// AC-03 negative probe: call the documented display-only updateAttribute
// for the "Name" attribute of R1. It may return ok:true, but it does NOT
// change the business property value. Thereafter read back and verify.
// TEST-ONLY: run only inside the disposable gate0/w1-ac03-false-receipt copy.
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const projectId = info.parentProjectUuid;
const identity = { projectId, schematicName: "Schematic1", pageName: "P1" };

const before = await eda.sch_SourcePrimitiveComponent.get({ ...identity, designator: "R1" });
if (!before.ok || before.value.properties.Name !== "10k") {
  return { step: "precondition_failed", before };
}

const updateAttribute = await eda.sch_SourcePrimitiveComponent.updateAttribute({
  ...identity,
  primitiveId: before.value.primitiveId,
  key: "Name",
  valueVisible: false,
});

// Same official barriers used by the genuine change, plus a 2 s read delay.
const persist = await eda.sch_SourceDocument.waitForPersistReady({
  projectId,
  timeoutMs: 30000,
});
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
await new Promise((resolve) => setTimeout(resolve, 2000));

const afterSource = await eda.sch_SourcePrimitiveComponent.get({ ...identity, designator: "R1" });
const jlceda = await eda.sch_Netlist.getNetlist("JLCEDA");

return {
  info,
  identity,
  primitiveId: before.value.primitiveId,
  beforeName: before.value.properties.Name,
  updateAttribute,
  persist,
  consistent,
  afterName: afterSource.ok ? afterSource.value.properties.Name : null,
  afterSource,
  jlceda,
};
