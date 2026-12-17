// Тип панелі → рендерер. Єдина точка розширення ядра рендера (ARCHITECTURE §4.4).
import {graphRenderer} from "./panels/graph.js";
import {listRenderer} from "./panels/list.js";
import {tableRenderer} from "./panels/table.js";
import {varsRenderer, textRenderer} from "./panels/vars.js";

export const RENDERERS = {
  graph: graphRenderer, list: listRenderer, table: tableRenderer, matrix: tableRenderer,
  vars: varsRenderer, text: textRenderer,
};
