import os
import shutil

import pytest

from one.cli import main
from one.model import World

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def copy(tmp_path):
    """A throwaway copy of the example world that a test is free to break."""
    for folder in ("core", "branches", "data", "questions"):
        shutil.copytree(os.path.join(ROOT, folder), tmp_path / folder)
    return tmp_path


def failed(world):
    return [rule for ok, rule, _ in world.check() if not ok]


def test_the_rules_hold():
    assert failed(World(ROOT)) == []


def test_five_answers_before_and_one_after():
    world = World(ROOT)
    assert len({n for _, n, _ in world.before("Customer")}) == 5
    assert world.count("Customer") == 979


def test_every_term_walks_home():
    world = World(ROOT)
    for term in world.terms:
        steps, problem = world.trace(term)
        assert problem is None, term
        assert steps[-1][1] == "core"


def test_trace_shows_the_path():
    steps, problem = World(ROOT).trace("ChurnRate")
    assert problem is None
    assert [name for name, _, _ in steps] == ["ChurnRate", "Subscription"]


def test_a_branch_can_only_narrow():
    world = World(ROOT)
    for term in world.terms:
        for link, parent in world.parents(term):
            if link == "is_a" and world.count(term) is not None:
                assert world.count(term) <= world.count(parent), term


def test_the_rogue_branch_is_rejected(copy):
    shutil.copy(os.path.join(ROOT, "examples", "rogue.yaml"), copy / "branches" / "rogue.yaml")
    broken = failed(World(str(copy)))
    assert "no branch redefines a core concept" in broken
    assert "every term reaches the ONE" in broken
    assert main(["--root", str(copy), "check"]) == 1


def test_the_core_has_a_budget(copy):
    path = copy / "core" / "one.yaml"
    path.write_text(path.read_text() + '  Warehouse:\n    definition: "Where the coffee waits."\n    owner: operations-lead\n')
    assert failed(World(str(copy))) == ["the core stays within its budget"]


def test_a_changed_definition_breaks_a_known_answer(copy):
    path = copy / "branches" / "finance.yaml"
    path.write_text(path.read_text().replace('[last_paid, "<", "2026-09-02"]', '[last_paid, "<", "2026-10-02"]'))
    assert failed(World(str(copy))) == ["the known answers still hold"]


def test_init_plants_a_world_that_passes(tmp_path):
    assert main(["--root", str(tmp_path), "init"]) == 0
    assert main(["--root", str(tmp_path), "check"]) == 0
