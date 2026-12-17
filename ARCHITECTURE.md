# ARCHITECTURE.md — архітектура застосунку SMGN

Версія 2.9 (етап 4 + «Експорт ітерацій»). Є наскрізний каркас і всі алгоритми лаб 1–5: A1–A19: код лежить у файлах артефакту «SMGN — алгоритми на графах» (див. §12). Тут описано інтерфейси, формати й рішення.
Каталог алгоритмів, еталони й відкриті питання Q-01…Q-31 описано в `SPEC.md`. Номери A1…A19 і Q-xx нижче посилаються на нього.

Позначки: **[Р]** — рішення, яке фіксує цей документ; **[?]** — треба перевірити на етапі 3 (прототип).

---

## 0. Принципи

1. **Алгоритм не знає про рендер.** Він змінює модель і через Tracer ставить *смислові* стани (`frontier`, `thin`, `bottleneck`…). Кольори, товщину й пунктир визначає тема.
2. **Траса — це дані.** Запуск дає незмінну послідовність знімків (Memento) у JSON. Плеєр лише показує знімки, тому траса однаково працює в браузері, у pytest і після експорту у файл.
3. **Кожне рішення, якого лекція не фіксує, оформлено як точку вибору.** Правило вибору (ties, порядок дуг, вибір шляху, вибір операції) задається параметром. За замовчуванням стоїть правило лекції, а є також *сценарій* (явний список відповідей) і *ручний* режим. Тому будь-яка відповідь Івана на Q-xx — це зміна значення за замовчуванням, а не переписування ядра (див. §10).
4. **Ядро розширюється лише новими видами панелей або станів.** Новий алгоритм — це новий файл-плагін плюс еталонний тест.

Потік даних:

```
текст / CSV / вставка з Excel / .xlsx
        │  адаптер вводу (Python)
        ▼
   GraphInput ──► Graph ──► Algorithm.run(graph, params, tracer)
                                   │ ставить стани, commit()
                                   ▼
                          Trace (знімки, JSON) ──► Web Worker ──► JS-плеєр
                                                               ├─ рендер панелей (SVG)
                                                               ├─ тема (стан → стиль)
                                                               ├─ розкладка (спільна)
                                                               └─ експорт SVG/PNG/JSON
```

---

## 1. Структура файлів

Увесь застосунок — один багатофайловий артефакт. Python-пакет `smgn` лежить серед файлів артефакту, завантажувач копіює його у файлову систему Pyodide. Той самий пакет без змін запускається у CPython для pytest.

```
/                                   ← корінь артефакту (= корінь репозиторію)
├─ index.html                       розмітка оболонки, підключає app/main.js
├─ app/                             фронтенд, ванільний JS (ES-модулі), без збирача
│  ├─ main.js                       збирає застосунок, роздає залежності
│  ├─ bridge/
│  │  ├─ py-core.js                 запуск Pyodide з vendor/ + пакет smgn (спільний для воркера й основного потоку)
│  │  ├─ py-worker.js               Web Worker: importScripts(py-core.js)
│  │  └─ py-client.js               Promise-API init/parse/run; воркер → основний потік, таймаут без прогресу
│  ├─ store/
│  │  ├─ store.js                   спостережуваний стан застосунку (Observer)
│  │  └─ trace-store.js             материалізація знімків (keyframe + patch), LRU-кеш
│  ├─ player/
│  │  ├─ player.js                  контекст State-машини плеєра
│  │  └─ states.js                  Idle / Loading / Paused / Playing / AwaitingChoice
│  ├─ render/
│  │  ├─ compose.js                 обхід Composite-дерева панелей → один <svg>
│  │  ├─ panels/graph.js            граф: вершини, дуги, петлі, зустрічні дуги дугами
│  │  ├─ panels/matrix.js
│  │  ├─ panels/table.js
│  │  ├─ panels/list.js             черга / стек / множина / купа, вказівники (it)
│  │  ├─ panels/vars.js
│  │  ├─ panels/text.js
│  │  ├─ explain.js                 поле explain знімка → HTML (панель «Пояснення кроку» і документ експорту, §4.6)
│  │  └─ registry.js                тип панелі → рендерер (точка розширення)
│  ├─ theme/
│  │  ├─ theme.js                   стан(и) → стиль, пріоритети, CSS-змінні
│  │  ├─ lecture.json               тема «як на слайдах»
│  │  └─ contrast.json              тема для друку й дальтоніків (ч/б + штрихи)
│  ├─ layout/
│  │  ├─ layout-store.js            позиції за (група розкладки, id вершини)
│  │  ├─ auto.js                    коло / шари за BFS / дерево / сила (force)
│  │  └─ placement.js               розміщення вершин, що з'явились (merge/split/add)
│  ├─ ui/
│  │  ├─ input-panel.js             вставка тексту, файли, вибір варіанта з .xlsx
│  │  ├─ algo-picker.js             список алгоритмів з реєстру
│  │  ├─ params-form.js             форма зі схеми параметрів (§3.3)
│  │  ├─ choice-dialog.js           ручний вибір (шлях, вершина, операція)
│  │  └─ timeline.js                стрічка кроків, групи, режим «кадри / детально»
│  └─ export/
│     ├─ svg.js                     серіалізація поточного кроку
│     ├─ png.js                     SVG → canvas → PNG
│     ├─ iterations.js              «Експорт ітерацій»: один HTML-документ для друку / PDF (§8.2)
│     ├─ zip.js                     ZIP без стиснення: PNG вибраних кроків одним файлом (§8.2)
│     └─ deliver.js                 capability `downloads`, запасний варіант — «Копіювати»
├─ py/
│  ├─ manifest.json                 ВМІСТ усіх .py/.json пакета {шлях: текст} (генерується; див. §1 «Завантажувач»)
│  └─ smgn/
│     ├─ __init__.py
│     ├─ api.py                     точки входу для JS (JSON у / JSON з)
│     ├─ model/
│     │  ├─ graph.py                Graph, Vertex, Edge
│     │  ├─ ids.py                  id ребер, натуральне сортування імен, імена злитих вершин
│     │  └─ ops.py                  merge (етап 4, A11), split (етап 4, A15); reweight — пізніше
│     ├─ io/
│     │  ├─ grid.py                 спільне: текст або таблиця → сітка клітинок
│     │  ├─ matrix_text.py          матриця методички (00500700) і з роздільниками
│     │  ├─ labeled_matrix.py       матриця з підписами рядків і стовпців (Excel, Lab5)
│     │  ├─ edge_list.py            CSV / список ребер «u v w»
│     │  ├─ xlsx_min.py             мінімальний читач .xlsx на stdlib (zipfile + xml)
│     │  └─ detect.py               автовизначення формату, пошук блоків «Вар. N»
│     ├─ trace/
│     │  ├─ tracer.py               Tracer (Builder), групи, commit
│     │  ├─ scene.py                робоча сцена: панелі, які змінює алгоритм
│     │  ├─ panels.py               будівники панелей graph/matrix/table/list/vars/text
│     │  ├─ trace.py                Trace: keyframe + patch, materialize(i), to_json()
│     │  ├─ states.py               словник смислових станів (єдине джерело)
│     │  └─ schema/step.schema.json JSON Schema знімка (§4.4)
│     ├─ algo/
│     │  ├─ base.py                 Algorithm, AlgoMeta, Param, ChoicePoint, Result
│     │  ├─ registry.py             реєстр і декоратор @register
│     │  ├─ choice.py               Chooser: rule / script / manual (NeedChoice)
│     │  ├─ rules.py                іменовані правила (name_asc, fifo, lifo, dfs_name…)
│     │  ├─ shortest/               A1 dijkstra, A2 bellman_ford, A3 floyd_warshall,
│     │  │                          A4 matrix_mult, A5 johnson, common.py (∞, матриця ваг, дуги, порядок дуг)
│     │  ├─ kshortest/              A6 k_shortest (купа масивів / купа елементів), A7 yen,
│     │  │                          common.py (Path, підписи шляхів, дуги вершини)
│     │  ├─ widest/                 A8 container (widest_container), A9 buckets (widest_buckets),
│     │  │                          A10 binheap (widest_binheap), engine.py (каркас max-min Дейкстри), common.py
│     │  ├─ stwidest/               A11 kp_undirected, A12 kp_directed, A13 st_connectivity,
│     │  │                          common.py (s/t, медіана, імена ребер, атрибути hidden / show_states)
│     │  └─ flow/                   A14 ford_fulkerson, A15 edmonds_karp, A16 dinic, engine.py
│     │                             (каркас «шлях, що збільшує»), common.py (залишкова мережа Residual,
│     │                             DFS/BFS, панелі G і G_f); A17 push_relabel, A18 relabel_to_front,
│     │                             A19 highest_label, preflow.py (Preflow: h, e, push/relabel; каркас
│     │                             PushRelabelBase: проходи-кадри, розрядка, панелі) — етап 4
│     └─ examples/                  еталонні графи лекцій (G5, G4, G-Flow…) + позиції як на слайдах
├─ tests/                           pytest (у артефакт не потрапляє)
│  ├─ conftest.py
│  ├─ golden/                       еталони зі SPEC.md як Python-дані, один файл на алгоритм
│  ├─ views.py                      «проєкції» траси для порівняння з еталоном
│  ├─ test_io_*.py                  адаптери (зокрема Lab5_1.xlsx, Lab5_2.xlsx)
│  ├─ test_a01_dijkstra.py … test_a19_highest_label.py
│  ├─ test_trace_schema.py          кожен знімок кожної траси проходить JSON Schema
│  └─ test_invariants.py            перехресні перевірки між алгоритмами
├─ tools/
│  ├─ build_manifest.py             оновлює py/manifest.json перед публікацією
│  ├─ build_stdlib_json.py          python_stdlib.zip → vendor/pyodide/python_stdlib.json (запасне ядро)
│  └─ render_step.mjs               рендер кроку траси в SVG у node (той самий код рендера)
├─ vendor/pyodide/                  запасне ядро Pyodide 0.28.3: pyodide.js, pyodide.asm.js, pyodide.asm.wasm,
│                                   pyodide-lock.json, python_stdlib.json (stdlib як JSON, бо .zip не віддається)
├─ SPEC.md
└─ ARCHITECTURE.md
```

**Завантажувач Pyodide [Р] (етап 3, виправлено 2026-12-10).** Ядро Pyodide 0.28.3 береться **лише з файлів артефакту** (`vendor/pyodide/`). jsdelivr не використовується.

*Чому не CDN.* Політика артефакту (CSP сторінки й воркера, прочитана в емуляторі переглядача) дозволяє `script-src https://cdn.jsdelivr.net/pyodide/`, але `connect-src` — лише `'self' blob:` і шрифти Google. Тому `pyodide.js` з CDN завантажується, а `fetch` за `pyodide.asm.wasm`, `pyodide-lock.json` і stdlib блокується. `loadPyodide` у такому разі **не кидає помилку, а зависає**. Саме це бачив Іван: понад 5 хв «Завантаження Pyodide з jsdelivr», порожній список алгоритмів. `worker-src 'self' blob:` дозволяє воркер з власного файлу.

*Як працює зараз.*
- `app/bridge/py-core.js` — класичний скрипт, однаковий для воркера (`importScripts`) і для основного потоку (`<script>`). Він сам качає `pyodide.asm.wasm` і `python_stdlib.json` з прогресом у МБ, збирає з JSON zip (метод store, CRC32) і віддає обидва файли Pyodide через підміну `fetch` лише для цих двох адрес. Далі запускає `loadPyodide({indexURL: vendor/pyodide/})`, записує пакет з `py/manifest.json` у `/home/pyodide/` і імпортує `smgn.api`. Порушення CSP (`securitypolicyviolation`) додаються до тексту помилки.
- `app/bridge/py-client.js` — ланцюжок спроб: **1) Web Worker → 2) основний потік**. Кожна спроба має сторожовий таймер: 25 с без жодного повідомлення про прогрес означає провал. Тоді воркер зупиняється і пробується наступний варіант. Якщо обидва не вдалися, сторінка показує текст помилки з причинами обох спроб і кнопку «Спробувати ще раз» замість вічного спінера. Кнопка «Побудувати трасу» неактивна, доки Python не готовий.
- Шапка показує, де працює Python: «воркер» або «основний потік».

Перевірено в емуляторі: звичайний запуск у воркері триває ≈2 с; зі штучно завислим воркером через 25 с вмикається основний потік, і траса будується.

*Обмеження сервісу артефактів.* Файли `.zip` і `.py` він не віддає (HTTP 415). Тому:
- `py/manifest.json` містить **вміст** файлів пакета (`{"package", "files": {шлях: текст}}`). Окремі `.py` теж лежать в артефакті, для pytest і наступних чатів. Після зміни Python-коду треба запустити `python3 tools/build_manifest.py`;
- stdlib лежить як `vendor/pyodide/python_stdlib.json` (535 файлів, 9,5 МБ).

Перший запуск качає ≈18 МБ з артефакту, далі файли бере кеш браузера.

**Протокол воркера** (JSON-повідомлення, `id` для зіставлення відповіді):

| Запит | Відповідь |
|---|---|
| `{op:"init"}` | `{ready:true, algorithms:[AlgoMeta…], states:{…словник…}}` |
| `{op:"parse", format:"auto"\|…, text?, bytes?}` | `{inputs:[GraphInput…], warnings:[…]}` (кілька, якщо у файлі кілька варіантів) |
| `{op:"run", algo, graph, params, answers:[…]}` | `{trace}` або `{trace, pending_choice}` (§3.4) |

---

## 2. Модель графа і адаптери вводу

### 2.1. Graph (Python, `model/graph.py`)

```
Graph
  directed: bool
  vertices: dict[VId, Vertex]       # порядок вставки = «порядок вершин» за замовчуванням
  edges:    dict[EId, Edge]
  meta:     dict                    # name, source_hint, sink_hint, variant, origin
  out(u) / inn(u) / incident(u)     # індекси суміжності, оновлюються самі
  edge_between(u, v) -> Edge | None
  add_vertex / remove_vertex / add_edge / remove_edge
  copy() -> Graph                   # алгоритми, що змінюють граф, працюють з копією

Vertex: id: str, label: str, attrs: dict      # attrs довільні: L, h, e, count, cap, level…
Edge:   id: str, u: str, v: str, attrs: dict   # attrs довільні: w, c, f, cf, bucket, thin…
```

- **Id вершин — рядки** (`"1"`, `"a"`, `"s"`). Порядок «за іменем» — натуральний: `2 < 10`, `a < b`, `s` і `t` не мають особливого місця. Правило задається параметром (§3.3).
- **Id ребер [Р]:** орієнтоване — `"u>v"`, неорієнтоване — `"u-v"` (кінці впорядковано за порядком вершин). Паралельні ребра отримують суфікс `#2`, `#3`. Зустрічні дуги (`a>c` і `c>a` у G-Flow, багато пар у Lab5_1) — два різні ребра. У залишковій мережі на кожну впорядковану пару є одна дуга `u>v` з `cf`, як у формулі лекції c_f(u,v)=c−f+f(v,u).
- **Злиття (KP) [Р]:** `merge(ids, combine="max") -> VId`. Нова вершина має id `"m:" + ",".join(members)` і атрибут `members`. Підпис — склейка імен (`ad`, `bce`), якщо всі імена однолітерні (як у лекції), інакше `{1,2}`. Простий id без префікса зіткнувся б із числовими іменами: злиття 1 і 2 дало б `12`, а вершина 12 уже є в мережі_2. Петлі видаляються, з паралельних ребер лишається одне з `combine(w)` і атрибутом `members` (ребра-джерела).
- **Як зроблено (етап 4, A11):** `model/ops.py: merge(graph, a, b, order, labels, combine=max)` зливає дві вершини неорієнтованого графа і повертає `(id, петлі, [(нове ребро, старі ребра)])`. Нове ребро має атрибут `members` (вихідні ребра) і `ord` (найменший порядковий номер у вводі, для рангу). Стягування множини ребер — послідовні `merge` у порядку (вага, порядок у вводі); кожне дає подію `merge_vertices` (`from`, `into`), зниклі ребра — `remove_edge` з `reason` («стягнуто» / «петля після стягування»), злиті паралельні — `add_edge` з `from`.
- **Розщеплення (A15) [Р]:** `split(v, cap) -> (v_in, v_out)`. Id: `v:in` і `v:out`, підписи `v′` і `v″`. Вхідні дуги йдуть у `v:in`, вихідні — з `v:out`, додається дуга `v:in>v:out` з `c=cap`.
- **Як зроблено (етап 4, A15):** `model/ops.py: split(graph, v, cap, key="w") -> (новий граф, v_in, v_out, {старий id дуги: новий}, id дуги v_in>v_out)`. Граф будується заново, щоб v′ і v″ стали на місце v у порядку вершин (від нього залежить порядок сусідів `input`); вершини мають атрибут `split_of`, внутрішня дуга — `vertex_cap`. У трасі — події `split_vertex` (`from`, `into`) і `add_vertex` з `hint` (`near: [v]`, `dx: ∓0.09`), за якими `layout-store.place()` ставить v′ і v″ обабіч v.
- **Додавання вершини (A5):** id нової вершини — параметр (у лекції `5`, тобто n+1 для числових імен). Tracer перевіряє, що id не зайнятий.

### 2.2. GraphInput — результат адаптера

