const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("armyBuilder", {
  request: async (method, params) => {
    const envelope = await ipcRenderer.invoke("army:request", method, params);
    if (!envelope || !envelope.ok) {
      throw new Error((envelope && envelope.error) || "Backend request failed.");
    }
    return envelope.result;
  },
});
