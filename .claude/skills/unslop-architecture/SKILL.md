---
name: "unslop-architecture"
description: "Audit and refactor code architecture per A Philosophy of Software Design: remove needless layers and wrappers, deepen modules, put code where it belongs, reuse components."
---

# Unslop Architecture

Goal: reduce system complexity. Complexity = anything that makes code hard to understand or modify. It shows up as three symptoms:

1. **Change amplification** — a simple change requires edits in many places.
2. **Cognitive load** — too much must be held in mind to change code safely.
3. **Unknown unknowns** — it is unclear what must change or what will break. The most dangerous symptom.
There are only two root causes: **dependencies** (code cannot be understood or changed in isolation) and **obscurity** (important information is not visible from the code).

Every change made under this skill must reduce at least one symptom without increasing the others. "Shorter" or "more files" is not a goal in itself.

## Key warning

"Simpler" ≠ "smaller". Splitting code into many tiny functions/classes multiplies interfaces and makes the system *more* complex. The target is **deep modules**: a small, simple interface over substantial functionality. A straightforward 40-line function is often better than five 8-line functions that cannot be understood without each other.

## Procedure

### 1. Reconnaissance (no edits)

- Build a map: packages/modules → their public interfaces → who depends on whom.
- Assess each module's depth: how much simpler is the interface than the implementation.
- Find hot spots: files that change together in the same commits (`git log --name-only`) — candidates for information leakage.
- Run the red flag checklist (below). Record findings as: `file:line — flag — why — proposed move`.
### 2. Prioritization

First do what yields the most complexity reduction per unit of risk:
1. Information leakage (one decision spread across modules) — attacks change amplification.
2. Pass-through layers and shallow wrappers — free code deletion.
3. Duplication of nontrivial logic.
4. Mixing of general-purpose and special-purpose code.
5. Nonobvious code, poor names, comments.
### 3. Refactoring

Small steps; after each step the code works and tests are green. If there are no tests, first pin down behavior with characterization tests at the boundary of the affected module.

### 4. Verification

For every change, answer:
- Did the interface get smaller/simpler for the typical call?
- Did the number of places to edit for a typical requirement change go down?
- Can the module be understood without opening its dependencies?
- Did any new classes/functions appear that exist only to call others?
If the answers do not favor the change — revert it.

## Red flags (checklist)

| Flag | Symptom | Typical move |
|---|---|---|
| Shallow module | Interface is nearly as complex as the implementation | Merge into caller or neighbor; deepen |
| Information leakage | One piece of knowledge (format, protocol, field order) is reflected in several modules | Consolidate the knowledge in one module; others go through its interface |
| Temporal decomposition | Modules split by execution steps (read → parse → save) instead of by knowledge | Merge steps that share the same knowledge |
| Overexposure | Doing the common thing requires knowing about the rare thing | Sensible defaults; rare options separate |
| Pass-through method | Method only forwards arguments to another with a similar signature | Remove the layer; call the lower one directly or redistribute responsibility |
| Pass-through variable | Parameter threaded through a chain that never uses it | Context object, or move it to where it is used |
| Repetition | Nontrivial fragment repeated | Extract to one place with a meaningful interface |
| Special-general mixture | General mechanism stuffed with special cases | Separate: general module below, specifics above |
| Conjoined methods | One function can't be understood without reading another's implementation | Merge back or re-split along a different boundary |
| Comment repeats code | Comment restates the line below it | Delete or replace with "why" |
| Implementation in interface docs | Public API docstring describes internals | Move inside; interface docs cover only what/why/contract |
| Vague name | `data`, `info`, `handle`, `manager`, `result`, `tmp` | Precise name; if none comes — see below |
| Hard to pick name | Hard to give an entity a precise name | Sign of bad decomposition; revisit boundaries |
| Hard to describe | Complete documentation for an entity is long | Entity does too many unrelated things or is shallow |
| Nonobvious code | Behavior can't be understood without debugging | Simplify, rename, or document the nonobvious part |

