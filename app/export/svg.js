// Експорт поточного кроку: SVG (самодостатній, стилі вже в атрибутах) і PNG (SVG → canvas).
export function svgForExport(svg) {
  return '<?xml version="1.0" encoding="UTF-8"?>\n' + svg
    .replace(/ data-[a-z-]+="[^"]*"/g, "").replace(/ style="cursor:grab"/g, "");
}

export function svgToPng(svg, w, h, scale = 2) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(new Blob([svg], {type: "image/svg+xml"}));
    const img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = Math.round(w * scale); c.height = Math.round(h * scale);
      const g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
      g.drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url);
      c.toBlob(b => b ? resolve(b) : reject(new Error("PNG не створено")), "image/png");
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("SVG не завантажився в зображення")); };
    img.src = url;
  });
}
