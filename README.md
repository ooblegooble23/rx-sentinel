# RxSentinel

**A formulary-backed drug interaction screener and medication study engine — built by a certified pharmacy technician (CPhT).**

Most interaction checkers are black boxes: they tell you *that* two drugs interact, but not *why* or *what to do about it*. RxSentinel takes the opposite approach. Every rule in its interaction set carries an explicit **mechanism** and a **management strategy**, so the tool teaches while it screens. It doubles as a PTCB-style quiz engine over a curated formulary of 125+ high-yield medications drawn from the Top 200 (received inspo from rxtechexam.com).

Zero dependencies. Pure Python standard library. Runs anywhere Python 3.10+ runs.

## Why I built this

Currently working as a pharmacy technician, and the interaction alerts we saw at the counter were usually severity flags with no reasoning attached. Techs and students memorize *pairs*; clinicians reason from *mechanisms*. RxSentinel encodes the reasoning layer directly into the data model — each of its 57 interaction rules is a small, reviewable clinical claim rather than an opaque database row.

## Features

**Interaction screening** — Screen a full medication profile pairwise, sorted by severity (contraindicated → major → moderate → minor), with mechanism and management notes on every hit:

```
$ rxsentinel screen Coumadin Advil lisinopril spironolactone

3 interaction(s) found (most severe first):

[!] MAJOR: warfarin + ibuprofen
  Mechanism:  Additive bleeding risk: NSAIDs inhibit platelet function and can
              cause GI mucosal injury while warfarin impairs coagulation...
  Management: Avoid combination when possible. If analgesia is needed,
              acetaminophen (within dose limits) is preferred...
```

**Smart name resolution** — Brand names, generic names, combination components, and typos all resolve correctly: `Coumadin` → warfarin, `proair` → albuterol, `metforminn` → metformin, `trimethoprim` → sulfamethoxazole/trimethoprim.

**PTCB-style quiz engine** — Five question modes generated dynamically from the formulary: brand→generic, generic→brand, drug→class, class→drug, and DEA schedule identification.

```
$ rxsentinel quiz --mode brand-generic --n 10
```

**Formulary lookup and filtering:**

```
$ rxsentinel lookup lipitor
$ rxsentinel list --class statin
$ rxsentinel list --controlled
```

## Installation

```bash
git clone https://github.com/YOUR-USERNAME/rx-sentinel.git
cd rx-sentinel
pip install -e .
rxsentinel --version
```

## Usage as a library

```python
from rxsentinel import InteractionEngine

engine = InteractionEngine()
hits, unresolved = engine.screen(["warfarin", "bactrim", "lisinopril"])
for hit in hits:
    print(hit.severity, hit.med_a.generic, "+", hit.med_b.generic)
    print(hit.rule.management)
```

## Architecture

```
src/rxsentinel/
├── formulary.py       # Medication model + exact/alias/fuzzy name resolution
├── interactions.py    # Pairwise screening engine over a transparent rule set
├── quiz.py            # Question generation + grading with 5 modes
├── cli.py             # argparse-based CLI (lookup / check / screen / list / quiz)
└── data/
    ├── medications.json   # 125+ curated entries: class, indication, schedule, counseling point
    └── interactions.json  # 57 rules, each with severity, mechanism, and management
```

Design choices worth noting:

- **Data as clinical claims.** Each interaction rule is independently reviewable JSON — severity, mechanism, management. A test (`test_every_rule_references_known_drugs`) enforces referential integrity between the rule set and the formulary, so a rule can never point at a drug the formulary doesn't know.
- **Order-independent pair matching** via `frozenset` keys — `check(a, b) == check(b, a)` by construction.
- **Deterministic, testable quiz generation** — the engine accepts a seeded `random.Random`, so question assembly is fully reproducible in tests.
- **No dependencies** — fuzzy matching uses `difflib`, packaging is pure `setuptools`. Nothing to break.

## Tests

26 tests covering name resolution (exact, brand, alias, fuzzy, combination components), severity ordering, deduplication, rule-set integrity, and quiz well-formedness:

```bash
python -m pytest
```

## Scope and disclaimer

This is an **educational tool**, not clinical software. The rule set is a curated teaching subset of clinically significant interactions — it is deliberately not exhaustive, and absence of a hit does not mean absence of an interaction. Nothing here substitutes for a pharmacist, a comprehensive interaction database, or clinical judgment.

## Roadmap

- RxNorm API integration for formulary expansion
- Severity-weighted profile risk summary
- Spaced-repetition persistence between quiz sessions
- Web front end

## License

MIT