Additional signs of "slop" typical of generated code:
- Interface/abstract class with a single implementation and no real reason for substitution.
- Factory/builder/strategy for a single variant.
- `utils.py`/`helpers.ts`/`common/` as a dumping ground for unrelated functions.
- Wrappers over the standard library or framework that add no meaning.
- Layers `controller → service → manager → repository → dao` where the middle ones only forward the call.
- DTOs that mirror the model field by field with manual mapping both ways.
- try/except at every level that logs and re-raises the same error.
- Config parameters nobody ever changes.
## Principles behind refactoring moves

### Deep modules
A module's value is the ratio of functionality to interface size. A simple interface matters more than a simple implementation: hide complexity once inside rather than hand it to every caller.

### Information hiding
Each module encapsulates specific design decisions (storage format, protocol, algorithm). Module boundaries are drawn around knowledge, not around algorithm steps or textbook layers.

### Somewhat general-purpose
The interface is slightly more general than today's needs; the implementation serves today's needs. Check: "what is the simplest interface that covers all current cases?" and "how many situations will this method serve?". Don't build a framework for a hypothetical future.

### Different layer, different abstraction
If adjacent layers deal in the same concepts with the same signatures, one of them is redundant. A decorator/wrapper is justified only if it adds substantial functionality.

### Pull complexity downward
When choosing between "handle it inside the module" and "push it onto callers" (parameter, exception, config) — handle it inside. A config parameter is often an unresolved decision exported to the user.

### Together or apart
Combine when: code shares knowledge; is only used together; overlaps conceptually; one is hard to understand without the other; combining simplifies the interface or removes duplication. Separate when: a general mechanism can be split from specifics; parts are independent and understandable on their own. Function length alone is not a reason to split — the reason is the existence of a clean abstraction that can be understood separately.

### Define errors and special cases out of existence
Redefine semantics so the error state becomes normal (deleting a nonexistent item is a no-op; an out-of-range slice returns empty). Mask exceptions at low levels, aggregate handling at high levels. Crash immediately for the truly unrecoverable. Special cases (`if items is None`, `if len == 0`) — eliminate via data representation where the general path covers them.

### Design it twice
For a nontrivial module, sketch 2–3 radically different interfaces before implementing and compare: simplicity for the typical call, generality, efficiency. Pick one or combine.

### Code for reading, not writing
Obviousness is judged by the reader. Obviousness killers: event spaghetti with no visible link, generic containers instead of named structures (`tuple[str, int]` instead of a dataclass), declaration type differing from implementation type, violating reader expectations.

### Increments are abstractions, not features
New functionality is built in through a fitting abstraction, not bolted on with a minimal patch. Every change leaves the design no worse than before (strategic, not tactical programming).

### Consistency
Similar things are done the same way: names, module structure, error handling. New code follows existing conventions rather than introducing parallel ones.

## Where things live

- Code lives next to the data/knowledge it uses, not by technical role (`models/`, `services/`, `utils/`) unless the role coincides with a knowledge boundary.
- Prefer grouping by domain (`orders/`, `billing/`, `mail/`), with only what is actually needed inside.
- Shared code moves to a shared module only when it has ≥2 real consumers and a stable interface. Otherwise it stays with its single consumer.
- A module's public interface is explicitly separated (`__init__.py`/`index.ts` exports only the API); internals are not imported from outside.
## Names and comments

- A name should evoke an image of the entity and be precise; one name — one concept across the project; one concept — one name.
- Comments capture what is not in the code: why, invariants, units, boundaries (inclusive/exclusive), behavior on null, nonobvious reasons for a decision.
- Write the interface comment before the implementation; if it is hard to write briefly, the interface is bad.
- Comments that restate code are deleted.
## Report format

```
## Map
<modules, interfaces, dependencies — brief>

## Findings (by priority)
1. path/file.py:42 — Pass-through method — OrderManager.create only calls OrderService.create — remove OrderManager, call the service directly
...

## Plan
<steps, each independently verifiable>

## Changes
<what was done, interface before/after, which complexity symptoms were reduced>
```

## Don'ts

- Don't split functions to hit a line limit.
- Don't introduce patterns (Strategy, Factory, Repository, DI container) without a second real implementation or a real need.
- Don't rewrite a working module wholesale when local deepening suffices.
- Don't change public behavior without explicit agreement.
- Don't mass-rename without a clarity benefit.
