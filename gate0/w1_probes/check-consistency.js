// Record the actual consistency-barrier result and the netlist tail.
const started = Date.now();
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
const wallMs = Date.now() - started;
const info = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const protel2 = await eda.sch_Netlist.getNetlist('Protel2');
const jlceda = await eda.sch_Netlist.getNetlist('JLCEDA');
const parsed = JSON.parse(jlceda);
const pinNets = {};
for (const c of Object.values(parsed.components || {})) {
  pinNets[c.props.Designator] = Object.fromEntries(
    Object.values(c.pinInfoMap || {}).map(p => [p.number, p.net])
  );
}
return {
  wallMs,
  consistent,
  info,
  pinNets,
  designRuleNets: Object.keys((parsed.designRule || {}).netRule || {}),
  protel2Tail: String(protel2 || '').slice(-700),
};
