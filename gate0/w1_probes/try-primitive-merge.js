// W1 negative case AC-02 attempt using the editor-level primitive API.
// It is documented to merge same-net groups at landing points. We try to
// join TP1 (DIV_MID) to the VIN wire end with a routed wire. TEST-ONLY.
const wire = await eda.sch_PrimitiveWire.create(
  [560, 270, 620, 270, 620, 500, 280, 500, 280, 440],
);
return {
  primitiveId: wire.getState_PrimitiveId(),
  net: wire.getState_Net(),
};
