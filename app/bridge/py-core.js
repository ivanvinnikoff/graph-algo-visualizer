// Ядро запуску Python (класичний скрипт): працює і у Web Worker (importScripts), і в основному потоці (<script>).
// Pyodide береться з власних файлів сайту (vendor/pyodide/, копія npm-пакета pyodide@0.28.3), без CDN:
// збірка працює на будь-якому статичному хостингу (GitHub Pages) і офлайн. Див. ARCHITECTURE §1, §13.
(function (G) {
  const PYODIDE_VERSION = "0.28.3";
  let py = null;

  // fetch з прогресом (байти), для великих файлів ядра
  async function fetchBytes(url, label, progress) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(label + ": HTTP " + r.status);
    const total = +r.headers.get("Content-Length") || 0;
    if (!r.body || !r.body.getReader) return new Uint8Array(await r.arrayBuffer());
    const reader = r.body.getReader(), chunks = [];
    let got = 0, last = 0;
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      chunks.push(value); got += value.length;
      if (got - last > 512 * 1024) { last = got; progress("download", `${label}: ${(got / 1048576).toFixed(1)}${total ? " з " + (total / 1048576).toFixed(1) : ""} МБ`); }
    }
    const out = new Uint8Array(got); let p = 0;
    for (const c of chunks) { out.set(c, p); p += c.length; }
    return out;
  }

  async function init(base, progress, where) {
    const local = new URL("../vendor/pyodide/", base).href;
    const violations = [];
    const onViolation = (e) => violations.push((e.violatedDirective || e.effectiveDirective) + " → " + e.blockedURI);
    G.addEventListener && G.addEventListener("securitypolicyviolation", onViolation);
    try {
      progress("pyodide", `Pyodide ${PYODIDE_VERSION} (${where}): ядро з vendor/pyodide`);
      if (typeof G.loadPyodide !== "function") {
        if (typeof G.importScripts === "function") G.importScripts(local + "pyodide.js");
        else await new Promise((res, rej) => {
          const s = document.createElement("script"); s.src = local + "pyodide.js";
          s.onload = res; s.onerror = () => rej(new Error("pyodide.js не завантажився")); document.head.append(s);
        });
      }
      // великі файли качаємо самі (з прогресом для сторожового таймера 25 с) і віддаємо Pyodide через підміну fetch
      const wasm = await fetchBytes(local + "pyodide.asm.wasm", "pyodide.asm.wasm", progress);
      const zip = await fetchBytes(local + "python_stdlib.zip", "python_stdlib.zip", progress);
      const served = {[local + "python_stdlib.zip"]: [zip, "application/zip"], [local + "pyodide.asm.wasm"]: [wasm, "application/wasm"]};
      const orig = G.fetch.bind(G);
      G.fetch = (url, opts) => { const hit = served[String(url)]; return hit ? Promise.resolve(new Response(hit[0], {headers: {"Content-Type": hit[1]}})) : orig(url, opts); };
      progress("pyodide", "Запуск інтерпретатора");
      py = await G.loadPyodide({indexURL: local});
      progress("manifest", "Пакет smgn з manifest.json");
      const mr = await fetch(new URL("manifest.json", base).href, {cache: "no-cache"});
      if (!mr.ok) throw new Error("manifest.json: HTTP " + mr.status);
      const manifest = await mr.json();
      const root = "/home/pyodide/";
      for (const [rel, text] of Object.entries(manifest.files)) {
        py.FS.mkdirTree((root + rel).replace(/\/[^/]*$/, ""));
        py.FS.writeFile(root + rel, text);
      }
      progress("import", "Імпорт smgn.api");
      py.runPython(`import sys\nif "/home/pyodide" not in sys.path: sys.path.insert(0, "/home/pyodide")\nimport smgn.api`);
      const r = call("init", {});
      r.pyodide = {version: PYODIDE_VERSION, source: "local", where};
      return r;
    } catch (e) {
      const msg = String(e && e.message || e);
      throw new Error(violations.length ? msg + " (CSP: " + violations.slice(0, 3).join("; ") + ")" : msg);
    } finally {
      G.removeEventListener && G.removeEventListener("securitypolicyviolation", onViolation);
    }
  }

  function call(op, args) {
    const api = py.pyimport("smgn.api");
    const out = api.handle(op, JSON.stringify(args));
    api.destroy();
    return JSON.parse(out);
  }

  G.SMGNCore = {init, call, version: PYODIDE_VERSION};
})(typeof self !== "undefined" ? self : globalThis);
