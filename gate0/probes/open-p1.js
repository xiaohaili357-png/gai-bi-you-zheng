// Read-only probe: inspect document state, then ask the official editor API
// to open the Schematic1/P1 page. This file is passed to lceda-pro invoke
// with --code-file and runs inside the editor command space.
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
const before = await eda.dmt_SelectControl.getCurrentDocumentInfo();

const page = pages[0];
const tabId = page
  ? await eda.dmt_EditorControl.openDocument(page.uuid)
  : null;
const ready = tabId
  ? await eda.dmt_EditorControl.waitForDocumentReady(tabId, 10000)
  : null;
const after = await eda.dmt_SelectControl.getCurrentDocumentInfo();

return { pages, before, page, tabId, ready, after };
