// W5 missing-target-field probe. Run only inside gate0/w5-removed-r1.
// Official API: SCH_SourcePrimitiveComponent.remove. withWires=false is the default.
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const projectId = info.parentProjectUuid;
const identity = { projectId, schematicName: "Schematic1", pageName: "P1" };

const before = await eda.sch_SourcePrimitiveComponent.get({ ...identity, designator: "R1" });
if (!before.ok || before.value.properties.Name !== "20k") {
  return { step: "precondition_failed", before, info };
}

const removed = await eda.sch_SourcePrimitiveComponent.remove({
  ...identity,
  primitiveId: before.value.primitiveId,
  withWires: false,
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
  removed,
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
