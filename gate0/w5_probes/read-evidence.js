// Read-only follow-up: real netlist plus official WIRE groups after reopen.
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const jlceda = await eda.sch_Netlist.getNetlist("JLCEDA");
const wires = await eda.sch_PrimitiveWire.getAll();
return {
  info,
  jlceda,
  wires: wires.map((w) => ({
    id: w.getState_PrimitiveId(),
    net: w.getState_Net(),
    line: w.getState_Line(),
  })),
};
