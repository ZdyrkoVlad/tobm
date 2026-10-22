# Walkthrough: OWL → Lean 4 Translation & Verification Pipeline (`Lean_connection`)

Модуль `Lean_connection` надає повноцінний наскрізний пайплайн для:
1. **Статичної верифікації онтологій OWL/RDF** (таксономії класів, диз'юнктності, виведення екземплярів та реляційних фактів у конкретному зрізі сцени).
2. **Часового різонінгу (Temporal Reasoning / MTCQ)** над послідовностями онтологічних кадрів (`.kbs`), з підтримкою метричної часової логіки LTLf ($G$, $F$, $X$, $U$, $U_{[a,b]}$), автоматичного model checking та дедуктивного доведення теорем у ядрі **Lean 4**.

---

## 1. Архітектура та компоненти модуля

Всі компоненти розміщені в директорії [`Lean_connection/`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/):

| Файл | Призначення |
|---|---|
| [`TemporalRules.lean`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/TemporalRules.lean) | Окрема бібліотека Lean 4: інтерфейс `TrafficModel`, оператори LTLf та 4 універсальні правила дорожньої безпеки (з англомовними коментарями) |
| [`lakefile.lean`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/lakefile.lean) | Конфігурація Lean 4 Lake package для збірки та імпорту бібліотеки `TemporalRules` |
| [`temporal_parser.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/temporal_parser.py) | Парсер послідовностей кадрів `.kbs` (`KBSParser`) та запитів `.tcq` (`TCQParser`) у типізоване AST |
| [`temporal_lean_generator.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/temporal_lean_generator.py) | Модульний генератор Lean 4: створює екземпляр траси `TrafficModel Ind`, підключає правила через `import TemporalRules` та формує теореми `theorem ... := by rfl` |
| [`owl_parser.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/owl_parser.py) | Парсер RDF/XML та OWL у модель `OntologyModel` із санітизацією ідентифікаторів під Lean 4 |
| [`lean_generator.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/lean_generator.py) | Генератор статичного коду Lean 4 (`minimal` без залежностей та `mathlib` через `Set`) |
| [`query_generator.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/query_generator.py) | Генератор цільових теорем виведення (транзитивність підкласів, інстанціація, просторові відношення) |
| [`verify.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/verify.py) | Раннер верифікації Lean 4: виклик компілятора `lean`, середовища `lake env`, верифікація теорем у ядрі та виконання модельного чекера `lean --run` |
| [`owl2lean.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/owl2lean.py) | Головна консольна утиліта CLI з командами `translate`, `verify`, `batch`, `temporal`, `tbox` |
| [`templates/auto_ontology.lean`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/templates/auto_ontology.lean) | Еталонний зразок статичної формалізації дорожньої онтології в Lean 4 |
| [`test_temporal.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/test_temporal.py) | Набір юніт- та інтеграційних тестів для часового різонінгу та правил `.tcq` |
| [`test_pipeline.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/test_pipeline.py) | Регресійні тести статичного транслятора та верифікатора |

---

## 2. Модульна бібліотека правил `TemporalRules.lean`

Правила бенчмарку TOBM та часові оператори відокремлені від даних конкретних сцен у файл [`TemporalRules.lean`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/TemporalRules.lean).

### Інтерфейс моделі траси:
```lean
structure TrafficModel (α : Type) where
  T : Nat
  all_individuals : List α
  has_type : String → α → Nat → Bool
  has_rel : String → α → α → Nat → Bool
```

### Чотири правила з `queries/*.tcq`:
1. **`rule_intersecting_vru`** ([`01_intersecting_vru.tcq`](file:///Users/macuser/GitPersonal/tobm/queries/01_intersecting_vru.tcq)):
   Автомобіль $x$ і вразливий учасник руху $v$ зближуються (`is_in_proximity`), і протягом 5–10 кроків часу їхні траєкторії перетинаються (`has_intersecting_path`).
2. **`rule_passing_parking_vehicles`** ([`02_passing_parking_vehicles.tcq`](file:///Users/macuser/GitPersonal/tobm/queries/02_passing_parking_vehicles.tcq)):
   Маневр об'їзду припаркованого авто на двосмуговій дорозі (знаходження спереду $\to$ рух збоку $\to$ знаходження позаду).
3. **`rule_right_turn`** ([`03_right_turn.tcq`](file:///Users/macuser/GitPersonal/tobm/queries/03_right_turn.tcq)):
   Маневр правого повороту (перестроювання на смугу праворуч від поточної).
4. **`rule_lane_change_no_signal`** ([`04_lane_change_no_signal.tcq`](file:///Users/macuser/GitPersonal/tobm/queries/04_lane_change_no_signal.tcq)):
   Зміна смуги руху без увімкнення лівого покажчика повороту (порушення ПДР).

Збірка бібліотеки виконується через Lake:
```bash
cd Lean_connection && lake build && cd ..
```

---

## 3. Інструкція з використання CLI (`owl2lean.py`)

### 1. Часовий різонінг над аварійними сценаріями (`temporal`)

#### А. Оцінка одного правила:
```bash
python Lean_connection/owl2lean.py temporal data/accident_scenario/pedestrian/pedestrian.kbs \
    --query queries/01_intersecting_vru.tcq \
    -o Lean_connection/output/pedestrian_temporal.lean \
    --verify \
    --json-report Lean_connection/output/pedestrian_temporal.json
```

#### Б. Оцінка всіх 4 правил бенчмарку TOBM:
```bash
python Lean_connection/owl2lean.py temporal data/accident_scenario/pedestrian/pedestrian.kbs \
    --queries-dir queries/ \
    -o Lean_connection/output/pedestrian_all.lean \
    --verify \
    --json-report Lean_connection/output/pedestrian_all.json
```

**Приклад виводу в консолі:**
```text
[*] Loading temporal scenario (KBS): data/accident_scenario/pedestrian/pedestrian.kbs
[+] Loaded scenario: 10 time steps, 12 individuals, 6 classes.
[+] Loaded 4 queries from queries/
[✓] Generated temporal Lean 4 formalization: Lean_connection/output/pedestrian_all.lean
[*] Running Lean 4 typechecker & model checking engine...
[+] Result: success=True, elapsed=10.75s
    Theorems verified by kernel (1):
      ✓ thm_item_01_intersecting_vru_vehicle_vulnerable_pedestrian
    Query matches:
      ✓ 01_intersecting_vru: SATISFIED (1 match(es))
          → ?x=vehicle, ?v=vulnerable_pedestrian
      - 02_passing_parking_vehicles: NOT_SATISFIED
      - 03_right_turn: NOT_SATISFIED
      - 04_lane_change_no_signal: NOT_SATISFIED
[✓] Verification report saved to: Lean_connection/output/pedestrian_all.json
```

**Згенерований звіт JSON ([`pedestrian_all.json`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/output/pedestrian_all.json)):**
```json
{
  "success": true,
  "theorems_proved": 1,
  "queries_evaluated": 4,
  "satisfied_queries": [
    "01_intersecting_vru"
  ],
  "query_matches": {
    "01_intersecting_vru": [
      {
        "?x": "vehicle",
        "?v": "vulnerable_pedestrian"
      }
    ],
    "02_passing_parking_vehicles": [],
    "03_right_turn": [],
    "04_lane_change_no_signal": []
  },
  "errors_count": 0,
  "duration_sec": 10.75
}
```

---

### 2. Статична трансляція та верифікація окремих зрізів онтології

#### А. Трансляція файлу OWL у код Lean 4:
```bash
python Lean_connection/owl2lean.py translate data/x/1/x_s0_n1_i_0.owl \
    --scenery data/x/1/x_s0_n1_scenery.owl \
    -o Lean_connection/output/scene.lean \
    --queries
```

#### Б. Трансляція лише TBox (ієрархія класів та властивостей):
```bash
python Lean_connection/owl2lean.py tbox data/x/1/x_s0_n1_scenery.owl \
    -o Lean_connection/output/scenery_tbox.lean
```

#### В. Автоматична верифікація статичного зрізу:
```bash
python Lean_connection/owl2lean.py verify data/x/1/x_s0_n1_i_0.owl \
    --scenery data/x/1/x_s0_n1_scenery.owl \
    --max-individuals 50 --max-facts 100 \
    --json-report Lean_connection/output/verify_report.json
```

#### Г. Пакетна обробка серії з `.kbs` кадр за кадром:
```bash
python Lean_connection/owl2lean.py batch data/x/1/x_s0_n1.kbs \
    --scenery data/x/1/x_s0_n1_scenery.owl \
    --limit 3 --verify -d Lean_connection/output/batch_run
```

---

## 4. Запуск автоматичних тестів

### Тести часового різонінгу та MTCQ:
```bash
python -m unittest Lean_connection/test_temporal.py -v
```
* Перевіряє парсинг усіх 4 `.tcq` файлів у валідні AST.
* Перевіряє завантаження часової бази знань `.kbs`.
* Виконує наскрізну генерацію та верифікацію ядром Lean 4.

### Регресійні тести статичного транслятора:
```bash
python -m unittest Lean_connection/test_pipeline.py -v
```
* Перевіряє санітизацію імен Lean 4, парсер та генератор статичних онтологій.
