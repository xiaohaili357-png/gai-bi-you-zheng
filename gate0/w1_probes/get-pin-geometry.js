// Read-only diagnosis for W1: inspect actual pin geometry of the three parts.
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const projectId = info.parentProjectUuid;
const identity = { projectId, schematicName: 'Schematic1', pageName: 'P1' };

const out = {};
for (const primitiveId of [
  '94e89dd6ddbe3bd1', // R1
  'f3ff2aa30334dd99', // R2
  '4e26be79781ba62f', // TP1
]) {
  const r = await eda.sch_SourcePin.getGeometry({ ...identity, primitiveId });
  if (!r.ok) throw new Error(`${primitiveId}: ${r.error.code}: ${r.error.message}`);
  out[primitiveId] = r.value;
}
return out;
