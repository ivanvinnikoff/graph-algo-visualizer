// Віддача файлу: звичайне завантаження браузера (Blob + <a download>). Standalone-збірка, ARCHITECTURE §13.
// data: рядок | Blob | Uint8Array/ArrayBuffer. Тип береться з розширення імені, якщо data — не Blob.
const TYPES = {svg: "image/svg+xml", png: "image/png", json: "application/json", html: "text/html", zip: "application/zip"};

export function save(filename, data) {
  const ext = (filename.split(".").pop() || "").toLowerCase();
  const blob = data instanceof Blob ? data
    : new Blob([data], {type: (TYPES[ext] || "application/octet-stream") + (typeof data === "string" ? ";charset=utf-8" : "")});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename; a.rel = "noopener"; a.style.display = "none";
  document.body.append(a); a.click(); a.remove();
  // Firefox/Safari читають URL асинхронно — звільняємо пізніше.
  setTimeout(() => URL.revokeObjectURL(url), 60000);
  return Promise.resolve({status: "saved"});
}

export async function copyText(text) { await navigator.clipboard.writeText(text); }
