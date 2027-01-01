"""The model behind `one`: a small core (the ONE) and the branches that grow out of it.

A world is a folder with:
  core/one.yaml         the purpose of the business and a dozen concepts, each with an owner
  branches/*.yaml       team vocabularies; every term must link back to the core
  before/*.yaml         optional: how each team defined things before there was a core
  questions/*.yaml      optional: questions with known answers, rerun as tests
"""
import csv
import glob
import os

import yaml

LINKS = ("is_a", "measures", "part_of")
ROOT = "ONE"


class OneError(Exception):
    pass


def _load(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _test(row, cond):
    """One condition: [field, operator, value]. Numbers compare as numbers, everything else as text."""
    if not isinstance(cond, list) or len(cond) != 3:
        raise OneError(f"A condition must be [field, operator, value], got {cond!r}")
    field, op, want = cond
    if field not in row:
        raise OneError(f"No column called {field!r} in the data")
    have = row[field]
    if op in ("in", "not in"):
        hit = have in [str(w) for w in _as_list(want)]
        return hit if op == "in" else not hit
    a, b = _num(have), _num(want)
    if a is None or b is None:
        a, b = str(have), str(want)
    if op == "==": return a == b
    if op == "!=": return a != b
    if op == ">": return a > b
    if op == ">=": return a >= b
    if op == "<": return a < b
    if op == "<=": return a <= b
    raise OneError(f"Unknown operator {op!r}")


class World:
    def __init__(self, root="."):
        self.root = os.path.abspath(root)
        core_path = os.path.join(self.root, "core", "one.yaml")
        if not os.path.exists(core_path):
            raise OneError(f"No core/one.yaml under {self.root}. Run `one init` to plant one.")
        core = _load(core_path)
        self.purpose = str(core.get("purpose", "")).strip()
        self.budget = int(core.get("budget", 12))
        self.concepts = {k: (v or {}) for k, v in (core.get("concepts") or {}).items()}
        self.branches, self.terms, self.collisions, self.redefined = {}, {}, [], []
        for path in sorted(glob.glob(os.path.join(self.root, "branches", "*.yaml"))):
            data = _load(path)
            name = data.get("branch") or os.path.splitext(os.path.basename(path))[0]
            self.branches[name] = data
            for term, info in (data.get("terms") or {}).items():
                if term in self.concepts:
                    self.redefined.append((term, name))
                elif term in self.terms:
                    self.collisions.append((term, self.terms[term][0], name))
                else:
                    self.terms[term] = (name, info or {})
        self._tables, self._rows = {}, {}

    # ------------------------------------------------------------ lookup
    def home(self, name):
        """Where a name lives: 'core', a branch name, or None."""
        if name in self.concepts:
            return "core"
        return self.terms[name][0] if name in self.terms else None

    def info(self, name):
        if name in self.concepts:
            return self.concepts[name]
        return self.terms[name][1] if name in self.terms else None

    def parents(self, name):
        info = self.info(name) or {}
        return [(link, target) for link in LINKS for target in _as_list(info.get(link))]

    def children(self, name):
        names = list(self.concepts) + list(self.terms)
        return [n for n in names if any(l == "is_a" and t == name for l, t in self.parents(n))]

    def descendants(self, name, depth=1):
        out = []
        for child in self.children(name):
            out.append((child, depth))
            out.extend(self.descendants(child, depth + 1))
        return out

    def trace(self, name):
        """Walk a name home. Returns (steps, problem): steps are (name, home, link to the next step)."""
        steps, seen, current = [], set(), name
        while True:
            if self.home(current) is None:
                where = f"{steps[-1][0]} points to {current}, which" if steps else current
                return steps, f"{where} is not defined anywhere"
            if current in seen:
                return steps, f"{current} leads back to itself"
            seen.add(current)
            parents = self.parents(current)
            if not parents:
                if self.home(current) == "core":
                    steps.append((current, "core", "serves"))
                    return steps, None
                steps.append((current, self.home(current), None))
                return steps, f"{current} has no is_a, measures or part_of link"
            link, target = parents[0]
            steps.append((current, self.home(current), link))
            current = target

    # ------------------------------------------------------------ data
    def _table(self, rel):
        if rel not in self._tables:
            path = os.path.join(self.root, rel)
            if not os.path.exists(path):
                raise OneError(f"Data file {rel} not found")
            with open(path, newline="", encoding="utf-8") as fh:
                self._tables[rel] = list(csv.DictReader(fh))
        return self._tables[rel]

    def _filter(self, rows, where):
        return [r for r in rows if all(_test(r, c) for c in _as_list(where) if c)]

    def rows(self, name):
        """Rows behind a name. A child starts from its parents' rows, so it can narrow but never widen."""
        if name in self._rows:
            return self._rows[name]
        info = self.info(name)
        if info is None:
            raise OneError(f"{name} is not defined anywhere")
        kinds = [t for l, t in self.parents(name) if l == "is_a"]
        if kinds:
            sets = [self.rows(k) for k in kinds]
            if any(s is None for s in sets):
                return None
            ids = set.intersection(*[{r["id"] for r in s} for s in sets])
            rows = [r for r in sets[0] if r["id"] in ids]
        elif info.get("rows"):
            rows = self._table(info["rows"])
        else:
            return None
        self._rows[name] = self._filter(rows, info.get("where"))
        return self._rows[name]

    def count(self, name):
        rows = self.rows(name)
        return None if rows is None else len(rows)

    def before(self, name):
        """How each team answered the same question before there was a core."""
        out = []
        for path in sorted(glob.glob(os.path.join(self.root, "before", "*.yaml"))):
            data = _load(path)
            team = data.get("team") or os.path.splitext(os.path.basename(path))[0]
            for term, info in (data.get("terms") or {}).items():
                if term.lower() == name.lower() and info.get("rows"):
                    rows = self._filter(self._table(info["rows"]), info.get("where"))
                    out.append((team, len(rows), str(info.get("definition", "")).strip()))
        return out

    def questions(self):
        out = []
        for path in sorted(glob.glob(os.path.join(self.root, "questions", "*.yaml"))):
            out.extend(_load(path).get("questions") or [])
        return out

    def answer(self, question):
        names = _as_list(question.get("all_of") or question.get("count"))
        sets = [self.rows(n) for n in names]
        if not sets or any(s is None for s in sets):
            raise OneError(f"Cannot answer {question.get('ask')!r}: no data behind {names}")
        return len(set.intersection(*[{r["id"] for r in s} for s in sets]))

    # ------------------------------------------------------------ the rules
    def check(self):
        """Returns a list of (passed, rule, detail)."""
        out = []
        add = lambda ok, rule, detail: out.append((bool(ok), rule, detail))
        add(self.purpose, "the ONE states its purpose", self.purpose or "core/one.yaml has no purpose line")
        n = len(self.concepts)
        add(n <= self.budget, "the core stays within its budget", f"{n} of {self.budget} concepts used")
        bare = [c for c, i in self.concepts.items() if not i.get("definition") or not i.get("owner")]
        add(not bare, "every core concept has a definition and an owner",
            "missing on: " + ", ".join(bare) if bare else f"{n} concepts, {n} owners")
        loose = [f"{c} -> {t}" for c in self.concepts for _, t in self.parents(c) if t not in self.concepts]
        add(not loose, "the core only refers to itself", ", ".join(loose) if loose else "no outside references")
        unowned = [b for b, d in self.branches.items() if not d.get("owner")]
        add(not unowned, "every branch has an owner",
            "missing on: " + ", ".join(unowned) if unowned else f"{len(self.branches)} branches")
        add(not self.redefined, "no branch redefines a core concept",
            "; ".join(f"{b} redefines {t}" for t, b in self.redefined) if self.redefined else "the core is defined once")
        add(not self.collisions, "no two branches claim the same term",
            "; ".join(f"{t} is claimed by {a} and {b}" for t, a, b in self.collisions) if self.collisions
            else f"{len(self.terms)} terms, no collisions")
        orphans = []
        for term in self.terms:
            _, problem = self.trace(term)
            if problem:
                orphans.append(f"{term} ({self.terms[term][0]}): {problem}")
        add(not orphans, "every term reaches the ONE",
            "ORPHAN " + "; ORPHAN ".join(orphans) if orphans else f"{len(self.terms)} terms walk home")
        vague = [t for t, (_, i) in self.terms.items() if not i.get("definition")]
        add(not vague, "every term has a definition", "missing on: " + ", ".join(vague) if vague else "all defined")
        wrong, asked = [], 0
        for q in self.questions():
            asked += 1
            try:
                got = self.answer(q)
            except OneError as err:
                wrong.append(str(err)); continue
            if got != q.get("expect"):
                wrong.append(f"{q.get('ask')!r} expected {q.get('expect')}, got {got}")
        if asked:
            add(not wrong, "the known answers still hold", "; ".join(wrong) if wrong else f"{asked} questions, {asked} right")
        return out
