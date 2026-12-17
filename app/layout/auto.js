// Автоматична розкладка: коло в порядку вершин (координати 0..1).
export function circle(ids) {
  const n = ids.length, pos = {};
  ids.forEach((id, i) => {
    const a = -Math.PI / 2 + (2 * Math.PI * i) / Math.max(n, 1);
    pos[id] = n === 1 ? [0.5, 0.5] : [0.5 + 0.5 * Math.cos(a), 0.5 + 0.5 * Math.sin(a)];
  });
  return pos;
}
