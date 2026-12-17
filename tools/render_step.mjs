// Рендер кроку траси в SVG без браузера (той самий код, що й у застосунку).
// node tools/render_step.mjs trace.json <крок> [examples.json <ключ прикладу>] > step.svg
import {readFileSync} from "node:fs";
import {Theme} from "../app/theme/theme.js";
import {LayoutStore} from "../app/layout/layout-store.js";
import {renderStep} from "../app/render/compose.js";
import {svgForExport} from "../app/export/svg.js";

const [file, i = "0", exFile, exKey] = process.argv.slice(2);
const trace = JSON.parse(readFileSync(file, "utf8"));
const theme = new Theme(JSON.parse(readFileSync(new URL("../app/theme/lecture.json", import.meta.url), "utf8")));
const ex = exFile ? JSON.parse(readFileSync(exFile, "utf8"))[exKey] : null;
const layout = new LayoutStore();
layout.load(trace.input, ex && ex.positions, ex && ex.layouts);
layout.place(trace);
process.stdout.write(svgForExport(renderStep(trace.steps[+i], {theme, layout}).svg));