```
GraphInput
  vertices: [VId…]            # у порядку появи
  edges:   [(u, v, value)…]   # value: int | float | "inf"
  directed_hint: bool | None  # None — вирішує користувач; симетрична матриця → підказка «неор.» (Q-01)
  source_hint, sink_hint      # 's'/'t' з підписів Lab5, інакше None
  variant: str | None         # «Вар. 3», якщо джерело містило кілька варіантів
  origin: {format, sheet?, cell_range?}
  warnings: [str]
```

Перетворення `GraphInput → Graph` робить окрема функція з параметрами користувача: орієнтованість, роль значення (`w` чи `c`) і що означає 0 (за замовчуванням «немає ребра»; для матриці відстаней «немає ребра» позначає `inf`).

### 2.3. Адаптери (`io/`)

Усі адаптери спершу зводять ввід до **сітки клітинок** (`grid.py`: список рядків, клітинка — рядок або порожньо), а потім розпізнають її. Тому вставка з Excel (TSV), CSV і `.xlsx` проходять однаковий розбір.

| Формат | Як розпізнати | Правила |
|---|---|---|
| **Матриця методички** (табл. 1.2) | n рядків з n цифр без роздільників | кожна цифра — вага, `0` — немає ребра; діагональ ігнорується |
| **Матриця з роздільниками** | n×n токенів, роздільник — пробіл, `,`, `;` або таб | числа зі знаком і більші за 9; `inf`, `∞`, `-` = ∞; порожня клітинка = 0 |
| **Матриця з підписами** (Lab5_1, Lab5_2, вставка з Excel) | перший рядок і перший стовпець — імена | матриця може бути **прямокутною**: у Lab5 рядки `s,a…g` (або `s,1…25`), стовпці `a…g,t` (або `1…25,t`). Вершини — об'єднання підписів у порядку «рядки, потім нові стовпці» → `s,a,…,g,t`. Порожня клітинка й `0` = немає дуги. Мітка `s`/`t` у підписах заповнює `source_hint`/`sink_hint` (закриває другу частину Q-21) |
| **Кілька варіантів на аркуші** (Lab5_1: 6×4 блоки) | клітинки, що відповідають `^Вар\.?\s*(\d+\|No)$`, — лівий верхній кут блоку | блок — прямокутник до порожнього рядка й стовпця. Користувач обирає варіант зі списку |
| **Варіант на аркуш** (Lab5_2: аркуші `Лист1…Лист25`) | кожен аркуш — один блок | аркуш `Вар.No` (шаблон з `RAND()`) і клітинки-формули без збережених значень пропускаються з попередженням |
| **Список ребер** (CSV мережі_2, приклади лекцій) | 2–3 стовпці, необов'язковий заголовок | `u v [w]`, роздільники ті самі; без ваги — w=1 |
| **.xlsx-файл** | вміст ZIP з `xl/workbook.xml` | `xlsx_min.py`: лише stdlib (`zipfile`, `xml.etree`), читає sharedStrings і збережені значення клітинок. openpyxl не потрібен, а в Pyodide він не встановлений |

Перевірено на файлах проєкту: Lab5_1 — один аркуш, 24 блоки 9×9 з підписами, у вар. 1 — 45 дуг; Lab5_2 — 25 аркушів, 24 з них — варіанти 27×27 (у вар. 1 — 307 дуг), останній — шаблон з формулами. Ці числа стануть тестами адаптера (§7).

**Як зроблено (етап 4, лаба 5):** `io/labeled_matrix.py` — матриця з підписами з одного блоку (вставка з Excel): `is_labeled` (перший рядок і перший стовпець — імена, решта — числа або порожньо) підключено до автовизначення в `detect.py` перед перевіркою «n×n чисел»; формат `labeled` є і в списку форматів UI. Вершини — рядки, потім нові стовпці; кут `Вар. N` → `variant`; `s` / `t` → `source_hint` / `sink_hint`; обрізані редактором кінцеві таби доповнюються порожніми клітинками. Тест — блок вар. 1 з `Lab5_1.xlsx` (9 вершин, 45 дуг). Ще не зроблено: `xlsx_min.py` (читання файлу), кілька блоків на аркуші, вибір варіанта зі списку.

**Вставка з Excel.** Буфер обміну Excel — це TSV. Порожні клітинки дають порожні поля між табами, тому розбір «за роздільником» тут обов'язковий: злиття кількох табів в один зсунуло б стовпці.

---

## 3. Плагін-алгоритм і реєстр

### 3.1. Інтерфейс (Strategy)

```
class Algorithm:                         # algo/base.py
    meta: AlgoMeta
    params: list[Param]                  # схема параметрів (§3.3)
    choice_points: list[ChoicePoint]     # де саме алгоритм робить вибір (§3.4)

    def validate(self, graph, params) -> list[Problem]   # «потрібні невід'ємні ваги» тощо
    def run(self, graph, params, tracer) -> Result       # змінює копію графа, пише трасу

AlgoMeta
    id: "dinic"                 spec: "A16"
    title: "Алгоритм Дініца"    lab: 5     variants: [5,10,15,20]
    lecture: "лк11-12 с.12–15 (сл.93–96)"
    requires: {directed: True|False|None, weights: "any"|"nonneg"|"positive",
               source: bool, sink: bool}
    uses: ["A13"]               # підалгоритми (для документації і групування)
    example: "G-Flow"           # еталонний граф з examples/ для кнопки «Приклад з лекції»

Result
    summary: dict               # {"max_flow": 23} / {"dist": {...}} / {"width": 9}
    final_graph: Graph | None
```

### 3.2. Реєстр (Registry)

`@register` додає клас у `REGISTRY[id]`. `api.list_algorithms()` віддає JS метадані, схему параметрів і точки вибору всіх плагінів. Форма параметрів у UI будується зі схеми, тому новий алгоритм з'являється в інтерфейсі без змін у JS.

**Композиція [Р].** Алгоритм може викликати інший через реєстр усередині групи Tracer:

```
with tracer.group("bf", title="Беллман-Форд від 5", collapsed=True):
    REGISTRY["bellman_ford"].run(g5, {**bf_params, "source": "5"}, tracer)
```

Так влаштовані A5 (BF + V×Дейкстра), A7 (вкладена Дейкстра), A9 (A8 на кожній ітерації), A11/A12 (A13). Параметри підалгоритму пробрасуються з префіксом (`bf.edge_order`, `dijkstra.ties`).

**Як зроблено (етап 4, A5) [Р].** Підзапуск — `with tr.sub(prefix, title, share={id_дитини: (id_батька, заголовок)}, group=gid) as sub: REGISTRY[...]().run(g, params, sub)`. `SubTracer` має той самий інтерфейс, що й `Tracer`:
- власні панелі дитини отримують префікс id (`bf.T`, `dij3.Q`) і стають у слот `"@sub"` (`trace.tracer.SLOT`) композиції батька як `column`; без активного підзапуску слот зникає;
- спільні панелі (`share`, зазвичай граф `G`) на час підзапуску замінюються панеллю дитини під id батька, на виході батьківська панель повертається без змін;
- кадри дитини (`frame`) стають кроками рівня `frame_level` (за замовчуванням `detail`, Q-06), заголовок — «Беллман–Форд від 5 › Прохід 2»; крок має `group`;
- `layout()` дитини ігнорується, `event`/`record_choice` пробрасуються з префіксом.
У A5 параметри підалгоритмів поки що окремі ключі (`bf_edge_order`, `ties`), бо форма параметрів не знає префіксів.

### 3.3. Схема параметрів

```
Param
    key: "edge_order"            type: див. нижче
    label: "Порядок дуг у проході"
    default: <значення або ім'я правила>      lecture_default: True   # «як у лекції»
    question: "Q-04"             # якщо значення за замовчуванням — припущення
    help: "…"                    visible_if: {"mode": "detailed"}
```

| type | Значення | Приклади |
|---|---|---|
| `int`, `float`, `bool`, `text` | скаляр | k, гранулярність, «видаляти 0-вершини» |
| `enum` | одне з `options` | варіант множення (звичайний / покращений), тип стеку |
| `vertex` | id вершини; за замовчуванням `source_hint` / перша вершина | s, t |
| `vertex_map` | `{v: число}` | обмеження вершин A15: `{ "4": 40 }` |
| `order` | перестановка вершин або ребер, яку користувач редагує перетягуванням | порядок дуг BF (Q-04), початковий список L (A18) |
| `rule` | ім'я правила для точки вибору (§3.4) | `ties=name_asc`, `path=dfs_name` |
| `script` | список відповідей для точки вибору | шляхи ФФ зі слайда (Q-22), операції push-relabel (Q-26) |
| `buckets` | список меж корзин або формула s(p) | A9 (Q-15) |

### 3.4. Правила вибору: rule / script / manual

**Точка вибору** — місце, де алгоритм обирає один варіант з кількох допустимих: вершину з черги серед рівних, дугу для наступної релаксації, s-t-шлях, вершину й операцію в push-relabel, кандидата з B у Йєні тощо.

```
ChoicePoint
    id: "augmenting_path"        title: "Вибір s-t-шляху"
    rules: ["dfs_name", "bfs_name", "max_cap", "script", "manual"]
    default: "dfs_name"          question: "Q-22"

# у коді алгоритму:
path = tracer.choose("augmenting_path", options=all_paths_or_lazy, context=…)
```

`Chooser` (`algo/choice.py`) повертає варіант за правилом із параметра:

- **rule** — іменоване детерміноване правило з `rules.py` (`name_asc`, `insertion_fifo`, `insertion_lifo`, `dfs_name`, `bfs_name`, `first_found`, `fewest_edges`…). Правило може дати й *порядок* (наприклад, порядок дуг у проході BF), а не лише один елемент.
- **script** — наступна відповідь із заданого списку. Так еталонний тест задає рівно ті вибори, що на слайдах, навіть коли жодне просте правило їх не відтворює (Q-04, Q-22, Q-26). Якщо відповідь недопустима (наприклад, шлях не існує в G_f), запуск зупиняється з помилкою, що вказує номер кроку.
- **manual** — вибирає користувач. Модель **повторного запуску [Р]**: `run(graph, params, answers)` — чиста функція. Коли `manual`-точці бракує відповіді, Chooser кидає `NeedChoice(request)`. Tracer зберігає вже записані кроки, і воркер повертає `{trace, pending_choice}`. UI показує трасу до цього місця й діалог (варіанти підсвічено на графі, клік по вершинах або дугах). Після вибору JS запускає трасу знову з `answers + [вибір]`. Графи малі, тож повтор займає мілісекунди. Зате немає станів, що живуть між викликами Pyodide, повернення назад і зміна вибору тривіальні (`answers` обрізається), а результат відтворюється.

Кожен зроблений вибір пишеться в трасу (`choices`: точка, крок, варіанти, обране, ким — `rule`/`script`/`user`). Тому трасу з ручними виборами можна зберегти і програти ще раз як `script`.

**Як зроблено (етап 4, A17–A19):** точка вибору push-relabel — вершина для чергового проходу (`pr_next_vertex`), без загального `Chooser`: параметр `pr_rule` (`fifo` / `script`) і текст `script` (вершини через пробіл); вибір пишеться через `record_choice("pr_next_vertex", [], вершина, "script"|"rule:fifo")`. Операцію в межах проходу не обирають: прохід = [Relabel, якщо немає нижчого нащадка] + Push по нижчих нащадках у порядку сусідів (Q-26). A18 — `rtf_vertex` (порядок L, параметр `initial_order`), A19 — `hl_vertex` (`hl_tie`: `fifo` / `name`, Q-30).

**Як зроблено (етап 4, A14):** точка `augmenting_path` поки що без загального `Chooser`: параметр `path_rule` (`dfs` / `bfs` / `script`) і текстовий параметр `script` (шляхи через «;»), розбір — `flow/common.parse_paths`, перевірка шляху в G_f — `Residual.check_path` (помилка з номером ітерації). Вибір пишеться через `record_choice("augmenting_path", [], шлях, "rule"|"script")`. `manual` (`NeedChoice`) — ще ні.

**Ties** — теж точки вибору (`extract_tie`, `heap_tie`…). Тому відповідь на Q-03 зводиться до зміни `default`.

---

## 4. Tracer і формат знімка

### 4.1. Модель: сцена → знімки

Tracer тримає **робочу сцену** — дерево панелей (Composite), яке алгоритм змінює через будівники. Метод `commit()` фіксує поточну сцену як незмінний знімок (Memento). Алгоритм ніколи не будує знімок цілком: він лише змінює те, що змінилося, а все інше переходить у наступний знімок саме.

```
tr = Tracer(meta, params)

G  = tr.graph("G",  title="Transport network, G", directed=True, layout="main", from_graph=g,
              edge_label=lambda e: f"{e.attrs['f']}/{e.attrs['c']}")
Gf = tr.graph("Gf", title="Residual network, G_f", layout="main")
GL = tr.graph("GL", title="Level graph, G_L", layout="main",
              vertex_label=lambda v: str(v.attrs.get("level", "∞")))
tr.layout(row=["G", "Gf", "GL"], below=["vars", "paths"])   # компонування Composite

GL.vertex("a").attr(level=1).state("current")      # стани — лише зі словника §5
Gf.edge("a>b").remove(ghost=True)                  # у цьому кроці видно «привидом», далі зникає
Gf.edge("b>a").add(u="b", v="a", cf=12).state("reverse", "added")
G.edge("a>b").attr(f=12).changed("f")              # підсвітити змінену частину підпису
tr.vars(c_min=12, flow=12)
tr.list("paths").append("P₁ = s,a,b,t  f=12", ref=path_ref)

tr.commit("Фаза 1: P₁ = s,a,b,t, c_min = 12", level="frame", lecture="лк11-12 сл.94")
```

Правила сцени:

- **Перехідні стани.** Стани з позначкою `transient` у словнику (`current`, `examined`, `added`, `removed`, підсвітка `changed`) самі скидаються після `commit()`. Тривкі стани (`final`, `thin`, `reverse`…) лишаються, доки алгоритм їх не зніме.
- **Привиди.** `remove(ghost=True)` лишає елемент у *поточному* знімку зі станом `removed` (рендер малює його блідим пунктиром) і прибирає з наступного. Так видно, що саме зникло на кроці.
- **Групи.** `with tr.group(id, title, collapsed)` дає вкладеність кроків (фаза, ітерація, підзапуск). Під час підзапуску панелі батька лишаються в сцені, а дочірній алгоритм додає свої панелі з префіксом id (`bf.T`, `dij1.Q`). На виході з групи вони прибираються.
- **Рівень кроку:** `frame` — кадр лекції, `detail` — дрібний крок. Плеєр у режимі «як у лекції» показує лише `frame` (Q-02).
- **Будівники (етап 4, A17):** `badge(...)` і `label(...)` приймають і розмічений текст — список частин `[("h=1", True), ", e=0"]` (кортеж = текст + «змінено»); у знімку це масив сегментів `rich` (§4.4) — так у «h=…, e=…» червоною стає лише змінена висота, як на сл.103.
- **Будівники (етап 4):** `members(ids)` у вершини й ребра дає поле `members` знімка (склад злитої вершини, ребра-джерела; етап 4, лаба 4). `tr.graph`, `tr.list`, `tr.table`, `tr.matrix(id, title, rows, cols)` (`set_cells(values, changed=[(i,j)…])`, `set_cell`, `mark(i, j, *states)`), `tr.vars`. `label(text, changed=True)` у вершини й ребра дає підпис з червоною частиною (ω′ у Джонсоні).
- **Пояснення кроку (explain, §4.6):** `tr.explain(text, kind="text"|"formula"|"check"|"result"|"heading", indent=0…4)` додає рядок пояснення до наступного `commit()`; `text` — рядок або розмічений текст, як у `badge`/`label` (`[("L(d) = min(14; 9 + 2) = ", False), ("11", True)]` — «11» червоне). Рядки дрібних кроків потрапляють і в їхній `explain`, і в `explain` найближчого кадру `frame` (кадр пояснює все, що сталося від попереднього кадру; більше 80 рядків — початок скорочується з позначкою). Рядки підзапуску (`tr.sub`) лишаються в кроках підзапуску й у кадр батька не переносяться. `commit(..., explain=[…])` — те саме одним викликом. `caption` лишається коротким.
- **Ліміти:** `max_steps` (за замовчуванням 20 000) і `trace_level` (`detail` / `frame` / `result`). На мережі_2 з `result` пишеться лише фінальний знімок.

### 4.2. Зберігання: keyframe + patch [Р]

Повні знімки на кожному кроці не вміщаються в пам'ять. Оцінка для push-relabel на мережі_2: ~3000 кроків × 3 графи × ~600 дуг × ~60 Б ≈ 300 МБ. Тому Tracer відстежує «брудні» елементи і зберігає:

- **keyframe** — повний знімок кожні `K=50` кроків і там, де змінюється компонування панелей;
- **patch** — для решти кроків: `{panelId: merge-patch}` за RFC 7396 відносно попереднього кроку. Вершини й ребра лежать в об'єктах за id, тому merge-patch природно описує додавання, зміну і видалення (`null`).

**Етап 3:** пишуться лише повні знімки (`keyframe_every: 1`), `materialize(i)` повертає копію `steps[i]`. Інтерфейс уже той, що потрібен для patch-ів, тож їх можна додати без змін у споживачах. `trace-store.js` ще не створено: плеєр читає `trace.steps[i]` напряму.

`Trace.materialize(i)` (Python) і `trace-store.js` (JS) відновлюють повний знімок за алгоритмом «найближчий keyframe + patches» з LRU-кешем. **Логічний формат** — завжди повний знімок (§4.4): його бачать тести, рендер і експорт.

