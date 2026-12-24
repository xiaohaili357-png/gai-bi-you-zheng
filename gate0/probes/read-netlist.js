const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
const jlceda = await eda.sch_Netlist.getNetlist('JLCEDA');
const protel2 = await eda.sch_Netlist.getNetlist('Protel2');
return { info, pages, jlceda, protel2 };
