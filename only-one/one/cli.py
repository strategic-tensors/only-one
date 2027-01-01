"""`one`: keep a small core ontology and make every branch grow out of it."""
import argparse
import os
import sys

from . import __version__
from .model import ROOT, OneError, World

COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if COLOR else text


def green(t): return paint(t, "32")
def red(t): return paint(t, "31")
def amber(t): return paint(t, "33")
def dim(t): return paint(t, "2")
def bold(t): return paint(t, "1")


def num(n):
    return f"{n:,}"


# ---------------------------------------------------------------- ask
def cmd_ask(world, args):
    name = args.name
    if world.home(name) is None:
        match = [n for n in list(world.concepts) + list(world.terms) if n.lower() == name.lower()]
        if not match:
            raise OneError(f"{name} is not defined anywhere. Try `one tree` to see what is.")
        name = match[0]
    print(bold(f"How many {name}?"))
    before = world.before(name)
    if before and args.world in ("both", "before"):
        print(f"\n{amber('Before the ONE')}  {dim('each team answers for itself')}")
        for team, n, definition in before:
            print(f"  {team:<12}{num(n):>8}   {dim(definition)}")
        counts = [n for _, n, _ in before]
        print(f"  {dim('spread')}      {num(min(counts)):>8} to {num(max(counts))}  {red(f'({len(set(counts))} different answers)')}")
    if args.world in ("both", "one"):
        total = world.count(name)
        if total is None:
            raise OneError(f"{name} has no data behind it, so there is nothing to count")
        info = world.info(name)
        print(f"\n{green('After the ONE')}  {dim('one definition, one owner')}")
        print(f"  {name:<12}{green(num(total)):>8}   {dim(str(info.get('definition', '')).strip())}")
        subs = [(n, d) for n, d in world.descendants(name) if world.count(n) is not None]
        if subs:
            print(f"\n  {dim('named subsets, each owned by a branch')}")
            for sub, depth in subs:
                n = world.count(sub)
                share = f"{100 * n / total:.0f}%" if total else "-"
                print(f"  {'  ' * depth}{sub:<{30 - 2 * depth}}{num(n):>8}  {share:>4}   {dim(world.home(sub))}")
    return 0


# ---------------------------------------------------------------- trace
def cmd_trace(world, args):
    steps, problem = world.trace(args.name)
    indent = ""
    for i, (name, home, link) in enumerate(steps):
        info = world.info(name) or {}
        where = "core" if home == "core" else f"branch: {home}"
        head = name if i == 0 else f"{indent}{dim('└─')} {dim(steps[i - 1][2].replace('_', ' '))} {dim('─▶')} {bold(name)}"
        print(f"{bold(head) if i == 0 else head}  {dim('(' + where + ')')}  {dim(str(info.get('definition', '')).strip())}")
        indent += "   "
    if problem:
        print(f"{indent}{red('ORPHAN')}  {problem}")
        return 1
    print(f"{indent}{dim('└─')} {dim('serves')} {dim('─▶')} {green(ROOT)}  {world.purpose}")
    print(dim(f"\n{len(steps)} step{'s' if len(steps) != 1 else ''} home."))
    return 0


# ---------------------------------------------------------------- check
def cmd_check(world, args):
    results = world.check()
    for ok, rule, detail in results:
        mark = green("pass") if ok else red("FAIL")
        print(f"  {mark}  {rule:<50} {dim(detail) if ok else detail}")
    failed = sum(1 for ok, _, _ in results if not ok)
    print()
    if failed:
        print(red(f"{failed} rule{'s' if failed != 1 else ''} broken. The ONE does not accept this."))
        return 1
    print(green("All rules hold. There is still only ONE."))
    return 0


# ---------------------------------------------------------------- tree
def cmd_tree(world, args):
    print(f"{green(ROOT)}  {world.purpose}")
    linked = lambda parent: [n for n in list(world.concepts) + list(world.terms)
                             if any(t == parent for _, t in world.parents(n))]
    def draw(name, prefix, last):
        home = world.home(name)
        link = next((l for l, _ in world.parents(name)), None)
        tag = "" if home == "core" else dim(f"  {home}" + (f", {link.replace('_', ' ')}" if link and link != "is_a" else ""))
        print(f"{prefix}{'└─ ' if last else '├─ '}{bold(name) if home == 'core' else name}{tag}")
        kids = linked(name)
        for i, kid in enumerate(kids):
            draw(kid, prefix + ("   " if last else "│  "), i == len(kids) - 1)
    roots = [c for c in world.concepts if not world.parents(c)]
    for i, root in enumerate(roots):
        draw(root, "", i == len(roots) - 1)
    nt, nb = len(world.terms), len(world.branches)
    print(dim(f"\n{len(world.concepts)} of {world.budget} core concepts, {nt} term{'' if nt == 1 else 's'} in {nb} branch{'' if nb == 1 else 'es'}."))
    return 0


# ---------------------------------------------------------------- init
CORE_TEMPLATE = """# The ONE. Keep it small enough that one person can hold it in their head.
purpose: "Say in one sentence what this business does."
budget: 12          # the most concepts the core may hold; `one check` enforces it

concepts:
  Party:
    definition: "A person or organisation we deal with."
    owner: you
  Customer:
    is_a: Party
    definition: "A party that pays us."
    owner: you
  Product:
    definition: "Something we sell."
    owner: you
"""

BRANCH_TEMPLATE = """# A branch may specialise the core. It may never redefine it.
branch: example
owner: someone-who-answers-for-it
imports: one

terms:
  KeyCustomer:
    is_a: Customer
    definition: "A customer we would notice losing."
"""


def cmd_init(args):
    made = []
    for rel, body in (("core/one.yaml", CORE_TEMPLATE), ("branches/example.yaml", BRANCH_TEMPLATE)):
        path = os.path.join(args.root, rel)
        if os.path.exists(path):
            print(dim(f"kept     {rel} (already there)"))
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
        made.append(rel)
        print(green(f"planted  {rel}"))
    if made:
        print("\nNext: write your purpose in core/one.yaml, then run `one check` and `one tree`.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="one", description=__doc__)
    parser.add_argument("--root", default=".", help="folder that holds core/ and branches/ (default: here)")
    parser.add_argument("--version", action="version", version=f"one {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    ask = sub.add_parser("ask", help="count something, before and after the ONE")
    ask.add_argument("name"); ask.add_argument("--world", choices=("both", "before", "one"), default="both")
    trace = sub.add_parser("trace", help="walk any term back to the ONE")
    trace.add_argument("name")
    sub.add_parser("check", help="run the rules; exits 1 if any is broken")
    sub.add_parser("tree", help="draw the trunk and its branches")
    sub.add_parser("init", help="plant a starter core and one branch in this folder")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            return cmd_init(args)
        world = World(args.root)
        return {"ask": cmd_ask, "trace": cmd_trace, "check": cmd_check, "tree": cmd_tree}[args.command](world, args)
    except OneError as err:
        print(red(f"one: {err}"), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
