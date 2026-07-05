"""rxsentinel command-line interface.

Usage examples:
    rxsentinel lookup lipitor
    rxsentinel check warfarin ibuprofen
    rxsentinel screen warfarin bactrim lisinopril spironolactone
    rxsentinel quiz --mode brand-generic --n 10
    rxsentinel list --class statin
"""

from __future__ import annotations

import argparse
import sys

from rxsentinel import __version__
from rxsentinel.formulary import Formulary
from rxsentinel.interactions import InteractionEngine
from rxsentinel.quiz import MODES, QuizEngine, QuizResult

DISCLAIMER = (
    "Educational tool only — not a substitute for clinical judgment,\n"
    "a pharmacist, or a comprehensive interaction database."
)


def cmd_lookup(args: argparse.Namespace) -> int:
    formulary = Formulary.load_default()
    med = formulary.resolve(args.name)
    if med is None:
        print(f"No match for {args.name!r}.")
        suggestions = formulary.suggest(args.name)
        if suggestions:
            print("Did you mean: " + ", ".join(suggestions) + "?")
        return 1
    print(med.display())
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    engine = InteractionEngine()
    hit = engine.check_pair(args.drug_a, args.drug_b)
    if hit is None:
        a = engine.formulary.resolve(args.drug_a)
        b = engine.formulary.resolve(args.drug_b)
        for raw, resolved in ((args.drug_a, a), (args.drug_b, b)):
            if resolved is None:
                print(f"Note: {raw!r} not found in formulary.")
        print("No interaction on file for this pair.")
        print(DISCLAIMER)
        return 0
    print(hit.display())
    print()
    print(DISCLAIMER)
    return 0


def cmd_screen(args: argparse.Namespace) -> int:
    engine = InteractionEngine()
    hits, unresolved = engine.screen(args.drugs)
    for name in unresolved:
        print(f"Note: {name!r} not found in formulary; excluded from screen.")
    if not hits:
        print(f"No interactions on file across {len(args.drugs)} medication(s).")
    else:
        print(f"{len(hits)} interaction(s) found (most severe first):\n")
        for hit in hits:
            print(hit.display())
            print()
    print(DISCLAIMER)
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    formulary = Formulary.load_default()
    if args.drug_class:
        meds = formulary.by_class(args.drug_class)
        if not meds:
            print(f"No medications matching class fragment {args.drug_class!r}.")
            return 1
    elif args.controlled:
        meds = formulary.controlled_substances()
    else:
        meds = formulary.all()
    for med in meds:
        sched = f"  [{med.schedule}]" if med.schedule else ""
        print(f"{med.generic:38s} {med.brand:28s} {med.drug_class}{sched}")
    print(f"\n{len(meds)} medication(s).")
    return 0


def cmd_quiz(args: argparse.Namespace) -> int:
    engine = QuizEngine()
    deck = engine.build_deck(args.mode, args.n)
    result = QuizResult()
    print(f"RxSentinel quiz — mode: {args.mode}, {len(deck)} questions. Ctrl-C to stop.\n")
    letters = "ABCD"
    try:
        for i, q in enumerate(deck, 1):
            print(f"Q{i}. {q.prompt}")
            for letter, choice in zip(letters, q.choices):
                print(f"   {letter}) {choice}")
            answer = input("Your answer: ").strip().upper()
            while answer not in letters[: len(q.choices)]:
                answer = input(f"Enter one of {letters[:len(q.choices)]}: ").strip().upper()
            correct = engine.grade(q, letters.index(answer), result)
            print(("Correct. " if correct else f"Incorrect — answer: {q.answer}. ")
                  + q.explanation + "\n")
    except (KeyboardInterrupt, EOFError):
        print("\nSession ended early.")
    if result.total:
        print(f"Score: {result.correct}/{result.total} ({result.score_pct:.0f}%)")
        if result.missed:
            print("Review these:")
            for prompt in result.missed:
                print(f"  - {prompt}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rxsentinel",
        description="Formulary-backed drug interaction screener and Top-200 study engine.",
    )
    parser.add_argument("--version", action="version", version=f"rxsentinel {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_lookup = sub.add_parser("lookup", help="Look up a medication by brand or generic name")
    p_lookup.add_argument("name")
    p_lookup.set_defaults(func=cmd_lookup)

    p_check = sub.add_parser("check", help="Check a single drug pair for interactions")
    p_check.add_argument("drug_a")
    p_check.add_argument("drug_b")
    p_check.set_defaults(func=cmd_check)

    p_screen = sub.add_parser("screen", help="Screen a full medication profile")
    p_screen.add_argument("drugs", nargs="+", help="Two or more medication names")
    p_screen.set_defaults(func=cmd_screen)

    p_list = sub.add_parser("list", help="List formulary medications")
    p_list.add_argument("--class", dest="drug_class", help="Filter by class fragment, e.g. 'statin'")
    p_list.add_argument("--controlled", action="store_true", help="Controlled substances only")
    p_list.set_defaults(func=cmd_list)

    p_quiz = sub.add_parser("quiz", help="Interactive PTCB-style quiz")
    p_quiz.add_argument("--mode", choices=MODES, default="brand-generic")
    p_quiz.add_argument("--n", type=int, default=10, help="Number of questions")
    p_quiz.set_defaults(func=cmd_quiz)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
