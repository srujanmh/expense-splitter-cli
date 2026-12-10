#!/usr/bin/env python3
"""Split group expenses and settle up with the fewest payments.

Expenses are stored in a small JSON file so a trip or a flat's bills can be
tracked over several sessions. No third-party dependencies.
"""
from __future__ import annotations

import argparse
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

DEFAULT_FILE = "expenses.json"
CENT = Decimal("0.01")


def to_money(value) -> Decimal:
    """Parse a number into a Decimal rounded to cents. Rejects non-positive values."""
    try:
        amount = Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)
    except Exception as exc:  # decimal.InvalidOperation and friends
        raise ValueError(f"not a valid amount: {value!r}") from exc
    if amount <= 0:
        raise ValueError("amount must be greater than zero")
    return amount


def split_shares(amount: Decimal, people: list[str]) -> dict[str, Decimal]:
    """Split an amount evenly; leftover cents go to the first people in the list."""
    if not people:
        raise ValueError("an expense needs at least one person to split between")
    cents = int(amount / CENT)
    base, extra = divmod(cents, len(people))
    return {p: (base + (1 if i < extra else 0)) * CENT for i, p in enumerate(people)}


def compute_balances(expenses: list[dict]) -> dict[str, Decimal]:
    """Net balance per person: positive means they are owed money."""
    balances: dict[str, Decimal] = {}
    for exp in expenses:
        amount = to_money(exp["amount"])
        payer = exp["payer"]
        balances[payer] = balances.get(payer, Decimal(0)) + amount
        for person, share in split_shares(amount, exp["between"]).items():
            balances[person] = balances.get(person, Decimal(0)) - share
    return balances


def settle(balances: dict[str, Decimal]) -> list[tuple[str, str, Decimal]]:
    """Greedy settlement: the biggest debtor pays the biggest creditor each step.

    Produces at most n-1 payments for n people with a non-zero balance.
    """
    debtors = sorted(((-b, p) for p, b in balances.items() if b < 0), reverse=True)
    creditors = sorted(((b, p) for p, b in balances.items() if b > 0), reverse=True)
    debtors = [[amt, p] for amt, p in debtors]
    creditors = [[amt, p] for amt, p in creditors]
    payments = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        pay = min(debtors[i][0], creditors[j][0])
        payments.append((debtors[i][1], creditors[j][1], pay))
        debtors[i][0] -= pay
        creditors[j][0] -= pay
        if debtors[i][0] == 0:
            i += 1
        if creditors[j][0] == 0:
            j += 1
    return payments


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    return data.get("expenses", [])


def save(path: Path, expenses: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        json.dump({"expenses": expenses}, fh, indent=2)
        fh.write("\n")


def fmt(amount: Decimal) -> str:
    return f"{amount:,.2f}"


def cmd_add(args) -> int:
    path = Path(args.file)
    expenses = load(path)
    amount = to_money(args.amount)
    between = [p.strip() for p in args.between.split(",") if p.strip()]
    expense = {
        "description": args.description,
        "amount": str(amount),
        "payer": args.payer.strip(),
        "between": between,
    }
    split_shares(amount, between)  # validates
    expenses.append(expense)
    save(path, expenses)
    print(f"Added #{len(expenses)}: {args.payer} paid {fmt(amount)} for "
          f"\"{args.description}\", split between {', '.join(between)}.")
    return 0


def cmd_list(args) -> int:
    expenses = load(Path(args.file))
    if not expenses:
        print("No expenses yet. Add one with: expense_splitter.py add ...")
        return 0
    total = Decimal(0)
    for n, exp in enumerate(expenses, 1):
        amount = to_money(exp["amount"])
        total += amount
        print(f"{n:>3}. {exp['description']:<24} {fmt(amount):>10}  paid by {exp['payer']:<10} "
              f"split: {', '.join(exp['between'])}")
    print(f"     {'Total':<24} {fmt(total):>10}")
    return 0


def cmd_balances(args) -> int:
    balances = compute_balances(load(Path(args.file)))
    if not balances:
        print("No expenses yet.")
        return 0
    for person, bal in sorted(balances.items(), key=lambda kv: kv[1], reverse=True):
        status = "is owed" if bal > 0 else "owes" if bal < 0 else "is settled"
        amount = f" {fmt(abs(bal))}" if bal else ""
        print(f"{person:<12} {status}{amount}")
    return 0


def cmd_settle(args) -> int:
    payments = settle(compute_balances(load(Path(args.file))))
    if not payments:
        print("Everyone is settled up.")
        return 0
    print(f"{len(payments)} payment(s) settle everything:")
    for debtor, creditor, amount in payments:
        print(f"  {debtor} -> {creditor}: {fmt(amount)}")
    return 0


def cmd_remove(args) -> int:
    path = Path(args.file)
    expenses = load(path)
    if not 1 <= args.number <= len(expenses):
        print(f"No expense #{args.number}.", file=sys.stderr)
        return 1
    removed = expenses.pop(args.number - 1)
    save(path, expenses)
    print(f"Removed \"{removed['description']}\".")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense_splitter.py",
        description="Split group expenses and settle up with the fewest payments.",
    )
    parser.add_argument("-f", "--file", default=DEFAULT_FILE,
                        help=f"JSON file to store expenses in (default: {DEFAULT_FILE})")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="record an expense")
    add.add_argument("description")
    add.add_argument("amount")
    add.add_argument("--payer", "-p", required=True, help="who paid")
    add.add_argument("--between", "-b", required=True,
                     help="comma-separated people sharing the cost, e.g. Asha,Ravi,Meera")
    add.set_defaults(func=cmd_add)

    sub.add_parser("list", help="show all expenses").set_defaults(func=cmd_list)
    sub.add_parser("balances", help="show who owes and who is owed").set_defaults(func=cmd_balances)
    sub.add_parser("settle", help="show the payments that settle everyone").set_defaults(func=cmd_settle)

    rm = sub.add_parser("remove", help="delete an expense by its number from `list`")
    rm.add_argument("number", type=int)
    rm.set_defaults(func=cmd_remove)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
