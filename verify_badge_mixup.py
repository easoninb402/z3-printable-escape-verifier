#!/usr/bin/env python3
"""Formal Z3 SMT verifier for *The Conference Room Badge Mix-Up* mini-puzzle.

Verifies three mathematical properties over the puzzle's finite-domain model:
1. SAT: At least one valid coworker-room-badge assignment exists.
2. Uniqueness: Negating the valid assignment makes the system UNSAT.
3. Strict Non-Redundancy: Dropping ANY single clue—or ANY single atomic
   sub-clause—breaks uniqueness (> 1 valid solutions).

Reference puzzle:
  *The Conference Room Badge Mix-Up* (Free 5-Minute Office Escape Mini-Puzzle)
  KitFlow Studio — https://kitflowstudio.com/free-resources/
"""

from __future__ import annotations

from z3 import And, Distinct, Int, Not, Or, Solver, sat, unsat

# Room encoding: 1 = Birch (Rm 301), 2 = Heron (Rm 302), 3 = Linden (Rm 303)
ROOM_BIRCH = 1
ROOM_HERON = 2
ROOM_LINDEN = 3

ROOM_NAMES = {
    ROOM_BIRCH: "Birch (Rm 301)",
    ROOM_HERON: "Heron (Rm 302)",
    ROOM_LINDEN: "Linden (Rm 303)",
}

BADGES = (4, 6, 9)
EXPECTED_LOCK_CODE = "6 - 9 - 4"

CLUE_TEXTS = {
    "clue_1": (
        "Front Desk Sign-In: Priya is carrying a higher-numbered badge than Tessa."
    ),
    "clue_2": (
        "Calendar Invite Note: Caleb is carrying a lower-numbered badge than Tessa, "
        "and Priya is not in Linden (Rm 303)."
    ),
    "clue_3": (
        "IT Keycard Receipt: Whoever walked into Birch (Rm 301) is carrying Badge #6."
    ),
}


def build_model():
    """Construct Z3 integer variables, bijection rules, and atomic clue clauses."""
    vars_map = {
        "priya_room": Int("priya_room"),
        "tessa_room": Int("tessa_room"),
        "caleb_room": Int("caleb_room"),
        "priya_badge": Int("priya_badge"),
        "tessa_badge": Int("tessa_badge"),
        "caleb_badge": Int("caleb_badge"),
        "birch_badge": Int("birch_badge"),
        "heron_badge": Int("heron_badge"),
        "linden_badge": Int("linden_badge"),
    }

    base_constraints = []

    # 1. Each coworker enters one distinct conference room in {1, 2, 3}.
    rooms = [vars_map["priya_room"], vars_map["tessa_room"], vars_map["caleb_room"]]
    for room in rooms:
        base_constraints.append(Or(room == ROOM_BIRCH, room == ROOM_HERON, room == ROOM_LINDEN))
    base_constraints.append(Distinct(*rooms))

    # 2. Each coworker holds one distinct badge in {4, 6, 9}.
    coworker_badges = [
        vars_map["priya_badge"],
        vars_map["tessa_badge"],
        vars_map["caleb_badge"],
    ]
    for badge in coworker_badges:
        base_constraints.append(Or(*[badge == val for val in BADGES]))
    base_constraints.append(Distinct(*coworker_badges))

    # 3. Each room corresponds to one distinct badge in {4, 6, 9}.
    room_badges = [
        vars_map["birch_badge"],
        vars_map["heron_badge"],
        vars_map["linden_badge"],
    ]
    for badge in room_badges:
        base_constraints.append(Or(*[badge == val for val in BADGES]))
    base_constraints.append(Distinct(*room_badges))

    # 4. Couple each coworker's room assignment to that room's badge number.
    for name in ("priya", "tessa", "caleb"):
        r_var = vars_map[f"{name}_room"]
        b_var = vars_map[f"{name}_badge"]
        base_constraints.append(
            And(
                Or(r_var != ROOM_BIRCH, b_var == vars_map["birch_badge"]),
                Or(r_var != ROOM_HERON, b_var == vars_map["heron_badge"]),
                Or(r_var != ROOM_LINDEN, b_var == vars_map["linden_badge"]),
            )
        )

    # 5. Atomic clues matching the printed puzzle sheet.
    clues = {
        "clue_1": [
            vars_map["priya_badge"] > vars_map["tessa_badge"],
        ],
        "clue_2": [
            vars_map["caleb_badge"] < vars_map["tessa_badge"],
            vars_map["priya_room"] != ROOM_LINDEN,
        ],
        "clue_3": [
            vars_map["birch_badge"] == 6,
        ],
    }

    return vars_map, base_constraints, clues


