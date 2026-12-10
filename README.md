# expense-splitter-cli

Split group expenses from the terminal and settle up with the fewest payments.

## Features

- Record who paid, how much, and who shares each expense
- Even splits that never lose a cent (leftover cents are distributed fairly)
- Net balances per person: who owes and who is owed
- Settlement plan with at most *n − 1* payments for *n* people
- Expenses saved to a plain JSON file, so you can track a whole trip or month
- Zero dependencies, money handled with `Decimal` (no floating-point drift)

## How to run

Requires Python 3.9+.

```bash
python3 expense_splitter.py add "Hotel" 3000 --payer Asha --between Asha,Ravi,Meera
python3 expense_splitter.py add "Dinner" 900 --payer Ravi --between Asha,Ravi,Meera
python3 expense_splitter.py add "Cab" 300 --payer Meera --between Ravi,Meera

python3 expense_splitter.py list
python3 expense_splitter.py balances
python3 expense_splitter.py settle
```

Example output of `settle`:

```
2 payment(s) settle everything:
  Meera -> Asha: 1,150.00
  Ravi -> Asha: 550.00
```

Use `--file trip.json` to keep separate groups, and `remove <number>` to delete a mistake.

## Run the tests

```bash
python3 -m unittest -v
```

## Tech used

- Python 3 standard library (`argparse`, `decimal`, `json`, `unittest`)
