const wires = await eda.sch_PrimitiveWire.getAll();
return wires
  .map((w) => ({
    id: w.getState_PrimitiveId(),
    net: w.getState_Net(),
    line: w.getState_Line(),
    color: w.getState_Color(),
    lineWidth: w.getState_LineWidth(),
    lineType: w.getState_LineType(),
  }))
  .sort((a, b) => String(a.id).localeCompare(String(b.id)));
