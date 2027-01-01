# only-one

![one check](https://github.com/strategic-tensors/only-one/actions/workflows/one.yml/badge.svg)

![A runner leaps across a white city toward one tower marked by a line of blue light](docs/cover.gif)

**Your AI has five truths and commitment issues. This gives it ONE.**

`one` is a small command-line tool that keeps a company's ontology honest. It holds one tiny core that says what the business does, and it makes every team's vocabulary grow out of that core as a branch. Branches may specialise the core. They may never redefine it.

It is the working companion to the article *Chasing the ONE: Your AI Has Five Truths and Commitment Issues* on [Strategic Tensors](https://strategictensors.substack.com).

Think of your AI as a courier and your company as a city. Hand the courier a parcel marked *Customer*, and the city gives it five addresses. `one` gives the city a centre.

## The problem, in one command

Ask a simple question of the sample company, a coffee roaster that sells subscriptions. Its data is generated, not real.

```
$ one ask Customer
How many Customer?

Before the ONE  each team answers for itself
  finance          930   Anyone who paid an invoice in the last 90 days.
  marketing      1,083   Anyone on the mailing list.
  product          859   Anyone who ordered in the last 30 days.
  sales          1,421   Anyone who has ever signed a contract.
  support          363   Anyone who has raised a ticket.
  spread           363 to 1,421  (5 different answers)

After the ONE  one definition, one owner
  Customer         979   A party with an active, paid subscription.

  named subsets, each owned by a branch
    PayingCustomer                   901   92%   finance
    OverdueCustomer                   78    8%   finance
    ReachableCustomer                510   52%   marketing
    EngagedCustomer                  783   80%   product
    AnnualCustomer                   290   30%   sales
    CustomerWithOpenTicket           280   29%   support
```

Five teams, five answers, every one of them defensible. Now give that to an agent and ask it how many customers you have.

After the ONE, nobody lost their number. Each team's view survives as a named subset with an owner. What changed is that the word *customer* means one thing.

## The idea

1. **One core, and it is small.** Twelve concepts that state what the business does. Each has one definition and one owner. The core has a budget, and `one check` enforces it. To add a thirteenth concept, one must leave.
2. **Branches specialise. They never redefine.** A branch term is a kind of, a measure of, or a part of something in the core. A subset can only narrow its parent, by construction.
3. **Every term must walk home.** If a term cannot be traced back to the core, it is an orphan, and the build fails.
4. **Known answers are tests.** Questions that cross branches are stored with their answers and rerun on every change, so nobody can quietly move the meaning of a shared word.

## Try it

```
git clone https://github.com/strategic-tensors/only-one
cd only-one
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install -e .

one ask Customer        # the same question, five answers, then one
one trace ChurnRate     # walk any term back to the ONE
one tree                # draw the trunk and its branches
one check               # run the rules
```

Every term walks home:

```
$ one trace ChurnRate
ChurnRate  (branch: product)  Share of subscriptions cancelled within a period.
   └─ measures ─▶ Subscription  (core)  A standing agreement to send a customer products on a schedule.
      └─ serves ─▶ ONE  We sell coffee subscriptions and deliver the orders.

2 steps home.
```

## Watch it reject a bad branch

`examples/rogue.yaml` redefines *Customer*, points one term at a concept that does not exist, and leaves another with no link at all.

```
$ cp examples/rogue.yaml branches/
$ one check
  pass  the ONE states its purpose                         We sell coffee subscriptions and deliver the orders.
  pass  the core stays within its budget                   12 of 12 concepts used
  pass  every core concept has a definition and an owner   12 concepts, 12 owners
  pass  the core only refers to itself                     no outside references
  pass  every branch has an owner                          6 branches
  FAIL  no branch redefines a core concept                 rogue redefines Customer
  pass  no two branches claim the same term                20 terms, no collisions
  FAIL  every term reaches the ONE                         ORPHAN VipWizard (rogue): VipWizard points to Wizard, which is not defined anywhere; ORPHAN Drifter (rogue): Drifter has no is_a, measures or part_of link
  pass  every term has a definition                        all defined
  pass  the known answers still hold                       4 questions, 4 right

2 rules broken. The ONE does not accept this.
```

Remove the file again with `rm branches/rogue.yaml`.

## Use it on your own business

```
mkdir my-company && cd my-company
one init
```

That plants a starter `core/one.yaml` and one branch. Then:

1. Write your purpose: one sentence that says what the business does.
2. List the concepts that sentence needs. Stop at twelve.
3. Give each team a file in `branches/` and link every term to the core with `is_a`, `measures` or `part_of`.
4. Run `one check` until it passes, and add it to your pull requests.

| File | What it holds |
|---|---|
| `core/one.yaml` | The purpose, the budget, and the core concepts with their owners |
| `branches/*.yaml` | One file per team: terms that grow out of the core |
| `before/*.yaml` | Optional. How each team defined things before, for `one ask` to compare |
| `questions/*.yaml` | Optional. Questions with known answers, rerun by `one check` |
| `data/*.csv` | Optional. Rows behind a concept, so counts are real |

A term can carry a `where` filter, written as `[column, operator, value]`. A child starts from its parent's rows, so it can narrow the parent and never widen it.

## In a pull request

`.github/workflows/one.yml` runs `one check` and the tests on every pull request. A branch that redefines the core, orphans a term or breaks a known answer does not merge.

This is the same lane logic as [The Ontology Rewrites Itself Now. Who Signs the Commit?](https://strategictensors.substack.com): a change to the core is the red lane and needs every branch owner. A change inside a branch is green or amber.

## What comes next

- `one promote`: move a branch term into the core only when a second branch needs it, and only if something else leaves
- `one export`: write the whole thing as RDF and OWL, so it can leave any platform it lands on
- The tree as a picture that redraws itself on every merge
- The history rebuilt as chapters, so `git checkout chapter-3` shows the company mid-argument

## About the example

The company, its teams and its 2,012 parties are invented. The data is generated by `scripts/make_data.py` with a fixed seed, so the numbers above never move.

## Merging back to main

Every branch walks home eventually. Mine is called MBA.

It merges back to main in mid-2027, when UCD Smurfit is done with me. Wiser. Sharper. More strategic. No conflicts expected.

After that I want a full-time role, and either side of the Atlantic works for me.

If your company is still counting its customers five ways, [find me on LinkedIn](https://www.linkedin.com/in/nishant0510/) or open an issue here. I review pull requests.

Nishant Sharma, [Strategic Tensors](https://strategictensors.substack.com)

MIT licensed. Views are my own.