### 4.3. Файл траси (JSON)

```
{
  "format": "smgn-trace", "version": 1,
  "algorithm": {"id": "dinic", "spec": "A16", "title": "Алгоритм Дініца"},
  "input":  { …GraphJSON… },
  "params": { …усі параметри, з підставленими значеннями за замовчуванням… },
  "choices": [ {"point": "augmenting_path", "step": 4, "picked": ["s","a","b","t"], "by": "rule:dfs_name"} ],
  "groups": [ {"id": "ph1", "title": "Фаза 1", "parent": null, "collapsed": false} ],
  "keyframe_every": 50,
  "steps": [ <Step повний> | {"i": 7, "level": …, "caption": …, "patch": {"Gf": {…}}} ],
  "result": {"max_flow": 23},
  "pending_choice": null,
  "warnings": []
}
```

Цей самий файл користувач експортує й імпортує, тобто трасу можна відкрити без перерахунку. Окремий «файл проєкту» = `input` + `params` + `answers` + розкладка (§6).

### 4.4. JSON Schema знімка

Схема лежить у `py/smgn/trace/schema/step.schema.json`. Нижче — її повний текст (draft 2020-12). Списки станів у `enum` генеруються з `trace/states.py`, тому схема і словник не розходяться.

<!-- schema:step -->
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "smgn/step.schema.json",
  "title": "SMGN: знімок кроку (логічний, повний)",
  "$ref": "#/$defs/step",
  "$defs": {
    "id": {
      "type": "string",
      "minLength": 1
    },
    "ids": {
      "type": "array",
      "items": {
        "$ref": "#/$defs/id"
      }
    },
    "textState": {
      "enum": [
        "normal",
        "changed",
        "current",
        "muted",
        "emph",
        "error"
      ]
    },
    "segment": {
      "type": "object",
      "required": [
        "text"
      ],
      "additionalProperties": false,
      "properties": {
        "text": {
          "type": "string"
        },
        "state": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/textState"
          }
        }
      }
    },
    "rich": {
      "oneOf": [
        {
          "type": "string"
        },
        {
          "type": "array",
          "items": {
            "$ref": "#/$defs/segment"
          }
        }
      ]
    },
    "value": {
      "oneOf": [
        {
          "type": "number"
        },
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ]
    },
    "attrs": {
      "type": "object",
      "additionalProperties": {
        "type": [
          "number",
          "string",
          "boolean",
          "null",
          "array"
        ]
      }
    },
    "ref": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "panel"
      ],
      "properties": {
        "panel": {
          "$ref": "#/$defs/id"
        },
        "vertex": {
          "$ref": "#/$defs/id"
        },
        "edge": {
          "$ref": "#/$defs/id"
        },
        "path": {
          "$ref": "#/$defs/ids"
        },
        "cell": {
          "type": "array",
          "items": {
            "type": "integer"
          },
          "minItems": 2,
          "maxItems": 2
        }
      }
    },
    "vertexState": {
      "enum": [
        "unvisited",
        "frontier",
        "final",
        "partial",
        "current",
        "source",
        "sink",
        "overflow",
        "reached",
        "dead_end",
        "merged",
        "added",
        "removed",
        "hidden",
        "dim",
        "selected",
        "queued",
        "settled",
        "terminal",
        "idle"
      ]
    },
    "edgeState": {
      "enum": [
        "normal",
        "examined",
        "tree",
        "path",
        "path2",
        "path3",
        "augmenting",
        "bottleneck",
        "thin",
        "hidden",
        "removed",
        "reverse",
        "saturated",
        "dead",
        "added",
        "flow",
        "loop",
        "dim",
        "selected",
        "relaxed",
        "bucket1",
        "bucket2",
        "bucket3",
        "bucket4",
        "bucket5",
        "trial"
      ]
    },
    "cellState": {
      "enum": [
        "normal",
        "changed",
        "current",
        "pivot",
        "negative",
        "muted",
        "selected",
        "loop"
      ]
    },
    "itemState": {
      "enum": [
        "normal",
        "current",
        "added",
        "removed",
        "rejected",
        "loop",
        "head",
        "path",
        "path2",
        "path3",
        "muted"
      ]
    },
    "vertex": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "label": {
          "$ref": "#/$defs/rich"
        },
        "badge": {
          "$ref": "#/$defs/rich"
        },
        "state": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/vertexState"
          }
        },
        "attrs": {
          "$ref": "#/$defs/attrs"
        },
        "members": {
          "$ref": "#/$defs/ids"
        },
        "tip": {
          "type": "string"
        }
      }
    },
    "edge": {
      "type": "object",
      "required": [
        "u",
        "v"
      ],
      "additionalProperties": false,
      "properties": {
        "u": {
          "$ref": "#/$defs/id"
        },
        "v": {
          "$ref": "#/$defs/id"
        },
        "label": {
          "$ref": "#/$defs/rich"
        },
        "state": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/edgeState"
          }
        },
        "attrs": {
          "$ref": "#/$defs/attrs"
        },
        "members": {
          "$ref": "#/$defs/ids"
        },
        "tip": {
          "type": "string"
        }
      }
    },
    "cell": {
      "oneOf": [
        {
          "$ref": "#/$defs/value"
        },
        {
          "type": "object",
          "required": [
            "v"
          ],
          "additionalProperties": false,
          "properties": {
            "v": {
              "$ref": "#/$defs/value"
            },
            "state": {
              "type": "array",
              "items": {
                "$ref": "#/$defs/cellState"
              }
            },
            "ref": {
              "$ref": "#/$defs/ref"
            },
            "tip": {
              "type": "string"
            }
          }
        }
      ]
    },
    "item": {
      "type": "object",
      "required": [
        "text"
      ],
      "additionalProperties": false,
      "properties": {
        "text": {
          "$ref": "#/$defs/rich"
        },
        "key": {
          "type": [
            "number",
            "string"
          ]
        },
        "state": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/itemState"
          }
        },
        "ref": {
          "$ref": "#/$defs/ref"
        }
      }
    },
    "graphPanel": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "type",
        "id",
        "directed",
        "layout",
        "vertices",
        "edges"
      ],
      "properties": {
        "type": {
          "const": "graph"
        },
        "id": {
          "$ref": "#/$defs/id"
        },
        "title": {
          "type": "string"
        },
        "directed": {
          "type": "boolean"
        },
        "layout": {
          "$ref": "#/$defs/id"
        },
        "vertices": {
          "type": "object",
          "additionalProperties": {
            "$ref": "#/$defs/vertex"
          }
        },
        "edges": {
          "type": "object",
          "additionalProperties": {
            "$ref": "#/$defs/edge"
          }
        }
      }
    },
    "matrixPanel": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "type",
        "id",
        "rows",
        "cols",
        "cells"
      ],
      "properties": {
        "type": {
          "const": "matrix"
        },
        "id": {
          "$ref": "#/$defs/id"
        },
        "title": {
          "type": "string"
        },
        "rows": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "cols": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "cells": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/$defs/cell"
            }
          }
        }
      }
    },
    "tablePanel": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "type",
        "id",
        "columns",
        "rows"
      ],
      "properties": {
        "type": {
          "const": "table"
        },
        "id": {
          "$ref": "#/$defs/id"
        },
        "title": {
          "type": "string"
        },
        "orientation": {
          "enum": [
            "rows",
            "columns"
          ]
        },
        "columns": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/rich"
          }
        },
        "rows": {
          "type": "array",
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/$defs/cell"
            }
          }
        }
      }
    },
    "listPanel": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "type",
        "id",
        "kind",
        "items"
      ],
      "properties": {
        "type": {
          "const": "list"
        },
        "id": {
          "$ref": "#/$defs/id"
        },
        "title": {
          "type": "string"
        },
        "kind": {
          "enum": [
            "set",
            "queue",
            "stack",
            "heap",
            "sequence"
          ]
        },
        "items": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/item"
          }
        },
        "pointers": {
          "type": "object",
          "additionalProperties": {
            "type": "integer"
          }
        }
      }
    },
    "varsPanel": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "type",
        "id",
        "items"
      ],
      "properties": {
        "type": {
          "const": "vars"
        },
        "id": {
          "$ref": "#/$defs/id"
        },
        "title": {
          "type": "string"
        },
        "items": {
          "type": "array",
          "items": {
            "type": "object",
            "required": [
              "name",
              "value"
            ],
            "additionalProperties": false,
            "properties": {
              "name": {
                "type": "string"
              },
              "value": {
                "anyOf": [
                  {
                    "$ref": "#/$defs/value"
                  },
                  {
                    "$ref": "#/$defs/rich"
                  }
                ]
              },
              "state": {
                "type": "array",
                "items": {
                  "$ref": "#/$defs/textState"
                }
              }
            }
          }
        }
      }
    },
    "textPanel": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "type",
        "id",
        "text"
      ],
      "properties": {
        "type": {
          "const": "text"
        },
        "id": {
          "$ref": "#/$defs/id"
        },
        "text": {
          "$ref": "#/$defs/rich"
        }
      }
    },
    "container": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "type",
        "children"
      ],
      "properties": {
        "type": {
          "enum": [
            "row",
            "column",
            "tabs"
          ]
        },
        "id": {
          "$ref": "#/$defs/id"
        },
        "title": {
          "type": "string"
        },
        "children": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/panel"
          }
        }
      }
    },
    "panel": {
      "oneOf": [
        {
          "$ref": "#/$defs/container"
        },
        {
          "$ref": "#/$defs/graphPanel"
        },
        {
          "$ref": "#/$defs/matrixPanel"
        },
        {
          "$ref": "#/$defs/tablePanel"
        },
        {
          "$ref": "#/$defs/listPanel"
        },
        {
          "$ref": "#/$defs/varsPanel"
        },
        {
          "$ref": "#/$defs/textPanel"
        }
      ]
    },
    "event": {
      "type": "object",
      "required": [
        "op",
        "panel"
      ],
      "additionalProperties": false,
      "properties": {
        "op": {
          "enum": [
            "add_vertex",
            "remove_vertex",
            "hide_vertex",
            "show_vertex",
            "merge_vertices",
            "split_vertex",
            "add_edge",
            "remove_edge"
          ]
        },
        "panel": {
          "$ref": "#/$defs/id"
        },
        "id": {
          "$ref": "#/$defs/id"
        },
        "from": {
          "oneOf": [
            {
              "$ref": "#/$defs/id"
            },
            {
              "$ref": "#/$defs/ids"
            }
          ]
        },
        "into": {
          "oneOf": [
            {
              "$ref": "#/$defs/id"
            },
            {
              "$ref": "#/$defs/ids"
            }
          ]
        },
        "reason": {
          "type": "string"
        },
        "hint": {
          "type": "object",
          "additionalProperties": false,
          "properties": {
            "near": {
              "$ref": "#/$defs/ids"
            },
            "dx": {
              "type": "number"
            },
            "dy": {
              "type": "number"
            }
          }
        }
      }
    },
    "explainLine": {
      "type": "object",
      "required": [
        "text"
      ],
      "additionalProperties": false,
      "properties": {
        "text": {
          "$ref": "#/$defs/rich"
        },
        "kind": {
          "enum": [
            "text",
            "formula",
            "check",
            "result",
            "heading"
          ]
        },
        "indent": {
          "type": "integer",
          "minimum": 0,
          "maximum": 4
        }
      }
    },
    "step": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "i",
        "level",
        "caption",
        "panels"
      ],
      "properties": {
        "i": {
          "type": "integer",
          "minimum": 0
        },
        "level": {
          "enum": [
            "frame",
            "detail"
          ]
        },
        "group": {
          "type": [
            "string",
            "null"
          ]
        },
        "caption": {
          "type": "object",
          "required": [
            "text"
          ],
          "additionalProperties": false,
          "properties": {
            "title": {
              "type": "string"
            },
            "text": {
              "$ref": "#/$defs/rich"
            }
          }
        },
        "explain": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/explainLine"
          }
        },
        "lecture": {
          "type": "string"
        },
        "panels": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/panel"
          }
        },
        "events": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/event"
          }
        },
        "notes": {
          "type": "array",
          "items": {
            "type": "object",
            "required": [
              "text"
            ],
            "additionalProperties": false,
            "properties": {
              "q": {
                "type": "string",
                "pattern": "^Q-\\d{2}$"
              },
              "text": {
                "type": "string"
              }
            }
          }
        }
      }
    }
  }
}
```

Пояснення до схеми:

- **Composite.** `panels` — дерево: контейнери `row` / `column` / `tabs` містять листки `graph`, `matrix`, `table`, `list`, `vars`, `text`. Спеціальні панелі зі SPEC 0.3 — це конфігурації цих шести типів, а не нові типи:
  - `queue-set` → `list` (`kind: set|queue`);
  - `heap-of-arrays` → `table` з `orientation: "columns"` (кожен стовпець — масив вершини, порожні комірки `null`). Дані лишаються рядками (`rows[r]` — r-та комірка всіх масивів), `orientation` лише каже, що сутності таблиці — стовпці; рендер той самий. Так зроблено в A6: `columns = ["#", вершини в порядку голів]`, рядків k;
  - `container-queue` і `buckets` → `table`;
  - `sets` → `column` з кількох `list`;
  - двійкова купа (A10) → `list kind:"heap"` + `graph` з власною розкладкою-деревом (`layout: "heap"`);
  - `caption` — поле кроку.

  Якщо алгоритму справді потрібен новий вигляд, додається тип панелі: Python-будівник, гілка в схемі, рендерер у `app/render/registry.js`. Це єдиний дозволений шлях розширення ядра.
- **Граф у знімку змінюється довільно.** Набори `vertices` і `edges` у кожному знімку свої. `events` лише *пояснюють* зміну: рендер за ними анімує, а розкладка — розміщує нові вершини (§6). Стан графа повністю визначається `vertices` і `edges`, події можна ігнорувати.
- **Атрибути проти підписів.** `attrs` — сирі значення (для підказки при наведенні й для тестів). `label` і `badge` — те, що малюється, у тому вигляді, як пише лекція (`12/16`, `h(2)=−1`, `0`…`4`). Їх формує алгоритм, бо лише він знає, як підписано на слайді. Частини підпису можуть мати стан (`changed` — червоне число, як на слайдах).
- **Значення.** ∞ у клітинках і змінних — рядок `"inf"` (рендер показує `∞`). JSON не має нескінченності, а `1e999` небезпечне.
- **`ref`** пов'язує елемент списку, таблиці або змінної з вершиною, ребром чи шляхом на графі. Наведення на `P₁` у списку підсвічує шлях на всіх панелях.
- **`explain`** — детальне пояснення кроку (§4.6): масив рядків `{text: rich, kind?, indent?}`. `caption` — короткий підпис (як заголовок кадру на слайді), `explain` — що перевірялось, що змінилось і чому, з формулами й числами. Поле необов'язкове (старі траси .json без нього відкриваються), але в кожному кадрі `frame` еталонних трас воно непорожнє (тест `test_explain.py`).
- **`notes`** — позначки відкритих питань на кроці, наприклад «на слайді f=4, рахуємо 7 (Q-25)». Плеєр показує їх значком біля підпису.

### 4.5. Приклад простого знімка (A1, G5, крок 1)

<!-- example:step dijkstra-1 -->
```json
{
  "i": 1, "level": "frame", "group": null,
  "caption": {"title": "Крок 1", "text": "Вилучено a (L=0) — мітка постійна. Оновлено: b=1, c=9, d=14."},
  "lecture": "лк01-06 с.28",
  "panels": [{"type": "row", "children": [
    {"type": "graph", "id": "G", "title": "G", "directed": false, "layout": "main",
     "vertices": {
       "a": {"state": ["source", "final", "current"], "badge": "0"},
       "b": {"state": ["frontier"], "badge": [{"text": "1", "state": ["changed"]}]},
       "c": {"state": ["frontier"], "badge": [{"text": "9", "state": ["changed"]}]},
       "d": {"state": ["frontier"], "badge": [{"text": "14", "state": ["changed"]}]},
       "e": {"state": ["unvisited"], "badge": "∞"},
       "f": {"state": ["unvisited"], "badge": "∞"}
     },
     "edges": {
       "a-b": {"u": "a", "v": "b", "label": "1", "state": ["examined", "tree"]},
       "a-c": {"u": "a", "v": "c", "label": "9", "state": ["examined", "tree"]},
       "a-d": {"u": "a", "v": "d", "label": "14", "state": ["examined", "tree"]},
       "b-c": {"u": "b", "v": "c", "label": "10"},
       "b-e": {"u": "b", "v": "e", "label": "15"},
       "c-d": {"u": "c", "v": "d", "label": "2"},
       "c-e": {"u": "c", "v": "e", "label": "11"},
       "d-f": {"u": "d", "v": "f", "label": "9"},
       "e-f": {"u": "e", "v": "f", "label": "6"}
     }},
    {"type": "column", "children": [
      {"type": "list", "id": "Q", "title": "Черга", "kind": "set", "items": [
        {"text": "b", "key": 1, "ref": {"panel": "G", "vertex": "b"}},
        {"text": "c", "key": 9, "ref": {"panel": "G", "vertex": "c"}},
        {"text": "d", "key": 14, "ref": {"panel": "G", "vertex": "d"}}
      ]},
      {"type": "table", "id": "T", "title": "Мітки",
       "columns": ["", "a", "b", "c", "d", "e", "f"],
       "rows": [
         ["L", 0, {"v": 1, "state": ["changed"]}, {"v": 9, "state": ["changed"]}, {"v": 14, "state": ["changed"]}, "inf", "inf"],
         ["prev", null, "a", "a", "a", null, null]
       ]}
    ]}
  ]}]
}
```

### 4.6. Пояснення кроку (explain) [Р]

`step.explain` — список рядків; кожен рядок — `{"text": rich, "kind": …, "indent": 0…4}` (`kind` і `indent` необов'язкові, за замовчуванням `text` і 0):

| kind | Що це | Приклад (A1, G5) |
|---|---|---|
| `heading` | заголовок групи рядків (ітерація, вершина, фаза) | «Крок 2. Тимчасові мітки: L(b) = 1, L(c) = 9, L(d) = 14.» |
| `formula` | обчислення з числами; змінене значення — сегмент `changed` | «L(d) = min(L(d); L(c) + d(c,d)) = min(14; 9 + 2) = **11**; prev(d) = c» |
| `check` | перевірена умова і висновок | «min = 1 ⇒ вилучаємо b; L(b) = 1 — постійна» |
| `result` | підсумок алгоритму (обов'язково в останньому кадрі) | «Відстані: L(a) = 0, …, L(f) = 20» |
| `text` | звичайне речення | «Оновлено: e=16. Черга: {c, d, e}.» |

Правила змісту: позначення й формули — як у лекції (L_v = min(L_v; L_u + d_uv), L⁽ᵏ⁾ᵢⱼ = min(…), ω′(u,v) = ω(u,v) + h(u) − h(v), c_f(u,v) −= c_min, δf = min(e_u, c_f(u,v)), h_u = min h_v + 1 …) з посиланням на сторінку/слайд у першому кадрі; від'ємні доданки — у дужках («4 + (−5)»); кожне правило вибору (Q-xx), застосоване на кроці, називається явно. Що саме пояснює кожен алгоритм — SPEC §0.5.

Рендер: `app/render/explain.js` (`explainHtml`) — і для панелі «Пояснення кроку» під кадром, і для документа «Експорт ітерацій» (§8.2). `changed` — червоний жирний, `check`/`result` мають мітку «Перевірка»/«Результат», `formula` — моноширинний шрифт, `indent` — відступ 1.4em на рівень.

---

## 5. Смислові стани і тема

### 5.1. Словник (`trace/states.py` — єдине джерело для Python, схеми і JS)

Узагальнює таблицю SPEC 0.2. Елемент може мати кілька станів одночасно (`source` + `final` + `current`).

**Вершини**

| Стан | Зміст | Тривкий? | Де вживається |
|---|---|---|---|
| `unvisited` | ще не досягнута | так | A1, A6, A8… |
| `frontier` | тимчасова мітка / у черзі | так | A1, A8, A13 (`last`) |
| `final` | мітка постійна / оброблена | так | A1, A6 (count=k), A8 |
| `partial` | 0<count<k | так | A6 |
| `current` | обробляється на цьому кроці (вилучена, spur, розрядка) | ні | усі |
| `source`, `sink` | s, t | так | усі s-t |
| `terminal` | полюс транспортної мережі (разом із `source` / `sink`); у темі `lecture` — чорна заливка, пріоритет вищий за `sink` | так | A14, A15 (етап 4, лаба 5) |
| `overflow` | e>0; у темі `lecture` — блакитна заливка, як переповнені вершини на сл.103 (етап 4) | так | A17–A19 |
| `idle` | push-relabel: проміжна вершина без надлишку (e=0); у темі `lecture` — біла з блакитним контуром і темним текстом, як на сл.103 (етап 4, лаба 5) | так | A17–A19 |
| `reached` | досягнута (accessible) | так | A13, BFS у A15/A16 |
| `dead_end` | тупик (немає виходу в G_L) | так | A16 |
| `merged` | злита вершина | так | A11, Q-07 |
| `added` / `removed` | з'явилась / зникає (привид) на цьому кроці | ні | A5, A11, A15 |
| `hidden` | тимчасово прихована | так | A7 (варіант «видаляти вершини кореня», Q-12) |
| `dim` | неактуальна для кроку | так | будь-де |
| `selected` | обрана користувачем (ручний вибір) | ні | UI |
| `queued` | у черзі найширших шляхів (на сл.66 — червона вершина з червоною міткою; разом із `frontier`) | так | A8–A10 (етап 4, лаба 3) |
| `settled` | вилучена з черги найширших шляхів (чорна вершина з чорною міткою; разом із `final`) | так | A8–A10, джерело в A9 |

**Ребра:** `normal`, `examined` (розглянуто/релаксовано; на слайдах чорне), `tree` (дуга до prev), `path` / `path2` / `path3` (A¹, A², A³), `augmenting` (шлях, що збільшує потік), `bottleneck` (дуга c_min), `thin`, `hidden` (тимчасово прибране: тонкі в KP, дуги в Йєні), `removed` (привид), `reverse` (штучна зворотна дуга G_f), `saturated`, `dead` (k-шляхи, Q-09), `added`, `flow` (f>0 на фінальному графі), `loop` (петля, що зникає при стягуванні), `dim`, `selected`; **етап 4, лаба 3:** `relaxed` (тривке «розглянуто з вилученої вершини», на сл.66 чорне), `bucket1`…`bucket5` (номер корзини A9 по колу; на сл.70 — червоний, зелений, синій, жовтий, чорний); **етап 4, лаба 5:** у темі `lecture` `flow` тепер червоний (2.4), як «Network flow» на сл.88 і сл.92; змінені дуги G_f позначаються `examined` (чорні, як на слайдах), нові зворотні — теж `examined` + подія `add_edge` (не `added`, бо на слайдах вони чорні, а не зелені); **етап 4, лаба 4:** `trial` (тонка дуга, тимчасово прихована на пробу в A12; на сл.79 — червоний пунктир; разом із `thin`, пріоритет вищий за `thin`). Чому окремий стан: у A11 тонкі ребра на сл.75 зелені суцільні, а в A12 на сл.79 — червоні пунктирні; тема мапить кожен стан в один стиль, тож різні малюнки лекції потребують різних станів.

**Клітинки матриць і таблиць:** `normal`, `changed` (на слайдах жирне), `current` (рядок/стовпець k у FW), `pivot`, `negative` (від'ємний елемент діагоналі), `muted`, `selected`, `loop` (шлях-цикл у купі масивів A6, на сл.50 — малиновий; етап 4, лаба 2).

**Елементи списків:** `normal`, `current` (вилучається), `head`, `added`, `removed`, `rejected` (відкинутий шлях A6), `loop` (шлях-цикл A6), `path`/`path2`/`path3`, `muted`.

**Частини тексту:** `normal`, `changed` (червоне), `current`, `muted`, `emph`, `error`.

Новий стан додається в `states.py` і в обидві теми одночасно. Тест (§7) перевіряє, що кожен стан має стиль у кожній темі.

Чому окремі `queued`/`settled`, а не перефарбування `frontier`/`final`: на слайдах Дейкстри (лк01-06 с.28) вершина в черзі блакитна, а постійна мітка зелена, а на слайдах найширших шляхів (лк07-10 с.19) вершина в черзі червона, а постійна мітка чорна. Обидва алгоритми ставлять смислові `frontier`/`final`; A8–A10 додають `queued`/`settled`, які тема `lecture` малює як на їхніх слайдах.

### 5.2. Як тема мапить стани у стилі

Тема — JSON з **токенами** (кольори як CSS-змінні) і **правилами** для кожного виду елемента:

```
{
  "name": "lecture",
  "tokens": {"blue": "#5B9BD5", "black": "#111", "green": "#3BAA5C", "red": "#E03C31",
             "yellow": "#F2C230", "orange": "#F39C34", "darkblue": "#1F4E99", "ghost": "#9AA7B4"},
  "vertex": {
    "base":      {"fill": "blue", "stroke": "blue", "text": "#fff", "r": 18},
    "final":     {"fill": "black"},
    "source":    {"fill": "black"},
    "sink":      {"fill": "orange"},
    "overflow":  {"fill": "darkblue"},
    "partial":   {"fill": "green"},
    "current":   {"stroke": "red", "strokeWidth": 3},
    "removed":   {"opacity": 0.35, "dash": "4 3"},
    "...": {}
  },
  "edge": {
    "base":       {"stroke": "blue", "width": 1.5},
    "examined":   {"stroke": "black"},
    "path":       {"stroke": "green", "width": 3},
    "path2":      {"stroke": "red", "width": 3},
    "augmenting": {"stroke": "red", "width": 3},
    "bottleneck": {"width": 5},
    "thin":       {"stroke": "green"},
    "hidden":     {"dash": "5 4", "opacity": 0.5},
    "reverse":    {"dash": "6 3"},
    "removed":    {"opacity": 0.3, "dash": "2 3"},
    "...": {}
  },
  "priority": {
    "vertex": ["selected", "current", "removed", "overflow", "source", "sink", "final", "partial", "frontier", "reached", "unvisited"],
    "edge":   ["selected", "removed", "bottleneck", "augmenting", "path", "path2", "path3", "thin", "examined", "tree", "reverse", "hidden"]
  },
  "text": {"changed": {"fill": "red", "weight": 700}, "muted": {"opacity": 0.5}},
  "cell": {"changed": {"weight": 700}, "current": {"bg": "#FFF4C2"}, "negative": {"fill": "red"}}
}
```

Алгоритм накладання: стиль = `base`, поверх якого накладаються правила станів елемента в порядку **від нижчого пріоритету до вищого** (останнім іде найважливіший). Властивості, яких правило не задає, лишаються з попередніх шарів. Тому `bottleneck` додає товщину до червоного `augmenting`, не перефарбовуючи дугу, а `source` + `final` дають чорну вершину.

Дві теми з коробки:

- **`lecture`** — кольори зі слайдів (блакитні вершини, чорні постійні, зелені/червоні/жовті шляхи, червоні змінені числа). Дає змогу звіряти кроки зі слайдами «на око».
- **`contrast`** — для друку й дальтоніків: розрізняє шляхи ще й штрихом і товщиною, вершини — ще й формою обведення.

Кожен стан, що несе зміст, має і некольорову ознаку (пунктир, товщина, позначка), тому експорт у ч/б не втрачає змісту.

---

## 6. Спільна розкладка вершин

**Модель [Р].** Позиція зберігається за ключем `(група розкладки, id вершини)` у `layout-store.js`. Кожна графова панель знімка має поле `layout` — назву групи:

- `main` — за замовчуванням. G, G_f і G_L у Дініці, G і G′ у Джонсоні використовують одну групу, тому вершина `a` стоїть в одному місці на всіх трьох панелях, як на слайдах.
- Окрема група — коли лекція малює той самий граф інакше: дерево найкоротших шляхів у Джонсоні (`johnson.tree`), двійкова купа (`heap`). Група може мати `auto: "tree"` з коренем і `inherit: "main"` (брати позиції з `main`, поки користувач не перетягнув). **Етап 4:** будь-яка група, крім `main`, бере позицію вершини з `main`, якщо своєї немає; приклад може задати позиції інших груп у полі `layouts` (`examples/`, G4 → `johnson.tree` як на с.47).

**Початкові позиції.** Пріоритет такий:
1. збережені користувачем;
2. позиції прикладу з `examples/` (графи лекцій мають координати «як на слайді»);
3. автоматична розкладка. Для мереж — шари за BFS від s (s ліворуч, t праворуч), для решти — коло, потім кілька ітерацій force-directed без перетинів з підписами.

**Вершини, яких не було на старті** (`placement.js`, за подіями знімка):

| Подія | Де з'являється вершина |
|---|---|
| `merge_vertices` | у центроїді `from` (ланцюжок злиттів — центроїд центроїдів). **Зроблено (етап 4, лаба 4)** у `layout-store.place(trace)` разом з `add_vertex` |
| `split_vertex` | `v:in` і `v:out` на відстані ±r від v уздовж середнього напрямку потоку |
| `add_vertex` з `hint` | центроїд `near` + (`dx`, `dy`) **у координатах розкладки 0..1**: у Джонсоні вершина `5` — під центроїдом графа (`dy: 0.55`). Зроблено в `layout-store.place(trace)` (етап 4): позиції ставляться для всієї траси одразу, тому перехід на будь-який крок їх уже має |
| `add_vertex` без `hint` | найближче вільне місце до центроїду сусідів |

Позиції похідних вершин теж зберігаються під їхніми id, тож перетягнута `m:b,c,e` лишиться на місці при перегортанні кроків.

**Перетягування.** Перетягування в будь-якій панелі змінює позицію в групі. `layout-store` сповіщає підписників (Observer), і всі панелі групи перемальовуються. Позиції не залежать від кроку: розкладка одна на всю трасу.

**Збереження.** `localStorage` під ключем `smgn.layout.<відбиток графа>` (хеш множини вершин і ребер). Додатково — у файлі проєкту (§4.3), бо `localStorage` може бути недоступний і не переходить між пристроями. Кнопка «Скинути розкладку» повертає автоматичну.

---

## 7. Тести (pytest, еталони зі SPEC.md)

### 7.1. Структура

- **`tests/golden/aNN_*.py`** — еталони зі SPEC.md як Python-дані: вхідний граф (посилання на `examples/`), параметри (з явним `script`, де лекція не відтворюється правилом) і очікувана послідовність кадрів. Кожен еталон має посилання на слайд і, якщо є, на Q-xx.
- **`tests/views.py`** — «проєкції» траси: функції, що з повних знімків рівня `frame` витягують лише те, що є на слайді. Тест не залежить від кольорів, підписів і порядку полів, лише від змісту. Наприклад:

```
dijkstra_view(trace)  -> [(вилучено, {мітки}, множина черги), …]        # таблиця A1
dinic_view(trace)     -> [(фаза, {рівні}, [(шлях, f)…]), …], потік      # таблиця A16
kp_view(trace)        -> [(M, {тонкі}, зв'язний?, {вершини після кроку}), …], ширина
johnson_view(trace)   -> h, w′, D′, D
```

- **Тест еталону** = `assert view(run(example, params)) == golden`. Для розбіжностей лекції з правилами (Q-25, Q-27) тест бере значення, з яким погоджуються правила, і має маркер `@pytest.mark.q("Q-25")`. `pytest -m q` показує всі тести, що залежать від відкритих питань. Коли Іван відповість, правиться еталон і `default` у параметрі, а не код.

### 7.2. Набори тестів

| Набір | Що перевіряє |
|---|---|
| `test_io_*` | матриця методички (вар. 1 табл. 1.2 → 8 вершин, симетрична → підказка «неор.»); роздільники, `inf`, від'ємні; **Lab5_1.xlsx**: 24 блоки, вар. 1 → вершини `s,a…g,t`, 45 дуг, `source_hint=s`, `sink_hint=t`; **Lab5_2.xlsx**: 24 варіанти + пропущений шаблон `Вар.No`, вар. 1 → 27 вершин, 307 дуг; вставка TSV з порожніми клітинками |
| `test_aNN_*` | еталони кадрів кожного алгоритму (A1–A17 — покроково, A17 — кадри 1–9 сл.103 і фінал сл.104; A18, A19 — фінальний потік 23 + правила, Q-29) |
| `test_explain` | у кожній еталонній трасі (EXAMPLES × алгоритми, усі 19 алгоритмів) кожен кадр `frame` має непорожній `explain`; останній кадр має рядок `result`; механіка `tr.explain` (перенесення рядків дрібних кроків у кадр, скидання, `kind`) |
| `test_trace_schema` | кожен знімок кожної еталонної траси проходить JSON Schema (`jsonschema` — лише dev-залежність); `materialize(i)` з keyframe+patch == повний знімок; JSON round-trip |
| `test_choice` | `script` відтворює ручні вибори; `NeedChoice` повертає трасу до точки вибору; повтор з `answers` детермінований |
| `test_invariants` | перехресні перевірки на випадкових графах (фіксований seed): FW == Джонсон == множення матриць == V×Дейкстра; усі алгоритми потоку дають однакову величину потоку, а потік зберігається у вершинах; KP == найширший шлях A8; Йєн і A6 при k=1 == Дейкстра |
| `test_states` | алгоритми вживають лише стани зі словника; кожен стан має стиль в обох темах (JSON тем читається з `app/theme/`) |

**Pyodide-димовий тест** (необов'язковий, у CI): `node` + npm-пакет `pyodide` імпортує `smgn.api` і проганяє один еталон. Він ловить залежності, яких немає в Pyodide.

---

## 8. Плеєр і експорт (коротко)

- **Observer:** `store.js` зберігає `{trace, stepIndex, mode, expandedGroups, theme, layout, hover}` і сповіщає підписників про зміну конкретного ключа. Панелі, таймлайн і діалоги підписуються лише на потрібні ключі.
- **State-машина плеєра:**

| Стан | Дозволені дії |
|---|---|
| `Idle` (немає траси) | — |
| `Loading` (воркер рахує) | скасувати |
| `Paused` | ←/→ (наступний кадр або крок залежно від режиму), Home/End, перейти до кроку, згорнути/розгорнути групу |
| `Playing` | пауза, швидкість |
| `AwaitingChoice` (є `pending_choice`) | вибрати → повторний запуск; назад |

  «Наступний» у режимі `frame` пропускає кроки `detail` і згорнуті групи. На згорнутій групі показується її останній знімок як підсумок.
- **Експорт кроку:** усі панелі рендеряться в один `<svg>` (`compose.js`). SVG — серіалізація цього елемента з вбудованими стилями теми. PNG — той самий SVG → `<canvas>` → `toBlob`. Артефакт блокує звичайні завантаження, тому файл віддається через capability **`downloads`** (`declare_capabilities: {downloads: true}`, `await claude.use("downloads")`, `save({filename, data})`). **Перевірено:** переглядач показує діалог «Let this artifact download a file?» з ім'ям і розміром. Якщо `use()` повертає `null`, кнопки збереження ховаються й лишається «Копіювати SVG». Експортований SVG самодостатній: стилі теми записано атрибутами, `data-*` знято.

### 8.2. Експорт ітерацій [Р]

- **Вибір кроків.** У стрічці кроків біля кожного кроку — галочка «включити в експорт». Після побудови траси увімкнено всі кадри рівня `frame`; кнопки «Кадри» / «Усі» / «Жодного» міняють вибір, лічильник показує «Вибрано: N з M». У режимі «Кадри лекції» видно галочки кадрів, у режимі «Детально» — усіх кроків (вибір спільний). Вибір живе в пам'яті сторінки й скидається на кадри при новій трасі.
- **«Експорт ітерацій»** (`export/iterations.js`, `buildIterationsDoc`) будує один самодостатній HTML-документ: на початку — алгоритм (A-номер, назва, лекція), таблиця параметрів (підписи й варіанти зі схеми параметрів §3.3), граф (список дуг/ребер з вагами) і малюнок кроку 0 без підпису; далі для кожного вибраного кроку — номер («Кадр k · крок i» або «Крок i (дрібний)»), `caption` (заголовок, текст, слайд), SVG кроку (без вбудованого підпису, щоб не дублювати) і `explain` (+ `notes` Q-xx); наприкінці — «Результат»: рядки `result` з останнього кроку і текст результату траси. Стилі друку: кожен крок з нової сторінки A4, малюнок не розривається, кнопка «Друк / зберегти як PDF» у документі ховається під час друку.
- **Доставка.** Артефакт не дає `window.print()` і звичайних завантажень, тому документ зберігається файлом `smgn-<алгоритм>-iteracii.html` через capability `downloads`; користувач відкриває його у браузері й друкує або зберігає як PDF. Без `downloads` HTML документа копіюється в буфер обміну.
- **PNG вибраних кроків** — кожен крок рендериться тим самим `renderStep` (з підписом), SVG → PNG (×2), усі PNG пакуються в один ZIP без стиснення (`export/zip.js`, `krok-NN.png`) і зберігаються одним викликом `downloads.save` (одна кнопка — одне підтвердження). Один вибраний крок — один PNG без архіву.

---

## 9. Перевірка формату на трьох найважчих випадках

Для кожного випадку: що в ньому складного, як це покриває формат і 2–3 знімки. Знімки — повні логічні знімки (§4.4). Усі приклади в цьому розділі автоматично перевірено проти схеми з §4.4 (`jsonschema`, draft 2020-12): помилок немає. Числа перераховано за правилами лекції.

### 9.1. Дініц (A16, G-Flow, лк11-12 сл.94)

**Що складне:** три графи в одному кадрі з однаковими позиціями (G з підписами `f/c`, G_f, G_L); у G_L вершини підписано **рівнями**, а не іменами; G_f на кожному кроці отримує і втрачає дуги; зустрічні дуги (a⇄c, s⇄a, b⇄t…) треба малювати двома дугами; тупикова вершина a у фазі 2; розбіжність зі слайдом (Q-25).

**Як покрито:** три `graph`-панелі в `row` з `layout:"main"`; у G_L `label` = рівень, id лишаються іменами (підказка при наведенні показує ім'я); зникнення дуги — `removed` (привид на один крок), нова зворотна — `reverse` + `added`; зустрічні дуги — різні id `a>c` і `c>a`, рендер сам вигинає пару; Q-25 — `notes`.

**D-1. Фаза 1: побудовано G_L.**

<!-- example:step dinic-1 -->
```json
{
  "i": 1, "level": "frame", "group": "ph1",
  "caption": {"title": "Фаза 1", "text": "BFS у G_f: рівні s0, a1, c1, b2, d2, t3. G_L містить дуги, де dist(v) = dist(u)+1."},
  "lecture": "лк11-12 сл.94, верхній ряд",
  "panels": [
    {"type": "row", "children": [
      {"type": "graph", "id": "G", "title": "Transport network, G", "directed": true, "layout": "main",
       "vertices": {"s": {"state": ["source"]}, "a": {}, "b": {}, "c": {}, "d": {}, "t": {"state": ["sink"]}},
       "edges": {
         "s>a": {"u": "s", "v": "a", "label": "0/16", "attrs": {"f": 0, "c": 16}},
         "s>c": {"u": "s", "v": "c", "label": "0/13", "attrs": {"f": 0, "c": 13}},
         "a>b": {"u": "a", "v": "b", "label": "0/12", "attrs": {"f": 0, "c": 12}},
         "a>c": {"u": "a", "v": "c", "label": "0/10", "attrs": {"f": 0, "c": 10}},
         "c>a": {"u": "c", "v": "a", "label": "0/4", "attrs": {"f": 0, "c": 4}},
         "b>c": {"u": "b", "v": "c", "label": "0/9", "attrs": {"f": 0, "c": 9}},
         "c>d": {"u": "c", "v": "d", "label": "0/14", "attrs": {"f": 0, "c": 14}},
         "d>b": {"u": "d", "v": "b", "label": "0/7", "attrs": {"f": 0, "c": 7}},
         "b>t": {"u": "b", "v": "t", "label": "0/20", "attrs": {"f": 0, "c": 20}},
         "d>t": {"u": "d", "v": "t", "label": "0/4", "attrs": {"f": 0, "c": 4}}
       }},
      {"type": "graph", "id": "Gf", "title": "Residual network, G_f", "directed": true, "layout": "main",
       "vertices": {"s": {"state": ["source"]}, "a": {}, "b": {}, "c": {}, "d": {}, "t": {"state": ["sink"]}},
       "edges": {
         "s>a": {"u": "s", "v": "a", "label": "16", "attrs": {"cf": 16}},
         "s>c": {"u": "s", "v": "c", "label": "13", "attrs": {"cf": 13}},
         "a>b": {"u": "a", "v": "b", "label": "12", "attrs": {"cf": 12}},
         "a>c": {"u": "a", "v": "c", "label": "10", "attrs": {"cf": 10}},
         "c>a": {"u": "c", "v": "a", "label": "4", "attrs": {"cf": 4}},
         "b>c": {"u": "b", "v": "c", "label": "9", "attrs": {"cf": 9}},
         "c>d": {"u": "c", "v": "d", "label": "14", "attrs": {"cf": 14}},
         "d>b": {"u": "d", "v": "b", "label": "7", "attrs": {"cf": 7}},
         "b>t": {"u": "b", "v": "t", "label": "20", "attrs": {"cf": 20}},
         "d>t": {"u": "d", "v": "t", "label": "4", "attrs": {"cf": 4}}
       }},
      {"type": "graph", "id": "GL", "title": "Level graph, G_L", "directed": true, "layout": "main",
       "vertices": {
         "s": {"label": "0", "state": ["source", "reached"], "attrs": {"level": 0}, "tip": "s"},
         "a": {"label": [{"text": "1", "state": ["changed"]}], "state": ["reached"], "attrs": {"level": 1}, "tip": "a"},
         "c": {"label": [{"text": "1", "state": ["changed"]}], "state": ["reached"], "attrs": {"level": 1}, "tip": "c"},
         "b": {"label": [{"text": "2", "state": ["changed"]}], "state": ["reached"], "attrs": {"level": 2}, "tip": "b"},
         "d": {"label": [{"text": "2", "state": ["changed"]}], "state": ["reached"], "attrs": {"level": 2}, "tip": "d"},
         "t": {"label": [{"text": "3", "state": ["changed"]}], "state": ["sink", "reached"], "attrs": {"level": 3}, "tip": "t"}
       },
       "edges": {
         "s>a": {"u": "s", "v": "a", "attrs": {"cf": 16}},
         "s>c": {"u": "s", "v": "c", "attrs": {"cf": 13}},
         "a>b": {"u": "a", "v": "b", "attrs": {"cf": 12}},
         "c>d": {"u": "c", "v": "d", "attrs": {"cf": 14}},
         "b>t": {"u": "b", "v": "t", "attrs": {"cf": 20}},
         "d>t": {"u": "d", "v": "t", "attrs": {"cf": 4}}
       }}
    ]},
    {"type": "row", "children": [
      {"type": "vars", "id": "vars", "items": [
        {"name": "фаза", "value": 1}, {"name": "потік", "value": 0}
      ]},
      {"type": "list", "id": "paths", "title": "Блокуючий потік", "kind": "sequence", "items": []}
    ]}
  ]
}
```

**D-2. Фаза 1: шлях P₁ = s,a,b,t, c_min = 12.** Дуга a→b насичується: зникає з G_f і G_L (привид), з'являються зворотні a→s, b→a, t→b.

<!-- example:step dinic-2 -->
```json
{
  "i": 3, "level": "frame", "group": "ph1",
  "caption": {"title": "Фаза 1", "text": "P₁ = s,a,b,t, c_min = min(16, 12, 20) = 12. Насичено a→b: дуга вилучена з G_L і G_f."},
  "lecture": "лк11-12 сл.94",
  "events": [
    {"op": "remove_edge", "panel": "Gf", "id": "a>b", "reason": "насичена"},
    {"op": "remove_edge", "panel": "GL", "id": "a>b", "reason": "насичена"},
    {"op": "add_edge", "panel": "Gf", "id": "a>s"},
    {"op": "add_edge", "panel": "Gf", "id": "b>a"},
    {"op": "add_edge", "panel": "Gf", "id": "t>b"}
  ],
  "panels": [
    {"type": "row", "children": [
      {"type": "graph", "id": "G", "title": "Transport network, G", "directed": true, "layout": "main",
       "vertices": {"s": {"state": ["source"]}, "a": {}, "b": {}, "c": {}, "d": {}, "t": {"state": ["sink"]}},
       "edges": {
         "s>a": {"u": "s", "v": "a", "label": [{"text": "12", "state": ["changed"]}, {"text": "/16"}], "state": ["augmenting"], "attrs": {"f": 12, "c": 16}},
         "s>c": {"u": "s", "v": "c", "label": "0/13", "attrs": {"f": 0, "c": 13}},
         "a>b": {"u": "a", "v": "b", "label": [{"text": "12", "state": ["changed"]}, {"text": "/12"}], "state": ["augmenting", "bottleneck"], "attrs": {"f": 12, "c": 12}},
         "a>c": {"u": "a", "v": "c", "label": "0/10", "attrs": {"f": 0, "c": 10}},
         "c>a": {"u": "c", "v": "a", "label": "0/4", "attrs": {"f": 0, "c": 4}},
         "b>c": {"u": "b", "v": "c", "label": "0/9", "attrs": {"f": 0, "c": 9}},
         "c>d": {"u": "c", "v": "d", "label": "0/14", "attrs": {"f": 0, "c": 14}},
         "d>b": {"u": "d", "v": "b", "label": "0/7", "attrs": {"f": 0, "c": 7}},
         "b>t": {"u": "b", "v": "t", "label": [{"text": "12", "state": ["changed"]}, {"text": "/20"}], "state": ["augmenting"], "attrs": {"f": 12, "c": 20}},
         "d>t": {"u": "d", "v": "t", "label": "0/4", "attrs": {"f": 0, "c": 4}}
       }},
      {"type": "graph", "id": "Gf", "title": "Residual network, G_f", "directed": true, "layout": "main",
       "vertices": {"s": {"state": ["source"]}, "a": {}, "b": {}, "c": {}, "d": {}, "t": {"state": ["sink"]}},
       "edges": {
         "s>a": {"u": "s", "v": "a", "label": [{"text": "4", "state": ["changed"]}], "state": ["augmenting"], "attrs": {"cf": 4}},
         "a>s": {"u": "a", "v": "s", "label": "12", "state": ["reverse", "added"], "attrs": {"cf": 12}},
         "s>c": {"u": "s", "v": "c", "label": "13", "attrs": {"cf": 13}},
         "a>b": {"u": "a", "v": "b", "label": "0", "state": ["augmenting", "bottleneck", "saturated", "removed"], "attrs": {"cf": 0}},
         "b>a": {"u": "b", "v": "a", "label": "12", "state": ["reverse", "added"], "attrs": {"cf": 12}},
         "a>c": {"u": "a", "v": "c", "label": "10", "attrs": {"cf": 10}},
         "c>a": {"u": "c", "v": "a", "label": "4", "attrs": {"cf": 4}},
         "b>c": {"u": "b", "v": "c", "label": "9", "attrs": {"cf": 9}},
         "c>d": {"u": "c", "v": "d", "label": "14", "attrs": {"cf": 14}},
         "d>b": {"u": "d", "v": "b", "label": "7", "attrs": {"cf": 7}},
         "b>t": {"u": "b", "v": "t", "label": [{"text": "8", "state": ["changed"]}], "state": ["augmenting"], "attrs": {"cf": 8}},
         "t>b": {"u": "t", "v": "b", "label": "12", "state": ["reverse", "added"], "attrs": {"cf": 12}},
         "d>t": {"u": "d", "v": "t", "label": "4", "attrs": {"cf": 4}}
       }},
      {"type": "graph", "id": "GL", "title": "Level graph, G_L", "directed": true, "layout": "main",
       "vertices": {
         "s": {"label": "0", "state": ["source"], "attrs": {"level": 0}, "tip": "s"},
         "a": {"label": "1", "attrs": {"level": 1}, "tip": "a"},
         "c": {"label": "1", "attrs": {"level": 1}, "tip": "c"},
         "b": {"label": "2", "attrs": {"level": 2}, "tip": "b"},
         "d": {"label": "2", "attrs": {"level": 2}, "tip": "d"},
         "t": {"label": "3", "state": ["sink"], "attrs": {"level": 3}, "tip": "t"}
       },
       "edges": {
         "s>a": {"u": "s", "v": "a", "state": ["augmenting"], "attrs": {"cf": 4}},
         "s>c": {"u": "s", "v": "c", "attrs": {"cf": 13}},
         "a>b": {"u": "a", "v": "b", "state": ["augmenting", "bottleneck", "saturated", "removed"], "attrs": {"cf": 0}},
         "c>d": {"u": "c", "v": "d", "attrs": {"cf": 14}},
         "b>t": {"u": "b", "v": "t", "state": ["augmenting"], "attrs": {"cf": 8}},
         "d>t": {"u": "d", "v": "t", "attrs": {"cf": 4}}
       }}
    ]},
    {"type": "row", "children": [
      {"type": "vars", "id": "vars", "items": [
        {"name": "фаза", "value": 1},
        {"name": "c_min", "value": 12, "state": ["changed"]},
        {"name": "потік", "value": 12, "state": ["changed"]}
      ]},
      {"type": "list", "id": "paths", "title": "Блокуючий потік", "kind": "sequence", "items": [
        {"text": "P₁ = {s,a,b,t}, f = 12", "state": ["added"], "ref": {"panel": "G", "path": ["s", "a", "b", "t"]}}
      ]}
    ]}
  ]
}
```

**D-3. Фаза 2: P₁ = s,c,d,b,t; тупик a; розбіжність зі слайдом.** Рівні s0, a1, c1, d2, b3, t4. З a немає дуги на рівень 2, тож a — `dead_end`. c_min = min(9, 10, 7, 8) = 7, хоча на слайді написано f=4 (Q-25). Підсумок 12+4+7 = 23 збігається з фінальним малюнком «Network flow».

<!-- example:step dinic-3 -->
```json
{
  "i": 9, "level": "frame", "group": "ph2",
  "caption": {"title": "Фаза 2", "text": "Рівні s0, a1, c1, d2, b3, t4; a — тупик. P₁ = s,c,d,b,t, c_min = min(9, 10, 7, 8) = 7. Насичено d→b. Потік 23."},
  "lecture": "лк11-12 сл.94, нижній ряд",
  "notes": [{"q": "Q-25", "text": "На слайді «f=4», за правилами c_min = 7; фінальний потік 23 на слайді підтверджує 7."}],
  "events": [
    {"op": "remove_edge", "panel": "Gf", "id": "d>b", "reason": "насичена"},
    {"op": "remove_edge", "panel": "GL", "id": "d>b", "reason": "насичена"},
    {"op": "add_edge", "panel": "Gf", "id": "b>d"}
  ],
  "panels": [
    {"type": "row", "children": [
      {"type": "graph", "id": "G", "title": "Transport network, G", "directed": true, "layout": "main",
       "vertices": {"s": {"state": ["source"]}, "a": {}, "b": {}, "c": {}, "d": {}, "t": {"state": ["sink"]}},
       "edges": {
         "s>a": {"u": "s", "v": "a", "label": "12/16", "attrs": {"f": 12, "c": 16}},
         "s>c": {"u": "s", "v": "c", "label": [{"text": "11", "state": ["changed"]}, {"text": "/13"}], "state": ["augmenting"], "attrs": {"f": 11, "c": 13}},
         "a>b": {"u": "a", "v": "b", "label": "12/12", "attrs": {"f": 12, "c": 12}},
         "a>c": {"u": "a", "v": "c", "label": "0/10", "attrs": {"f": 0, "c": 10}},
         "c>a": {"u": "c", "v": "a", "label": "0/4", "attrs": {"f": 0, "c": 4}},
         "b>c": {"u": "b", "v": "c", "label": "0/9", "attrs": {"f": 0, "c": 9}},
         "c>d": {"u": "c", "v": "d", "label": [{"text": "11", "state": ["changed"]}, {"text": "/14"}], "state": ["augmenting"], "attrs": {"f": 11, "c": 14}},
         "d>b": {"u": "d", "v": "b", "label": [{"text": "7", "state": ["changed"]}, {"text": "/7"}], "state": ["augmenting", "bottleneck"], "attrs": {"f": 7, "c": 7}},
         "b>t": {"u": "b", "v": "t", "label": [{"text": "19", "state": ["changed"]}, {"text": "/20"}], "state": ["augmenting"], "attrs": {"f": 19, "c": 20}},
         "d>t": {"u": "d", "v": "t", "label": "4/4", "attrs": {"f": 4, "c": 4}}
       }},
      {"type": "graph", "id": "Gf", "title": "Residual network, G_f", "directed": true, "layout": "main",
       "vertices": {"s": {"state": ["source"]}, "a": {}, "b": {}, "c": {}, "d": {}, "t": {"state": ["sink"]}},
       "edges": {
         "s>a": {"u": "s", "v": "a", "label": "4", "attrs": {"cf": 4}},
         "a>s": {"u": "a", "v": "s", "label": "12", "state": ["reverse"], "attrs": {"cf": 12}},
         "s>c": {"u": "s", "v": "c", "label": [{"text": "2", "state": ["changed"]}], "state": ["augmenting"], "attrs": {"cf": 2}},
         "c>s": {"u": "c", "v": "s", "label": [{"text": "11", "state": ["changed"]}], "state": ["reverse"], "attrs": {"cf": 11}},
         "a>c": {"u": "a", "v": "c", "label": "10", "attrs": {"cf": 10}},
         "c>a": {"u": "c", "v": "a", "label": "4", "attrs": {"cf": 4}},
         "b>a": {"u": "b", "v": "a", "label": "12", "state": ["reverse"], "attrs": {"cf": 12}},
         "b>c": {"u": "b", "v": "c", "label": "9", "attrs": {"cf": 9}},
         "c>d": {"u": "c", "v": "d", "label": [{"text": "3", "state": ["changed"]}], "state": ["augmenting"], "attrs": {"cf": 3}},
         "d>c": {"u": "d", "v": "c", "label": [{"text": "11", "state": ["changed"]}], "state": ["reverse"], "attrs": {"cf": 11}},
         "d>b": {"u": "d", "v": "b", "label": "0", "state": ["augmenting", "bottleneck", "saturated", "removed"], "attrs": {"cf": 0}},
         "b>d": {"u": "b", "v": "d", "label": "7", "state": ["reverse", "added"], "attrs": {"cf": 7}},
         "b>t": {"u": "b", "v": "t", "label": [{"text": "1", "state": ["changed"]}], "state": ["augmenting"], "attrs": {"cf": 1}},
         "t>b": {"u": "t", "v": "b", "label": [{"text": "19", "state": ["changed"]}], "state": ["reverse"], "attrs": {"cf": 19}},
         "t>d": {"u": "t", "v": "d", "label": "4", "state": ["reverse"], "attrs": {"cf": 4}}
       }},
      {"type": "graph", "id": "GL", "title": "Level graph, G_L", "directed": true, "layout": "main",
       "vertices": {
         "s": {"label": "0", "state": ["source"], "attrs": {"level": 0}, "tip": "s"},
         "a": {"label": "1", "state": ["dead_end"], "attrs": {"level": 1}, "tip": "a: немає дуги на рівень 2"},
         "c": {"label": "1", "attrs": {"level": 1}, "tip": "c"},
         "d": {"label": "2", "attrs": {"level": 2}, "tip": "d"},
         "b": {"label": "3", "attrs": {"level": 3}, "tip": "b"},
         "t": {"label": "4", "state": ["sink"], "attrs": {"level": 4}, "tip": "t"}
       },
       "edges": {
         "s>a": {"u": "s", "v": "a", "attrs": {"cf": 4}},
         "s>c": {"u": "s", "v": "c", "state": ["augmenting"], "attrs": {"cf": 2}},
         "c>d": {"u": "c", "v": "d", "state": ["augmenting"], "attrs": {"cf": 3}},
         "d>b": {"u": "d", "v": "b", "state": ["augmenting", "bottleneck", "saturated", "removed"], "attrs": {"cf": 0}},
         "b>t": {"u": "b", "v": "t", "state": ["augmenting"], "attrs": {"cf": 1}}
       }}
    ]},
    {"type": "row", "children": [
      {"type": "vars", "id": "vars", "items": [
        {"name": "фаза", "value": 2},
        {"name": "c_min", "value": 7, "state": ["changed"]},
        {"name": "потік", "value": 23, "state": ["changed"]}
      ]},
      {"type": "list", "id": "paths", "title": "Блокуючий потік", "kind": "sequence", "items": [
        {"text": "P₁ = {s,c,d,b,t}, f = 7", "state": ["added"], "ref": {"panel": "G", "path": ["s", "c", "d", "b", "t"]}}
      ]}
    ]}
  ]
}
```

Далі фаза 3: BFS не досягає t (a→b і d→b насичені, d→t насичена), тому G_L незв'язний. Кадр «Network flow» — окремий знімок з одним графом G, де дуги з f>0 мають стан `flow`.

**Як реалізовано (v2.7, `algo/flow/dinic.py`).** Знімки мають саме цю будову; відмінності від ескізів D-1…D-3: заголовки кадрів — «Фаза k: G_L», «Фаза k: Pᵢ, c_min = …», дрібний крок «Фаза k: блокуючий потік» (досяжні DFS-ом у G_L — `reached`), «Фаза k: G_L незв'язний», «Network flow» (дуги без потоку теж показано, підпис `0/c`, як на сл.94); зворотні дуги G_f — без `reverse`, бо на сл.94 вони суцільні (пунктир — параметр `dash_reverse`); `dead_end` перераховується на кожному кадрі (вершина ≠ t без живої вихідної дуги G_L), тож після насичення d→t тупиком стає й d; вершини, недосяжні BFS-ом, у G_L мають підпис «∞» і стан `dim`. Примітки Q-25 у кадрі немає: алгоритм не знає, що працює на прикладі зі слайда; розбіжність зафіксовано в SPEC і маркером тесту.

### 9.2. Кайбель–Пейнхардт, неорієнтований (A11, G5, s=a, t=f, лк07-10 сл.75)

**Що складне:** неорієнтовані ребра; тонкі визначаються за рангом, тож з двох ребер ваги 9 тонке лише одне (Q-18); вкладена перевірка зв'язності; **злиття вершин** (кілька злиттів за крок, ланцюжок `c,e → ce`, потім `b,ce → bce`); петля, що зникає; паралельні ребра з max; ізольована вершина лишається на малюнку.

**Як покрито:** `directed:false` і id `u-v`; таблиця рангів з позначеним медіанним елементом; підзапуск A13 у групі `it1.conn` (рівень `detail`); злиття — нова вершина з `members` і події `merge_vertices`, за якими розкладка ставить її в центроїд; ребро-нащадок має `members` (ребра-джерела); петля — подія `remove_edge` з причиною.

**KP-1. Ітерація 1: M = 9, тонкі позначено.** Сортування за (вага, порядок ребра у вводі): ab 1, cd 2, ef 6, **ac 9**, df 9 (медіана, ранг 5)… Тонкі — ранги 1–4. Тому ac 9 тонке, а df 9 — ні, як на слайді.

<!-- example:step kp-1 -->
```json
{
  "i": 1, "level": "frame", "group": "it1",
  "caption": {"title": "Ітерація 1", "text": "M = 9 (5-те з 9 ребер). Тонкі — ранги 1–4: ab 1, cd 2, ef 6, ac 9. Пробуємо їх видалити."},
  "lecture": "лк07-10 сл.75, лівий малюнок",
  "notes": [{"q": "Q-18", "text": "Тонкі визначено за рангом (вага, порядок ребра): ac 9 — тонке, df 9 — медіана."}],
  "panels": [
    {"type": "row", "children": [
      {"type": "graph", "id": "G", "title": "G", "directed": false, "layout": "main",
       "vertices": {"a": {"state": ["source"]}, "b": {}, "c": {}, "d": {}, "e": {}, "f": {"state": ["sink"]}},
       "edges": {
         "a-b": {"u": "a", "v": "b", "label": "1", "state": ["thin"], "attrs": {"w": 1, "rank": 1}},
         "a-c": {"u": "a", "v": "c", "label": "9", "state": ["thin"], "attrs": {"w": 9, "rank": 4}},
         "a-d": {"u": "a", "v": "d", "label": "14", "attrs": {"w": 14, "rank": 8}},
         "b-c": {"u": "b", "v": "c", "label": "10", "attrs": {"w": 10, "rank": 6}},
         "b-e": {"u": "b", "v": "e", "label": "15", "attrs": {"w": 15, "rank": 9}},
         "c-d": {"u": "c", "v": "d", "label": "2", "state": ["thin"], "attrs": {"w": 2, "rank": 2}},
         "c-e": {"u": "c", "v": "e", "label": "11", "attrs": {"w": 11, "rank": 7}},
         "d-f": {"u": "d", "v": "f", "label": "9", "attrs": {"w": 9, "rank": 5}},
         "e-f": {"u": "e", "v": "f", "label": "6", "state": ["thin"], "attrs": {"w": 6, "rank": 3}}
       }},
      {"type": "column", "children": [
        {"type": "table", "id": "W", "title": "Ваги за рангом",
         "columns": ["ранг", "ребро", "вага"],
         "rows": [
           [1, {"v": "ab", "ref": {"panel": "G", "edge": "a-b"}}, 1],
           [2, {"v": "cd", "ref": {"panel": "G", "edge": "c-d"}}, 2],
           [3, {"v": "ef", "ref": {"panel": "G", "edge": "e-f"}}, 6],
           [4, {"v": "ac", "ref": {"panel": "G", "edge": "a-c"}}, 9],
           [{"v": 5, "state": ["current"]}, {"v": "df", "state": ["current"], "ref": {"panel": "G", "edge": "d-f"}}, {"v": 9, "state": ["current"]}],
           [6, "bc", 10], [7, "ce", 11], [8, "ad", 14], [9, "be", 15]
         ]},
        {"type": "vars", "id": "vars", "items": [
          {"name": "ітерація", "value": 1},
          {"name": "ребер", "value": 9},
          {"name": "M", "value": 9, "state": ["changed"]}
        ]}
      ]}
    ]}
  ]
}
```

**KP-2. Вкладена перевірка s-t-зв'язності (A13), крок 2.** Тонкі ребра тимчасово приховано. Від a: last={a} → neighbors={d} → last={d} → neighbors={a,f}, t=f ∈ neighbors → TRUE.

<!-- example:step kp-2 -->
```json
{
  "i": 4, "level": "detail", "group": "it1.conn",
  "caption": {"title": "Ітерація 1 › s-t-зв'язність, крок 2", "text": "neighbors(last={d}) = {a, f}. t = f ∈ neighbors → TRUE: граф без тонких ребер зв'язний."},
  "lecture": "лк07-10 сл.80",
  "panels": [
    {"type": "row", "children": [
      {"type": "graph", "id": "G", "title": "G без тонких ребер", "directed": false, "layout": "main",
       "vertices": {
         "a": {"state": ["source", "reached"]},
         "b": {"state": ["dim"]}, "c": {"state": ["dim"]}, "e": {"state": ["dim"]},
         "d": {"state": ["reached", "frontier"]},
         "f": {"state": ["sink", "reached", "current"]}
       },
       "edges": {
         "a-b": {"u": "a", "v": "b", "label": "1", "state": ["thin", "hidden"], "attrs": {"w": 1}},
         "a-c": {"u": "a", "v": "c", "label": "9", "state": ["thin", "hidden"], "attrs": {"w": 9}},
         "a-d": {"u": "a", "v": "d", "label": "14", "state": ["examined"], "attrs": {"w": 14}},
         "b-c": {"u": "b", "v": "c", "label": "10", "attrs": {"w": 10}},
         "b-e": {"u": "b", "v": "e", "label": "15", "attrs": {"w": 15}},
         "c-d": {"u": "c", "v": "d", "label": "2", "state": ["thin", "hidden"], "attrs": {"w": 2}},
         "c-e": {"u": "c", "v": "e", "label": "11", "attrs": {"w": 11}},
         "d-f": {"u": "d", "v": "f", "label": "9", "state": ["examined"], "attrs": {"w": 9}},
         "e-f": {"u": "e", "v": "f", "label": "6", "state": ["thin", "hidden"], "attrs": {"w": 6}}
       }},
      {"type": "column", "id": "conn.sets", "children": [
        {"type": "list", "id": "conn.accessible", "title": "accessible", "kind": "set", "items": [
          {"text": "a", "ref": {"panel": "G", "vertex": "a"}}, {"text": "d", "ref": {"panel": "G", "vertex": "d"}}
        ]},
        {"type": "list", "id": "conn.last", "title": "last", "kind": "set", "items": [
          {"text": "d", "ref": {"panel": "G", "vertex": "d"}}
        ]},
        {"type": "list", "id": "conn.neighbors", "title": "neighbors", "kind": "set", "items": [
          {"text": "a", "state": ["muted"]},
          {"text": "f", "state": ["current"], "ref": {"panel": "G", "vertex": "f"}}
        ]},
        {"type": "vars", "id": "vars", "items": [
          {"name": "ітерація", "value": 1}, {"name": "M", "value": 9},
          {"name": "результат", "value": "TRUE", "state": ["emph"]}
        ]}
      ]}
    ]}
  ]
}
```

**KP-3. Ітерація 2: граф незв'язний → стягування товстих.** M = 11. Тонкі df 9 і bc 10; без них a і f не зв'язні. Тонкі відновлено, товсті стягнуто в порядку ce 11, be 15, ad 14 (параметр «порядок стягувань»; на результат не впливає). bc 10 стає петлею і зникає. Лишилось одне ребро → ширина 9.

<!-- example:step kp-3 -->
```json
{
  "i": 9, "level": "frame", "group": "it2",
  "caption": {"title": "Ітерація 2", "text": "M = 11. Без тонких (df 9, bc 10) a і f не зв'язні → тонкі відновлено, товсті (ce 11, be 15, ad 14) стягнуто. Лишилось одне ребро: ширина = 9."},
  "lecture": "лк07-10 сл.75, середній і правий малюнки",
  "events": [
    {"op": "merge_vertices", "panel": "G", "from": ["c", "e"], "into": "m:c,e"},
    {"op": "merge_vertices", "panel": "G", "from": ["b", "m:c,e"], "into": "m:b,c,e"},
    {"op": "remove_edge", "panel": "G", "id": "b-c", "reason": "петля після стягування"},
    {"op": "merge_vertices", "panel": "G", "from": ["a", "d"], "into": "m:a,d"}
  ],
  "panels": [
    {"type": "row", "children": [
      {"type": "graph", "id": "G", "title": "G після стягування", "directed": false, "layout": "main",
       "vertices": {
         "m:a,d": {"label": "ad", "state": ["source", "merged", "added"], "members": ["a", "d"]},
         "m:b,c,e": {"label": "bce", "state": ["merged", "added"], "members": ["b", "c", "e"], "tip": "ізольована; 0-вершини не видаляються (параметр)"},
         "f": {"state": ["sink"]}
       },
       "edges": {
         "m:a,d-f": {"u": "m:a,d", "v": "f", "label": "9", "state": ["path"], "attrs": {"w": 9}, "members": ["d-f"]}
       }},
      {"type": "column", "children": [
        {"type": "table", "id": "W", "title": "Ваги за рангом (до стягування)",
         "columns": ["ранг", "ребро", "вага"],
         "rows": [
           [1, "df", 9], [2, "bc", 10],
           [{"v": 3, "state": ["current"]}, {"v": "ce", "state": ["current"]}, {"v": 11, "state": ["current"]}],
           [4, "ad", 14], [5, "be", 15]
         ]},
        {"type": "vars", "id": "vars", "items": [
          {"name": "ітерація", "value": 2},
          {"name": "M", "value": 11, "state": ["changed"]},
          {"name": "s-t-зв'язний без тонких", "value": "FALSE"},
          {"name": "ребер", "value": 1, "state": ["changed"]},
          {"name": "ширина", "value": 9, "state": ["emph"]}
        ]}
      ]}
    ]}
  ]
}
```

На слайді проміжний кадр «товсті позначено, тонкі зелені» (середній малюнок) — окремий знімок перед KP-3 зі станом `thin` на df і bc. Він тут не наведений, бо нічого нового у форматі не перевіряє.

### 9.3. Джонсон (A5, G4, лк01-06 сл.47)

**Що складне:** граф отримує нову вершину `5` з дугами, а потім втрачає її; ваги переписуються (w → w′, на слайді червоні); інша розкладка для дерева найкоротших шляхів; два вкладені алгоритми (BF один раз, Дейкстра V разів) у згорнутих групах; матриці D′ і D заповнюються поступово; можливий крок «злиття 234» (Q-07).

**Як покрито:** `add_vertex` з `hint` (розкладка ставить 5 під графом), `remove_vertex`; w′ — новий `label` з частиною `changed`, а `attrs` зберігає і `w`, і `w2`; дерево — окрема панель з `layout:"johnson.tree"`; підзапуски — групи `bf` і `dij.1…dij.4`, панелі підалгоритму з префіксом (`dij1.Q`); D′ і D — `matrix` з `null` для ще не обчислених рядків. Якщо Іван вирішить, що «234» — крок (Q-07), це ще одна панель з подією `merge_vertices`. Нового в форматі для цього не треба.

**J-1. Додано вершину 5 і дуги нульової ваги.**

<!-- example:step johnson-1 -->
```json
{
  "i": 1, "level": "frame", "group": "prep",
  "caption": {"title": "Крок 1", "text": "Додаємо нову вершину 5 і дуги 5→v вагою 0 до всіх вершин."},
  "lecture": "лк01-06 сл.46–47",
  "events": [
    {"op": "add_vertex", "panel": "G", "id": "5", "hint": {"near": ["1", "2", "3", "4"], "dx": 0, "dy": 0.55}},
    {"op": "add_edge", "panel": "G", "id": "5>1"}, {"op": "add_edge", "panel": "G", "id": "5>2"},
    {"op": "add_edge", "panel": "G", "id": "5>3"}, {"op": "add_edge", "panel": "G", "id": "5>4"}
  ],
  "panels": [
    {"type": "row", "children": [
      {"type": "graph", "id": "G", "title": "G′ = G + {5}", "directed": true, "layout": "main",
       "vertices": {
         "1": {}, "2": {}, "3": {}, "4": {},
         "5": {"state": ["source", "added"]}
       },
       "edges": {
         "1>2": {"u": "1", "v": "2", "label": "3", "attrs": {"w": 3}},
         "1>3": {"u": "1", "v": "3", "label": "8", "attrs": {"w": 8}},
         "2>4": {"u": "2", "v": "4", "label": "1", "attrs": {"w": 1}},
         "3>2": {"u": "3", "v": "2", "label": "4", "attrs": {"w": 4}},
         "4>1": {"u": "4", "v": "1", "label": "2", "attrs": {"w": 2}},
         "4>3": {"u": "4", "v": "3", "label": "-5", "attrs": {"w": -5}},
         "5>1": {"u": "5", "v": "1", "label": "0", "state": ["added"], "attrs": {"w": 0}},
         "5>2": {"u": "5", "v": "2", "label": "0", "state": ["added"], "attrs": {"w": 0}},
         "5>3": {"u": "5", "v": "3", "label": "0", "state": ["added"], "attrs": {"w": 0}},
         "5>4": {"u": "5", "v": "4", "label": "0", "state": ["added"], "attrs": {"w": 0}}
       }},
      {"type": "table", "id": "h", "title": "h(v)", "columns": ["v", "1", "2", "3", "4"], "rows": [["h", null, null, null, null]]}
    ]}
  ]
}
```

**J-2. Підсумок групи «Беллман–Форд від 5» (група згорнута).** h = (0, −1, −5, 0). Дерево найкоротших шляхів малюється в окремій групі розкладки, як угорі праворуч на слайді.

<!-- example:step johnson-2 -->
```json
{
  "i": 7, "level": "frame", "group": "bf",
  "caption": {"title": "Беллман–Форд від 5 — підсумок", "text": "Від'ємних циклів немає. h(1)=0, h(2)=−1, h(3)=−5, h(4)=0."},
  "lecture": "лк01-06 сл.47, угорі праворуч",
  "panels": [
    {"type": "row", "children": [
      {"type": "graph", "id": "G", "title": "G′ = G + {5}", "directed": true, "layout": "main",
       "vertices": {"1": {}, "2": {}, "3": {}, "4": {}, "5": {"state": ["source"]}},
       "edges": {
         "1>2": {"u": "1", "v": "2", "label": "3", "attrs": {"w": 3}},
         "1>3": {"u": "1", "v": "3", "label": "8", "attrs": {"w": 8}},
         "2>4": {"u": "2", "v": "4", "label": "1", "attrs": {"w": 1}},
         "3>2": {"u": "3", "v": "2", "label": "4", "state": ["tree"], "attrs": {"w": 4}},
         "4>1": {"u": "4", "v": "1", "label": "2", "attrs": {"w": 2}},
         "4>3": {"u": "4", "v": "3", "label": "-5", "state": ["tree"], "attrs": {"w": -5}},
         "5>1": {"u": "5", "v": "1", "label": "0", "state": ["tree"], "attrs": {"w": 0}},
         "5>2": {"u": "5", "v": "2", "label": "0", "attrs": {"w": 0}},
         "5>3": {"u": "5", "v": "3", "label": "0", "attrs": {"w": 0}},
         "5>4": {"u": "5", "v": "4", "label": "0", "state": ["tree"], "attrs": {"w": 0}}
       }},
      {"type": "graph", "id": "T", "title": "Дерево найкоротших шляхів від 5", "directed": true, "layout": "johnson.tree",
       "vertices": {
         "5": {"state": ["source"]},
         "1": {"badge": "h(1)=0", "attrs": {"h": 0}},
         "2": {"badge": [{"text": "h(2)=−1", "state": ["changed"]}], "attrs": {"h": -1}},
         "3": {"badge": [{"text": "h(3)=−5", "state": ["changed"]}], "attrs": {"h": -5}},
         "4": {"badge": "h(4)=0", "attrs": {"h": 0}}
       },
       "edges": {
         "5>1": {"u": "5", "v": "1", "state": ["tree"]},
         "5>4": {"u": "5", "v": "4", "state": ["tree"]},
         "4>3": {"u": "4", "v": "3", "state": ["tree"]},
         "3>2": {"u": "3", "v": "2", "state": ["tree"]}
       }},
      {"type": "table", "id": "h", "title": "h(v)", "columns": ["v", "1", "2", "3", "4"],
       "rows": [["h", {"v": 0, "state": ["changed"]}, {"v": -1, "state": ["changed"]}, {"v": -5, "state": ["changed"]}, {"v": 0, "state": ["changed"]}]]}
    ]}
  ]
}
```

**J-3. Вкладена Дейкстра від 1 на вагах w′ (група `dij.1`), вилучено 4.** Вершину 5 уже видалено. Ваги w′: 1→2 4, 1→3 13, 2→4 0, 3→2 0, 4→1 2, 4→3 0. Стан після вилучення 1(0), 2(4) і 4(4): L(3) = min(13, 4+0) = 4. D′ і D заповнюються рядками після кожного запуску Дейкстри, тому поки що вони порожні.

<!-- example:step johnson-3 -->
```json
{
  "i": 12, "level": "detail", "group": "dij.1",
  "caption": {"title": "Дейкстра від 1 (ваги w′) › крок 3", "text": "Вилучено 4 (L=4). 4→3: L(3) = min(13, 4+0) = 4. 4→1: 1 вже постійна."},
  "lecture": "лк01-06 сл.47, D′ рядок 1",
  "panels": [
    {"type": "row", "children": [
      {"type": "graph", "id": "G", "title": "G з вагами w′", "directed": true, "layout": "main",
       "vertices": {
         "1": {"state": ["source", "final"], "badge": "0"},
         "2": {"state": ["final"], "badge": "4"},
         "4": {"state": ["final", "current"], "badge": "4"},
         "3": {"state": ["frontier"], "badge": [{"text": "4", "state": ["changed"]}]}
       },
       "edges": {
         "1>2": {"u": "1", "v": "2", "label": [{"text": "4", "state": ["changed"]}], "state": ["tree"], "attrs": {"w": 3, "w2": 4}},
         "1>3": {"u": "1", "v": "3", "label": [{"text": "13", "state": ["changed"]}], "state": ["examined"], "attrs": {"w": 8, "w2": 13}},
         "2>4": {"u": "2", "v": "4", "label": [{"text": "0", "state": ["changed"]}], "state": ["tree"], "attrs": {"w": 1, "w2": 0}},
         "3>2": {"u": "3", "v": "2", "label": [{"text": "0", "state": ["changed"]}], "attrs": {"w": 4, "w2": 0}},
         "4>1": {"u": "4", "v": "1", "label": [{"text": "2", "state": ["changed"]}], "state": ["examined"], "attrs": {"w": 2, "w2": 2}},
         "4>3": {"u": "4", "v": "3", "label": [{"text": "0", "state": ["changed"]}], "state": ["examined", "tree"], "attrs": {"w": -5, "w2": 0}}
       }},
      {"type": "column", "children": [
        {"type": "list", "id": "dij1.Q", "title": "Черга (Дейкстра від 1)", "kind": "set", "items": [
          {"text": "3", "key": 4, "state": ["head"], "ref": {"panel": "G", "vertex": "3"}}
        ]},
        {"type": "table", "id": "h", "title": "h(v)", "columns": ["v", "1", "2", "3", "4"], "rows": [["h", 0, -1, -5, 0]]},
        {"type": "matrix", "id": "Dp", "title": "D′", "rows": ["1", "2", "3", "4"], "cols": ["1", "2", "3", "4"],
         "cells": [[null, null, null, null], [null, null, null, null], [null, null, null, null], [null, null, null, null]]},
        {"type": "matrix", "id": "D", "title": "D", "rows": ["1", "2", "3", "4"], "cols": ["1", "2", "3", "4"],
         "cells": [[null, null, null, null], [null, null, null, null], [null, null, null, null], [null, null, null, null]]}
      ]}
    ]}
  ]
}
```

Після `dij.1` рядок 1 D′ = (0, 4, 4, 4), а рядок 1 D = (0, 3, −1, 4) за формулою D(u,v) = D′(u,v) − h(u) + h(v). Фінальний знімок має повні D′ і D з еталону SPEC A5. Видалення вершини 5 відбувається у знімку між J-2 і J-3 (подія `remove_vertex`, вершина-привид `removed`).

### 9.4. Що перевірка виявила і що змінено у форматі

Щоб усі три випадки описувались без натяжок, довелося ввести такі рішення:

1. **Підпис вершини ≠ id** (Дініц: рівні в G_L). Звідси поля `label` / `badge` / `tip` замість одного «імені».
2. **Id злитих вершин з префіксом `m:`.** Склейка `ad` зіткнулася б з числовими іменами (1+2 → «12»).
3. **Ланцюжки злиттів у межах одного кроку** (`c,e → ce → bce`). Тому `events` — впорядкований список, а не множина.
4. **Привиди (`removed`).** Без них на кадрі не видно, що насичена дуга зникла.
5. **Окрема група розкладки** для дерева в Джонсоні. Тому `layout` — поле панелі, а не всього кроку.
6. **`notes` з номером Q-xx.** Еталон і слайд розходяться (Q-25), і це має бути видно в плеєрі, а не лише в тесті.
7. **keyframe + patch.** Без цього траси на мережі_2 не вміщаються в пам'ять (§4.2).

---

## 10. Як архітектура витримує будь-яку відповідь на Q-01…Q-31

| Q | Що змінюється у відповідь | Механізм |
|---|---|---|
| Q-01 орієнтованість мережі_1 | значення за замовчуванням | `directed_hint` адаптера + перемикач |
| Q-02 гранулярність | нічого | `level: frame/detail`, режим плеєра |
| Q-03 ties | `default` точок `*_tie` | правила `name_asc` / `insertion_fifo` / … |
| Q-04 порядок дуг BF | `default` параметра `edge_order` | `order` / `rule` / `script` |
| Q-05 множення матриць | `default` enum | параметр `variant` |
| Q-06 вкладені BF/Дейкстра | `collapsed` груп | групи Tracer |
| Q-07 «234» | +1 знімок | `merge_vertices`, нічого нового в ядрі |
| Q-08 зупинка k-шляхів | `default` bool | параметр |
| Q-09 пунктир | правило стану `dead` | словник + тема |
| Q-10 adf | гілка в алгоритмі A6 | параметр `mode` |
| Q-11, Q-12, Q-13 Йєн | `default` параметрів | `clear_B`, `remove_root_vertices`, точка вибору `B_tie` |
| Q-14 мітка джерела | рядок підпису | параметр `source_label` → `badge` (`0` / `∞` / `—`) |
| Q-15 корзини | `default` параметрів | `s_schedule`, `split` (equal/median), `lo`, `hi` |
| Q-16 двійкова черга | `default` enum + панелі | параметр `update` (increase_key/lazy); `list kind:heap` + `graph layout:"heap"` |
| Q-17, Q-18, Q-19 KP | правила медіани, тонких, L/H | параметри `median`, `thin_rule`, `lh_update` |
| Q-20 neighbors | `default` bool | параметр `early_stop` |
| Q-21 Lab5 | **закрито:** файли є, s/t задано підписами | адаптер `labeled_matrix` + `xlsx_min` |
| Q-22 шлях ФФ | правило або сценарій | параметр `path_rule`: `dfs` / `bfs` / `script` + `script` (етап 4); `manual` — пізніше |
| Q-23 розщеплення | крок або одразу | параметри `split_as_step`, `vertex_caps` (текст «4:40», етап 4) |
| Q-32 вершина «номер варіанта» в мережі_1 | значення параметра | `vertex_caps` задає користувач |
| Q-24 напрямки G-KPd | дані прикладу | `examples/g_kpd.py` |
| Q-25 f=4/7 | еталон | `notes` + маркер `q` у тесті |
| Q-26 порядок push-relabel | правило або сценарій | параметр `pr_rule`: `fifo` / `script` + `script` (вершини проходів, етап 4); `manual` — пізніше |
| Q-27 помилки слайдів | еталон | `notes` + маркер `q` |
| Q-28, Q-29, Q-30 | `default` правил | параметри `initial_order` (A18), `hl_tie` (A19); «розрядка витоку» = насичення дуг з s (етап 4) |
| Q-31 товсте ребро на сл.66 | стан ребер у кадрі «Результат» | `tree` / `path` у `engine.py` |

---

## 11. Що перевірити на етапі 3 (прототип) і план

1. **Pyodide в артефакті — зроблено.** jsdelivr не годиться: `connect-src` не пускає `fetch` за .wasm і stdlib, і `loadPyodide` зависає. Тому ядро береться з файлів артефакту, запуск іде спершу у воркері, а при збої — в основному потоці, з таймаутом і текстом помилки (§1).
2. **Capability `downloads` — зроблено:** SVG, PNG і JSON траси зберігаються через діалог переглядача. Запасний варіант — «Копіювати SVG».
3. Прототип наскрізного шляху на одному алгоритмі: адаптер → `Graph` → A1 → Tracer → JSON → плеєр → експорт. Потім A16 як найважчий за панелями.

---

## 12. Стан реалізації (етап 4)

**Артефакт:** «SMGN — алгоритми на графах», https://claude.ai/artifact/MEkuhhKccvdTA9v6PATdQd (slug `a3e2807a-f4dd-4fec-80bd-17a93c2a8d8a`), capability `downloads`. У файлах артефакту лежить усе: `index.html`, `app/`, `py/` (і `.py`, і `manifest.json`), `vendor/pyodide/`, `tests/`, `tools/`, `SPEC.md`, `ARCHITECTURE.md`. Щоб продовжити: забрати файли (`list_files` + `read_file`), запустити `pytest tests`, а перед публікацією — `python3 tools/build_manifest.py`.

**Зроблено:**

| Шар | Файли | Примітка |
|---|---|---|
| Модель | `model/graph.py`, `model/ids.py` | id ребер `u>v` / `u-v`, паралельні `#2`, натуральне сортування |
| Адаптери | `io/grid.py`, `io/matrix_text.py`, `io/edge_list.py`, `io/labeled_matrix.py`, `io/detect.py`, `io/graph_input.py` | матриця методички, матриця з роздільниками (пробіл, `,`, `;`, таб, `inf`/`∞`/`-`), список ребер з необов'язковим заголовком; симетрична матриця → підказка «неор.»; матриця з підписами (блок Lab5 з Excel, s/t з підписів; етап 4, лаба 5) |
| Алгоритм | `algo/shortest/dijkstra.py` + `base.py`, `registry.py`, `rules.py` | A1: кадри (`frame`) як на слайді + дрібні кроки (`detail`) на кожне ребро; параметри `source`, `target`, `ties` (`name_asc` / `insertion`, Q-03) |
| Алгоритми лаби 1 (етап 4) | `algo/shortest/bellman_ford.py`, `floyd_warshall.py`, `matrix_mult.py`, `johnson.py`, `common.py` | A2 (`edge_order`, Q-04), A3 (L⁽ᵏ⁾ + prev), A4 (`variant` plain/squaring, Q-05), A5 (підзапуски BF і V×Дейкстра через `tracer.sub`, Q-06 — кроки підзапусків `detail`); деталі — у блоках «Реалізація» SPEC A2–A5 |
| Tracer | `trace/tracer.py`, `trace/trace.py`, `trace/states.py`, `trace/schema/step.schema.json` | `explain` (§4.6): `tr.explain`, перенесення рядків дрібних кроків у кадр, ізоляція підзапусків; будівники `graph` / `list` / `table` / `matrix` / `vars`, підписи з `changed`, перехідні стани, привиди, події, групи, підзапуски (`sub`, слот `@sub`), `record_choice`; лише повні знімки |
| API | `api.py` | `init` / `parse` / `run`, помилки повертаються як `{ok:false, error}` |
| JS | `app/bridge` (`py-core.js`, `py-worker.js`, `py-client.js`), `store`, `player`, `render` (graph, list, table/matrix, vars, text), `theme` (lecture), `layout`, `ui/params-form.js`, `export` | плеєр ←/→/Home/End/пробіл, режими «Кадри лекції» і «Детально», стрічка кроків, перетягування вершин зі збереженням у `localStorage`, підсвітка вершини при наведенні на елемент черги, експорт SVG/PNG/JSON, відкриття траси .json; панель «Пояснення кроку» (`render/explain.js`); галочки «в експорт» на стрічці, «Експорт ітерацій» (HTML для друку/PDF) і «PNG вибраних (.zip)» (§8.2); на вузькому екрані панелі стають у стовпець |
| Алгоритми лаби 2 (етап 4) | `algo/kshortest/k_shortest.py`, `yen.py`, `common.py` | A6 (`queue` arrays/elements, `stop_at_target` Q-08, `ties` fifo/name_asc Q-03; купа масивів — `table` з `orientation: "columns"`), A7 (`b_mode` Q-11, `root_mode` Q-12, `b_ties` Q-13; вкладена Дейкстра — підзапуск A1 через `tracer.sub`); деталі — у блоках «Реалізація» SPEC A6–A7 |
| Тести | `tests/test_a01…a16_*.py`, `test_a17_push_relabel.py`, `test_a18_a19_push_relabel.py`, `test_widest_random.py`, `test_kp_random.py`, `test_flow_random.py`, `test_io_matrix.py`, `test_io_labeled.py`, `test_trace_schema.py`, `golden/a01…a17_*.py`, `views.py` (+ `dinic_view`) | 526 тестів (+ `test_explain.py`: 60); лаба 5: A17 — G-Flow (с.22, сл.103: h, e і c_f у кадрах 1–9 при сценарії «a c b d d b c a», кадр 9 — h_a = 3 і кадр 4 «Relabel b», Q-27; переповнені — `overflow`, решта — `idle`, змінена h червона, змінені дуги `examined`; дрібний крок на кожну операцію; фінал сл.104 — потік 23 і потоки по дугах), A18/A19 — потік G-Flow (Q-29), лише припустимі операції, «на голову L», розрядка найвищої вершини; M5-1 — 95 у всіх трьох; властивості висот сл.105 на кожному кроці; `test_flow_random.py` — A17–A19 = розріз і оцінки сл.106; A16 — G-Flow (с.13, сл.94: рівні G_L і тупик a, дуги G_L кожної фази, блокуючі потоки P₁/P₂, G_f і привиди насичених дуг після кожного шляху, G з f/c на початку фази 2, «G_L незв'язний», «Network flow» з f/c; фаза 2 — c_min = 7, Q-25), M5-1 — потік 95; `test_flow_random.py` ще й A16 = розріз і «dist(t) зростає з кожною фазою, фаз ≤ V−1»; A14 — G-Flow (лк11-12 с.6–7, сл.87–88: шлях, c_min, товсті дуги і залишкова мережа після кожної з 5 ітерацій, «Network capacities − Residual capacities = Network flow»), A15 — G-Flow (с.11, сл.92: шари BFS, шляхи, залишкова мережа і пунктирні штучні дуги, «not connected», «Network flow»), обмеження вершини (розщеплення, потік 17 на G-Flow з c:5); `test_flow_random.py`: A14 (DFS, BFS) = A15 = мінімальний розріз перебором на 40 мережах, з обмеженням вершини — на 20; `test_io_labeled.py`: блок вар. 1 Lab5_1 (45 дуг); лаба 4: A11 — G5 (лк07-10 с.28, сл.75: M, тонкі, зв'язність, злиті вершини ad / bce, ширина 9), A12 — G-KPd (с.32, сл.79: M, T, L, H на кожній ітерації, «Final graph» з 8 дуг, ширина 7), A13 — G-Conn (с.34, сл.81: accessible / last / neighbors); A11 = A12 = перебір на 60 випадкових графах (з повторами ваг); A8: G-W (лк07-10 с.19, сл.66 — відсортовані ребра, мітки, черга-множина, стеки комірок і затінена комірка в кожному кадрі), A10: та сама черга-множина + властивість купи на кожному кроці, A9: G-W (с.23, сл.70 — корзини, номери і кольори ребер, cap, k_min, видалені ребра на кожній ітерації); A8 = A9 = A10 = перебір на 40 випадкових графах; A6: G5 (лк07-10 с.7, сл.54 — купа масивів і купа елементів, с.4 — результат), A7: G-Yen (с.13, сл.60) — усі кадри збігаються; раніше: еталони G5 (A1), G-BF (A2), G4 (A3, A5), G-CLRS-5 (A4) збігаються з лк01-06 с.28, 32, 37, 41–42, 47; схема перевіряється на кожному кроці кожної пари «приклад × алгоритм»; Джонсон == Флойд–Уоршелл == множення матриць |
| Алгоритми лаби 3 (етап 4) | `algo/widest/engine.py`, `container.py`, `binheap.py`, `buckets.py`, `common.py` | каркас `WidestDijkstra` (max-min Дейкстра, гачки черги `q_*`); A8 (`cell` stack/vector, `source_label` Q-14; контейнерна черга — `table` index/edge/weight/stack, рядків стека стільки, скільки найглибша комірка, верх першим), A10 (`update` increase_key/lazy Q-16; купа — `list kind:"heap"` + `graph` `HT` з розкладкою `heap`), A9 (`s_schedule`, `split`, `lo`, `hi` Q-15; вкладений A8 — підзапуск через `tracer.sub` на номерах корзин); деталі — у блоках «Реалізація» SPEC A8–A10 |
| Алгоритми лаби 4 (етап 4) | `algo/stwidest/kp_undirected.py`, `kp_directed.py`, `st_connectivity.py`, `common.py`; `model/ops.py` | A13 (`source`, `target`; Q-20 — neighbors збирається повністю; ребра з атрибутом `hidden` пропускаються, `show_states` — стани батька на малюнку), A11 (`thin_rule` rank/value Q-17/Q-18, `drop_isolated`; вкладений A13 — підзапуск `tracer.sub`, групи `itK.conn`; стягування — `ops.merge`, події `merge_vertices`), A12 (`median` mean/lower/upper Q-18, `lh_rule` weights/median Q-19; T — стан `thin`+`trial`; вкладений A13); деталі — у блоках «Реалізація» SPEC A11–A13 |
| Алгоритми лаби 5 (етап 4) | `algo/flow/engine.py`, `ford_fulkerson.py`, `edmonds_karp.py`, `dinic.py`, `push_relabel.py`, `relabel_to_front.py`, `highest_label.py`, `preflow.py`, `common.py`; `model/ops.py: split` | каркас `AugmentingPaths` (гачки `prepare`, `find_path`, `draw_no_path`, `final`), залишкова мережа `Residual` (одна дуга на впорядковану пару, c_f, f = max{0, c − c_f}); A14 (`path_rule` dfs/bfs/script + `script` Q-22, `vertex_order`, `dash_reverse`), A15 (BFS з шарами — дрібний крок, `vertex_caps` + `split_as_step` Q-23); кадр ітерації — пара графів `It` / `Gf`, фінал — `C`/`R`/`F` (A14) або `F` (A15); A16 (`dinic.py`, власний цикл фаз на `Residual`: повний BFS → рівні, G_L = дуги з dist+1, DFS у G_L з поверненням; три графи `G` (f/c) / `Gf` / `GL` (підпис вершини — рівень, ім'я — `tip`, тупики — `dead_end`, недосяжні — «∞» + `dim`), список `paths` «Блокуючий потік», фінал `F` з f/c — як у §9.1); A17–A19 (`preflow.py`: `Preflow` поверх `Residual` — h, e, фіксовані списки сусідів, `push` / `relabel`, лічильники; `PushRelabelBase` — прохід вершини = кадр «[Relabel u]; Push uv, …» з дрібним кроком на кожну операцію, розрядка через припустимі дуги для A18/A19; панелі `G` «Transport network, G», `Gf` «Residual capacities» з `badge` «h=…, e=…», `vars` з лічильниками, черга `Q` (A17) / список `L` з it (A18) / таблиця `B` векторів за висотою (A19); фінал — `Gf` + `F` «Network flow»); деталі — у блоках «Реалізація» SPEC A14–A19 |
| Приклади | `examples/__init__.py` | G5, G-BF, G-CLRS-5, G4, G-Yen, G-W, G-KPd, G-Conn, G-Flow (A14 — шляхи сл.87 сценарієм, A15, A16, A17 — вершини сл.103 сценарієм, A18, A19), M5-1 (A14–A19) (мережа_1 лаби 5, вар. 1, блок з Excel), М1 з параметрами для кожного алгоритму; при зміні алгоритму в UI вантажиться його еталонний приклад |

**Відкладено:** patch-і (keyframe+patch, `trace-store.js`), ручний вибір (`NeedChoice`, діалог вибору; `script` є лише як параметр A14 і A17), тема `contrast`, читання `.xlsx` і кілька блоків «Вар. N» на аркуші (Lab5; вставка одного блоку з Excel працює), групи в плеєрі (згортання), анімація за `events`, автоматична розкладка шарами/силою (зараз коло або позиції прикладу), pyodide-димовий тест у node.

**Двійкова купа як дерево (A10).** Вузли дерева — позиції масиву `h:1…h:n` (підпис — вершина графа, мітка — ключ), ребра `h:⌊i/2⌋–h:i`. Позиції ставить `layout-store.place()` за подіями `add_vertex` з `hint`: `h:1` — у (0.5; 0), решта — відносно `h:1` за рівнем і місцем у рівні. Ядро рендера не змінювалось; приклад може задати позиції групи `heap` у `layouts` (G-W так і робить).

**Рішення етапу 3, яких лекція не фіксує** (позначено [П]):
- Кадр 0: у черзі показано `a` (L=0), хоча на слайді множини над кадром 0 немає. Решта кадрів збігається зі слайдом.
- Ребра до `prev` мають стан `tree` (темно-сині), розглянуті на кроці — `examined` (чорні). На слайді ребра не виділено.

---

## 13. Standalone-збірка (GitHub Pages / будь-який статичний хостинг)

Окрема збірка з тих самих файлів, що й артефакт (версія артефакту 1797469866-03d7). Артефакт не змінювався; відмінності лише такі:

| Що | Артефакт | Standalone |
|---|---|---|
| Збереження файлів (§8.2) | capability `downloads` (`window.claude.use`), запасний варіант — буфер обміну | `app/export/deliver.js`: `Blob` + `<a download>`; кнопки SVG/PNG/JSON/ZIP видно завжди |
| Стандартна бібліотека Python (§1) | `python_stdlib.json` → zip у пам'яті (сервіс не віддавав .zip) | оригінальний `vendor/pyodide/python_stdlib.zip`; `tools/build_stdlib_json.py` вилучено |
| Ядро Pyodide | файли артефакту | ті самі байти: `pyodide.js`, `pyodide.asm.js`, `pyodide.asm.wasm`, `pyodide-lock.json` збігаються з npm-пакетом `pyodide@0.28.3` (sha256) |
| `py/manifest.json` | обов'язковий (сервіс не віддавав .py) | лишився як оптимізація: один запит замість ~55; `tools/build_manifest.py --check` перевіряє актуальність |
| `<meta name="claude:search">` | є | замінено на `<meta name="description">`; додано вбудований favicon і `.nojekyll` |

Без змін: порядок запуску воркер → основний потік, сторожовий таймер 25 с (§1, §3.2). `py-core.js` і далі сам качає `.wasm` і `python_stdlib.zip` з прогресом (щоб таймер не спрацював на повільній мережі) і віддає їх Pyodide через підміну `fetch`. Зовнішніх запитів (CDN) немає — збірка працює й офлайн з локального сервера. Сайт можна розміщувати в підкаталозі (`https://<нік>.github.io/<репозиторій>/`): усі шляхи відносні.

Перевірено (17.12.2026): `python3 -m http.server`, Chrome через Playwright, сайт у підкаталозі `/smgn/`; G5 → A1 Дейкстра: 7 кадрів, підписи збігаються з трасою Python (лк01-06 с.28), обидва шляхи запуску (воркер і основний потік), п'ять завантажень (SVG, PNG, JSON, HTML ітерацій, ZIP з PNG), 0 зовнішніх запитів, 0 помилок у консолі; pytest — 526 пройдено.

## Журнал змін

- v2.9 («Експорт ітерацій»): у знімку нове необов'язкове поле `explain` (§4.4, §4.6) — детальне пояснення кроку з формулами й числами; `Tracer.explain()` і параметр `commit(explain=…)` (§4.1); заповнено для всіх 19 алгоритмів (формули й позначення лекцій; шлях потокових — спільні `cf_snapshot` / `explain_augment` / `explain_flows` у `algo/flow/common.py`, push-relabel — `op_explain` у `preflow.py`, операції `push`/`relabel` тепер повертають значення «до»). UI: панель «Пояснення кроку», галочки на стрічці кроків, «Експорт ітерацій» і PNG вибраних кроків одним ZIP (§8.2; нові `render/explain.js`, `export/iterations.js`, `export/zip.js`). Тести: `test_explain.py` (§7.2), разом 526. Словник станів, рендер панелей і плеєр не змінювались.
- v2.8 (етап 4, лаба 5): A17 базовий push-relabel, A18 «підняти у голову», A19 розрядка найвищої вершини — плагіни `algo/flow/push_relabel.py`, `relabel_to_front.py`, `highest_label.py` на спільному каркасі `algo/flow/preflow.py` (поверх `Residual` з `common.py`). Новий стан вершини `idle` (`states.py`, схема §4.4, тема `lecture`, §5.1); у темі `lecture` `overflow` тепер блакитний (як на сл.103), `terminal` має темний колір мітки. `badge`/`label` у Tracer приймають розмічений текст (список частин, §4.1) — формат знімка не змінився (`rich` уже був масивом сегментів). Приклади G-Flow і M5-1 мають параметри A17–A19. Ядро рендера і плеєр не змінювались.
- v2.7 (етап 4, лаба 5): A16 Дініц — плагін `algo/flow/dinic.py` (id `dinic`) на `Residual` з `common.py`; формат знімка — як у §9.1 (три графи `G`/`Gf`/`GL`, у G_L `label` = рівень, `tip` = ім'я, `dead_end`); `views.dinic_view` (§7.1); G-Flow і M5-1 мають параметри A16. Рендер (`render/panels/graph.js`): підписи пари зустрічних майже вертикальних дуг ставляться по різні боки (`text-anchor` start/end), бо «0/10» і «0/4» на a⇄c накладалися. Tracer, схема знімка, словник станів і плеєр не змінювались.
- v2.6 (етап 4, лаба 5): A14, A15 як плагіни в `algo/flow/` (каркас `engine.py`, `common.py`); `model/ops.py: split` (§2.1); новий стан вершини `terminal` (`states.py`, схема §4.4, тема `lecture`, §5.1), `flow` у темі `lecture` — червоний; адаптер `io/labeled_matrix.py` + формат `labeled` у `detect.py` і в списку форматів UI (§2.3, `index.html`, підпис формату в `main.js`); розміщення v′ і v″ — через наявні `add_vertex` + `hint` (§6); приклади G-Flow, M5-1. Ядро рендера, плеєр і Tracer не змінювались.
- v2.5 (етап 4, лаба 4): A11, A12, A13 як плагіни в `algo/stwidest/`; `model/ops.py: merge` (§2.1); `members(ids)` у будівника вершин і ребер (поле `members` уже було в схемі); новий стан ребра `trial` (`states.py`, схема §4.4, тема `lecture`, §5.1); розміщення злитої вершини за подією `merge_vertices` у `layout-store.place()` (§6); приклади G-KPd, G-Conn; G5, G-W, М1 мають параметри для A11/A12. Ядро рендера і плеєр не змінювались.
- v2.4 (етап 4, лаба 3): A8, A9, A10 як плагіни в `algo/widest/` (спільний каркас `engine.py`); нові стани вершин `queued`, `settled` і ребер `relaxed`, `bucket1`…`bucket5` (`states.py`, схема §4.4, тема `lecture`, §5.1); двійкова купа як дерево — `graph` з розкладкою `heap`, позиції через `add_vertex` + `hint` (§12); приклад G-W; М1 має параметри для A8–A10. Ядро рендера, плеєр і Tracer не змінювались.

- v2.3 (етап 4, лаба 2): A6 і A7 як плагіни в `algo/kshortest/`; новий стан клітинки `loop` (`states.CELL`, схема §4.4, тема `lecture`); уточнено, як `table` з `orientation: "columns"` подає купу масивів (§4.4); приклад G-Yen; G5 і М1 мають параметри для A6/A7. Ядро рендера і Tracer не змінювались.
- v2.2 (етап 4, лаба 1): A2–A5 як плагіни; `Tracer.matrix`, підзапуски `Tracer.sub` + `SubTracer` (§3.2), підписи з `changed`; `hint.dx/dy` — у координатах розкладки (§6, J-1); `layout-store.place()` і `inherit: main` для інших груп; приклади G-BF, G-CLRS-5, G4; `api.handle` повертає `max_steps` як помилку JSON. Схема знімка (§4.4) і словник станів (§5.1) не змінювались.

- v1 (етап 2): перша версія. Паралельно в SPEC.md оновлено Q-21 і розділ «Lab 5 / дані»: файли Lab5_1.xlsx і Lab5_2.xlsx тепер у проєкті, формат описано в §2.3.
- v2.1 (етап 3, виправлення): з'ясовано, чому артефакт не стартував (CSP `connect-src` блокує jsdelivr, `loadPyodide` зависає). CDN прибрано, додано `py-core.js`, ланцюжок «воркер → основний потік», сторожовий таймер 25 с і помилку з причиною замість спінера. Оновлено §1, §11, §12.
- v2 (етап 3): Pyodide-завантажувач перевірено. `.zip` і `.py` сервіс артефактів не віддає, тому `manifest.json` містить вміст файлів, а stdlib запасного ядра лежить як `python_stdlib.json`. `downloads` перевірено. Додано §12 «Стан реалізації»; у §4.2 зазначено, що поки пишуться лише повні знімки. Схема знімка (§4.4) і словник станів (§5.1) не змінювались.
