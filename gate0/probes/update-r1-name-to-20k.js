// Gate 0 candidate change: only R1's displayed value (business property Name)
// changes from 10k to 20k. Replace the complete business property table, as
// required by the official SCH_SourcePrimitiveComponent.update contract.
const projectId = "055e4042127e2a8a7c430441386c94de8805c2b2e72b5bc92683c1d83ebbe572";
const identity = { projectId, schematicName: "Schematic1", pageName: "P1" };
const primitiveId = "94e89dd6ddbe3bd1"; // R1 in the v1 project

const reserved = new Set([
  "Symbol", "SymbolName", "Device", "DeviceName", "Devices",
  "Footprint", "FootprintName", "Footprints", "Unique ID",
]);

const before = await eda.sch_SourcePrimitiveComponent.get({ ...identity, primitiveId });
if (!before.ok || before.value.properties.Name !== "10k") {
  return { step: "precondition_failed", before };
}

const originalProperties = before.value.properties;
const submittedProperties = { ...originalProperties };
for (const key of reserved) delete submittedProperties[key];
submittedProperties.Name = "20k";

const update = await eda.sch_SourcePrimitiveComponent.update({
  ...identity,
  primitiveId,
  properties: submittedProperties,
});

// Two independent convergence paths: disk persistence and canvas recomputation.
const persist = await eda.sch_SourceDocument.waitForPersistReady({
  projectId,
  timeoutMs: 30000,
});
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });

const afterSource = await eda.sch_SourcePrimitiveComponent.get({ ...identity, primitiveId });
const jlceda = await eda.sch_Netlist.getNetlist("JLCEDA");
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();

return {
  identity,
  primitiveId,
  originalProperties,
  submittedProperties,
  update,
  persist,
  consistent,
  afterSource,
  info,
  jlceda,
};
