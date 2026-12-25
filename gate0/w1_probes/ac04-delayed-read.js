// AC-04: keep a real netlist read pending longer than the CLI invocation
// budget. The CLI is documented to give up with REQUEST_TIMEOUT and to keep
// the code running without delivering a late result. TEST-ONLY probe.
await new Promise((resolve) => setTimeout(resolve, 2000));
const jlceda = await eda.sch_Netlist.getNetlist("JLCEDA");
return { lateResult: true, jlceda };
