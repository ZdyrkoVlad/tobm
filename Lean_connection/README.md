# Lean_connection: OWL → Lean 4 Translation & Verification Pipeline

Це модуль для трансляції онтологій OWL (зокрема, A.U.T.O. / TOBM) у формальні специфікації на **Lean 4**, генерації цільових теорем виведення (entailment queries) та верифікації за допомогою прувера Lean 4.

---

## 1. Архітектура

```
OWL / RDF онтологія (.owl, .ttl, scenery.owl, ABox snapshots)
                     │
                     ▼  [owl_parser.py] (rdflib / owlready2)
             Проміжна модель (OntologyModel)
        - Класи, підкласи (SubClassOf)
        - Диз'юнктність, еквівалентність
        - Індивіди, типи (ClassAssertion)
        - Властивості об'єктів (ObjectPropertyAssertion)
                     │
        ┌────────────┴────────────┐
        ▼                         ▼
[lean_generator.py]       [query_generator.py]
  Генерація типів,          Генерація цільових теорем
  предикатів та аксіом      (subsumption, entailment,
  Lean 4 (.lean)            consistency check)
        └────────────┬────────────┘
                     ▼
             [verify.py]
  Верифікатор доведень Lean 4
  - Mode 1: Прямий запуск `lean` / `lake`
  - Mode 2: LeanInteract (Python ↔ Lean REPL)
                     │
                     ▼
             Результат перевірки
     (Доведено / Помилка / Тactic timeout)
```

---

## 2. Кодування онтологічних конструкцій у Lean 4

| OWL / Дескриптивна логіка | Опис | Lean 4 (Minimal / Raw) | Lean 4 (Mathlib `Set`) |
|---|---|---|---|
| Domain of discourse | Домен індивідів | `variable {Ind : Type}` | `variable {Ind : Type}` |
| Клас `C` | Унарний предикат | `variable (C : Ind → Prop)` | `variable (C : Set Ind)` |
| `A ⊑ B` (SubClassOf) | Включення підкласу | `axiom ax : ∀ x, A x → B x` | `axiom ax : A ⊆ B` |
| `A ≡ B` (EquivalentClasses) | Еквівалентність класів | `axiom ax : ∀ x, A x ↔ B x` | `axiom ax : A = B` |
| `A ⊓ B = ∅` (DisjointClasses) | Диз'юнктність | `axiom ax : ∀ x, ¬(A x ∧ B x)` | `axiom ax : A ∩ B = ∅` |
| Властивість `R` (ObjectProperty) | Бінарне відношення | `variable (R : Ind → Ind → Prop)` | `variable (R : Ind → Ind → Prop)` |
| Індивід `a` (NamedIndividual) | Елемент домену | `variable (a : Ind)` | `variable (a : Ind)` |
| `a : C` (ClassAssertion) | Належність індивіда до класу | `axiom fact : C a` | `axiom fact : a ∈ C` |
| `R(a, b)` (PropertyAssertion) | Відношення між індивідами | `axiom fact : R a b` | `axiom fact : R a b` |

---

## 3. Режими генерації коду

1. **`minimal`** (за замовчуванням):
   - Повністю самодостатній файл Lean 4, не потребує Mathlib!
   - Миттєва компіляція та перевірка через `lean <file.lean>`.
   - Тактики: `intro`, `exact`, `apply`, `tauto`, `aesop`, `decide`.
2. **`mathlib`**:
   - Використовує бібліотеку `Mathlib.Data.Set.Basic` та оператори `⊆`, `∩`, `∪`.
   - Потребує наявності Mathlib у проєкті Lake.

---

## 4. Використання CLI (`owl2lean.py`)

```bash
# 1. Трансляція файлу OWL у файл Lean 4
python owl2lean.py translate ../data/x/1/x_s0_n1_i_0.owl -o output.lean

# 2. Трансляція разом із Scenery TBox (об'єднання класів і геометрії)
python owl2lean.py translate ../data/x/1/x_s0_n1_i_0.owl --scenery ../data/x/1/x_s0_n1_scenery.owl -o scene_0.lean

# 3. Трансляція та автоматична верифікація теорем у Lean 4
python owl2lean.py verify ../data/x/1/x_s0_n1_i_0.owl --scenery ../data/x/1/x_s0_n1_scenery.owl

# 4. Пакетна обробка списку файлів сценарію (.kbs)
python owl2lean.py batch ../data/x/1/x_s0_n1.kbs --scenery ../data/x/1/x_s0_n1_scenery.owl --limit 5

# 5. Генерація детермінованого аварійного сценарію та верифікація зіткнення
python ../scripts/generate_deterministic_accident.py --type head_on --verify-lean
```

---

## 5. Структура коду

- `owl_parser.py`: парсинг RDF/XML та OWL за допомогою `rdflib` і `owlready2`, санітизація ідентифікаторів під синтаксис Lean 4.
- `lean_generator.py`: перетворення проміжної моделі в синтаксично коректний Lean 4 код.
- `query_generator.py`: генерація гіпотез виведення (subsumption, transitivity, instance membership).
- `verify.py`: виклик `lean` компілятора, збір діагностики та формування звіту перевірки.
- `owl2lean.py`: головна консольна утиліта з підкомандами `translate`, `verify`, `batch`.
- `templates/auto_ontology.lean`: зразковий еталонний файл Lean 4.
- `../scripts/generate_deterministic_accident.py`: генератор детермінованих сценаріїв аварій (`head_on`, `rear_end`, `pedestrian`, `t_bone`) з прямою підтримкою Lean 4 верифікації.