def count_solutions(base_constraints, active_clues, vars_map, limit=10):
    """Enumerate valid models up to `limit` using blocking clauses."""
    solver = Solver()
    solver.add(*base_constraints)
    for clue_clauses in active_clues.values():
        solver.add(*clue_clauses)

    solutions = []
    while len(solutions) < limit and solver.check() == sat:
        model = solver.model()
        sol = {k: model[v].as_long() for k, v in vars_map.items()}
        solutions.append(sol)
        solver.add(Not(And(*[v == sol[k] for k, v in vars_map.items()])))
    return solutions


def main() -> int:
    vars_map, base_constraints, clues = build_model()

    # Step 1: Satisfiability check
    solver = Solver()
    solver.add(*base_constraints)
    for clause_list in clues.values():
        solver.add(*clause_list)

    sat_result = solver.check()
    assert sat_result == sat, f"Expected SAT, got {sat_result}"
    model = solver.model()
    sol = {k: model[v].as_long() for k, v in vars_map.items()}

    lock_code = f"{sol['birch_badge']} - {sol['heron_badge']} - {sol['linden_badge']}"
    print(f"[1/3] SAT check: {sat_result}")
    print(
        f"      Priya -> {ROOM_NAMES[sol['priya_room']]} / Badge #{sol['priya_badge']}; "
        f"Tessa -> {ROOM_NAMES[sol['tessa_room']]} / Badge #{sol['tessa_badge']}; "
        f"Caleb -> {ROOM_NAMES[sol['caleb_room']]} / Badge #{sol['caleb_badge']}"
    )
    print(f"      Lock Code (Birch - Heron - Linden): {lock_code}")
    assert lock_code == EXPECTED_LOCK_CODE, (
        f"Code mismatch: {lock_code} != {EXPECTED_LOCK_CODE}"
    )

    # Step 2: Uniqueness check (negate the found solution -> must be UNSAT)
    neg_solver = Solver()
    neg_solver.add(*base_constraints)
    for clause_list in clues.values():
        neg_solver.add(*clause_list)
    neg_solver.add(Not(And(*[v == sol[k] for k, v in vars_map.items()])))

    uniq_result = neg_solver.check()
    print(f"[2/3] Uniqueness check (Not(solution)): {uniq_result}")
    assert uniq_result == unsat, f"Expected UNSAT (unique solution), got {uniq_result}"

    # Step 3a: Clue-level strict non-redundancy check
    print("[3/3] Strict non-redundancy check (dropping each clue individually):")
    for drop_id in clues:
        subset = {k: v for k, v in clues.items() if k != drop_id}
        sols = count_solutions(base_constraints, subset, vars_map)
        print(f"      Drop {drop_id}: {len(sols)} valid solutions (expected > 1)")
        assert len(sols) > 1, (
            f"{drop_id} is redundant! Dropping it still yielded {len(sols)} solution."
        )

    # Step 3b: Atomic sub-clause non-redundancy check
    flat_clauses = [
        (cid, idx, cl)
        for cid, cl_list in clues.items()
        for idx, cl in enumerate(cl_list)
    ]
    print("      Atomic clause non-redundancy check:")
    for drop_i, (cid, idx, _) in enumerate(flat_clauses):
        subset_clauses = {
            "all": [cl for j, (_, _, cl) in enumerate(flat_clauses) if j != drop_i]
        }
        sols = count_solutions(base_constraints, subset_clauses, vars_map)
        print(f"      Drop {cid}[{idx}]: {len(sols)} valid solutions (expected > 1)")
        assert len(sols) > 1, f"{cid}[{idx}] is redundant!"

    print("ALL Z3 PROOFS PASSED: SAT + UNIQUE (UNSAT negation) + STRICT NON-REDUNDANCY.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
