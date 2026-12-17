// Web Worker: запускає Python через py-core.js. Протокол: {id, op, args} -> {id, ok, result | error};
// проміжні {progress: {stage, detail}}. Див. ARCHITECTURE §1.
importScripts("py-core.js");
const progress = (stage, detail) => self.postMessage({progress: {stage, detail}});

self.onmessage = async (ev) => {
  const {id, op, args} = ev.data;
  try {
    const result = op === "init" ? await self.SMGNCore.init(args.base, progress, "воркер") : self.SMGNCore.call(op, args || {});
    self.postMessage({id, ok: true, result});
  } catch (e) {
    self.postMessage({id, ok: false, error: String(e && e.message || e)});
  }
};
