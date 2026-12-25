// W5 partial-response probe. Run only inside gate0/w5-empty-props.
// Official update docs: properties:{} clears all business properties.
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const projectId = info.parentProjectUuid;
const identity = { projectId, schematicName: "Schematic1", pageName: "P1" };

const before = await eda.sch_SourcePrimitiveComponent.get({ ...identity, designator: "R1" });
if (!before.ok || before.value.properties.Name !== "20k") {
  return { step: "precondition_failed", before, info };
}

const update = await eda.sch_SourcePrimitiveComponent.update({
  ...identity,
  primitiveId: before.value.primitiveId,
  properties: {},
});
const persist = await eda.sch_SourceDocument.waitForPersistReady({ projectId, timeoutMs: 30000 });
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
await new Promise((resolve) => setTimeout(resolve, 2000));

const afterSource = await eda.sch_SourcePrimitiveComponent.get({ ...identity, designator: "R1" });
const jlceda = await eda.sch_Netlist.getNetlist("JLCEDA");
const wires = await eda.sch_PrimitiveWire.getAll();

return {
  info,
  identity,
  before: before.value,
  update,
  persist,
  consistent,
  afterSource,
  jlceda,
  wires: wires.map((w) => ({
    id: w.getState_PrimitiveId(),
    net: w.getState_Net(),
    line: w.getState_Line(),
  })),
};
