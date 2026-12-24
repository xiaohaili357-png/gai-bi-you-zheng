const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const projectId = info.parentProjectUuid;
const base = { projectId, schematicName: 'Schematic1', pageName: 'P1' };
const out = {};
for (const designator of ['R1', 'R2', 'TP1']) {
  out[designator] = await eda.sch_SourcePrimitiveComponent.get({ ...base, designator });
}
return out;
