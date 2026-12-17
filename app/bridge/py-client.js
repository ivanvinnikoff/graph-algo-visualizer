// Promise-API до Python: init / parse / run.
// Порядок запуску: 1) Web Worker; 2) якщо воркер не стартував або завис — основний потік.
// Кожна спроба має сторожовий таймер, що скидається на кожному повідомленні про прогрес:
// STALL_MS без прогресу — спроба провалена. Тож замість вічного спінера буде помилка з причиною.
const STALL_MS = 25000;

class WorkerBackend {
  constructor(url, onProgress) {
    this.worker = new Worker(url);
    this.pending = new Map(); this.seq = 0; this.onProgress = onProgress;
    this.worker.onmessage = (ev) => {
      const m = ev.data;
      if (m.progress) { this.onProgress(m.progress); return; }
      const p = this.pending.get(m.id); if (!p) return;
      this.pending.delete(m.id);
      m.ok ? p.resolve(m.result) : p.reject(new Error(m.error));
    };
    this.worker.onerror = (e) => { e.preventDefault && e.preventDefault(); this.failAll(new Error("воркер: " + (e.message || "скрипт не завантажився"))); };
    this.worker.onmessageerror = () => this.failAll(new Error("воркер: повідомлення не прочиталось"));
  }
  failAll(err) { for (const p of this.pending.values()) p.reject(err); this.pending.clear(); }
  call(op, args) {
    const id = ++this.seq;
    return new Promise((resolve, reject) => { this.pending.set(id, {resolve, reject}); this.worker.postMessage({id, op, args}); });
  }
  stop() { this.worker.terminate(); this.failAll(new Error("зупинено")); }
}

class MainThreadBackend {
  constructor(coreUrl, onProgress) { this.coreUrl = coreUrl; this.onProgress = onProgress; }
  async call(op, args) {
    if (op === "init") {
      if (!window.SMGNCore) await new Promise((res, rej) => {
        const s = document.createElement("script"); s.src = this.coreUrl;
        s.onload = res; s.onerror = () => rej(new Error("py-core.js не завантажився")); document.head.append(s);
      });
      return window.SMGNCore.init(args.base, (stage, detail) => this.onProgress({stage, detail}), "основний потік");
    }
    return window.SMGNCore.call(op, args || {});
  }
  stop() {}
}

function withStall(promise, onProgressHook, label) {
  return new Promise((resolve, reject) => {
    let timer;
    const arm = () => { clearTimeout(timer); timer = setTimeout(() => reject(new Error(`${label}: ${STALL_MS / 1000} с без жодного прогресу`)), STALL_MS); };
    onProgressHook(arm); arm();
    promise.then((v) => { clearTimeout(timer); resolve(v); }, (e) => { clearTimeout(timer); reject(e); });
  });
}

export class PyClient {
  constructor(bridgeUrl, onProgress) { this.bridgeUrl = bridgeUrl; this.onProgress = onProgress || (() => {}); this.backend = null; }

  async start(base) {
    const errors = [];
    const attempts = [
      ["воркер", (p) => new WorkerBackend(new URL("py-worker.js", this.bridgeUrl), p)],
      ["основний потік", (p) => new MainThreadBackend(new URL("py-core.js", this.bridgeUrl).href, p)],
    ];
    for (const [label, make] of attempts) {
      let tick = () => {};
      const progress = (p) => { tick(); this.onProgress(p); };
      let backend;
      try {
        backend = make(progress);
        const meta = await withStall(backend.call("init", {base}), (arm) => { tick = arm; }, label);
        this.backend = backend;
        meta.attempts = errors.slice();
        return meta;
      } catch (e) {
        errors.push(`${label}: ${e.message}`);
        this.onProgress({stage: "retry", detail: `Не вийшло (${label}): ${e.message}`});
        try { backend && backend.stop(); } catch { /* */ }
      }
    }
    throw new Error(errors.join(" | "));
  }

  async call(op, args) {
    const r = await this.backend.call(op, args);
    if (r && r.ok === false) throw Object.assign(new Error(r.error), {kind: r.kind});
    return r;
  }
}
