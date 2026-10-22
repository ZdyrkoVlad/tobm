# Walkthrough: OWL → Lean 4 Translation & Verification Pipeline (`Lean_connection`)

Пайплайн для трансляції онтологій OWL (зокрема, A.U.T.O. / TOBM) у формальні специфікації на **Lean 4** та верифікації виведень через ядро Lean 4 повністю створений, протестований та валідований на реальних даних бенчмарку TOBM.

---

## 1. Створені компоненти

Всі файли розміщено у папці [`Lean_connection/`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/):

| Файл | Опис |
|---|---|
| [`requirements.txt`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/requirements.txt) | Залежності модуля (`rdflib`, `owlready2`, `lean-interact`) |
| [`README.md`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/README.md) | Детальна документація, теоретичне обґрунтування та інструкції |
| [`owl_parser.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/owl_parser.py) | Парсер RDF/XML та OWL у проміжну модель `OntologyModel` із санітизацією ідентифікаторів під Lean 4 |
| [`lean_generator.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/lean_generator.py) | Генератор коду Lean 4 (`minimal` без зовнішніх залежностей та `mathlib` через `Set`) |
| [`query_generator.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/query_generator.py) | Генератор теорем виведення (транзитивність підкласів, інстанціація, просторові відношення) |
| [`verify.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/verify.py) | Раннер верифікації Lean 4: виклик ядра, збір діагностики та формування звітів |
| [`owl2lean.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/owl2lean.py) | Головна консольна утиліта з підкомандами `translate`, `verify`, `batch`, `tbox` |
| [`templates/auto_ontology.lean`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/templates/auto_ontology.lean) | Еталонний файл формалізації дорожньої онтології в Lean 4 з доведеними теоремами |
| [`test_pipeline.py`](file:///Users/macuser/GitPersonal/tobm/Lean_connection/test_pipeline.py) | Набір юніт-тестів та інтеграційний тест із компілятором Lean 4 |

---

## 2. Результати верифікації та тестування

### А. Автоматичні тести (`test_pipeline.py`)

Запуск набору тестів:
```bash
python -m unittest Lean_connection/test_pipeline.py
```
**Результат:**
```
Ran 3 tests in 2.109s
OK
```
- `TestSanitize`: коректна санітизація URI та ключових слів Lean 4.
- `TestParserAndGenerator`: парсинг синтетичної онтології, генерація Lean-коду та успішна верифікація ядром Lean 4.
- `TestRealTobmData`: успішний парсинг реального снепшоту TOBM `data/x/1/x_s0_n1_i_0.owl`.

---

### Б. Верифікація еталонного шаблону Lean 4

```bash
lean Lean_connection/templates/auto_ontology.lean
```
**Результат:** Код 0, нуль помилок. Ядро Lean 4 довело:
- `thm_veh1_is_vehicle` (класифікація екземпляра через `SubClassOf`)
- `thm_ped1_is_vru` (пішохід як Vulnerable Road User)
- `thm_vehicle_vru_proximity` (сумісний факт близькості автомобіля та VRU)
- `thm_veh1_not_pedestrian` (виведення заперечення через аксіому диз'юнктності)

---

### В. Верифікація реального снепшоту TOBM (`owl2lean verify`)

```bash
python Lean_connection/owl2lean.py verify data/x/1/x_s0_n1_i_0.owl \
    --scenery data/x/1/x_s0_n1_scenery.owl \
    --max-individuals 50 --max-facts 100 \
    --json-report Lean_connection/output/verify_report.json
```
**Звіт верифікації:**
```
============================================================
LEAN 4 VERIFICATION REPORT
============================================================
Status:             ✅ APPROVED / ENTAILMENTS PROVED
Theorems Verified:  6
   • thm_assert_is_in_proximity_driveable_lane3_driveable_lane8
   • thm_assert_sfIntersects_crossing1_driveable_lane6
   • thm_assert_is_in_proximity_driveable_lane9_driveable_lane10
   • thm_assert_is_in_proximity_driveable_lane3_driveable_lane15
   • thm_assert_is_in_proximity_driveable_lane9_driveable_lane12
   • thm_assert_is_in_proximity_driveable_lane12_driveable_lane11
Verification Time:  1.42 seconds
============================================================
```

---

### Г. Пакетна обробка серії з `.kbs` (`owl2lean batch`)

```bash
python Lean_connection/owl2lean.py batch data/x/1/x_s0_n1.kbs \
    --scenery data/x/1/x_s0_n1_scenery.owl \
    --limit 3 --verify -d Lean_connection/output/batch_run
```
**Результат:**
```
[*] Processing 3 snapshot(s) from data/x/1/x_s0_n1.kbs
[1/3] Translating x_s0_n1_i_0.owl -> x_s0_n1_i_0.lean
      Verification: ✅ APPROVED (1.60s)
[2/3] Translating x_s0_n1_i_1.owl -> x_s0_n1_i_1.lean
      Verification: ✅ APPROVED (1.45s)
[3/3] Translating x_s0_n1_i_2.owl -> x_s0_n1_i_2.lean
      Verification: ✅ APPROVED (1.75s)

[✓] Batch translation complete. Generated files in: Lean_connection/output/batch_run
[+] Verification Summary: 3/3 snapshots approved by Lean 4.
```

---

## 3. Інструкція з використання

### 1. Трансляція файлу онтології
```bash
python Lean_connection/owl2lean.py translate data/x/1/x_s0_n1_i_0.owl \
    --scenery data/x/1/x_s0_n1_scenery.owl \
    -o Lean_connection/output/scene.lean \
    --queries
```

### 2. Трансляція лише TBox (ієрархія класів та властивостей)
```bash
python Lean_connection/owl2lean.py tbox data/x/1/x_s0_n1_scenery.owl \
    -o Lean_connection/output/scenery_tbox.lean
```

### 3. Автоматична верифікація виведення
```bash
python Lean_connection/owl2lean.py verify data/x/1/x_s0_n1_i_0.owl \
    --scenery data/x/1/x_s0_n1_scenery.owl \
    --json-report Lean_connection/output/report.json
```

### 4. Часовий різонінг (Temporal Reasoning / MTCQ) над .kbs сценаріями
Оцінка та формальна перевірка часових правил (`.tcq`) над послідовністю кадрів OWL:
```bash
python Lean_connection/owl2lean.py temporal data/accident_scenario/pedestrian/pedestrian.kbs \
    --queries-dir queries/ \
    -o Lean_connection/output/pedestrian_all.lean \
    --verify \
    --json-report Lean_connection/output/pedestrian_all.json
```
**Результат роботи різонера:**
* Автоматично доведена теорема: `thm_item_01_intersecting_vru_vehicle_vulnerable_pedestrian` (ядром Lean 4 через `rfl`).
* Знайдено свідків порушення/зіткнення: `[MATCH] ?x=vehicle, ?v=vulnerable_pedestrian`.
* Сформовано структурований JSON-звіт із переліком спрацьованих правил.

