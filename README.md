# z3-printable-escape-verifier

Formal **Z3 SMT solver** verification script for printable logic and escape room puzzles—demonstrated on *The Conference Room Badge Mix-Up* (a free 5-minute, 2-page print-and-play office deduction puzzle from [KitFlow Studio](https://kitflowstudio.com/)).

Before laying out any printable PDF puzzle sheet, this script proves three properties mathematically:

1. **Satisfiability (`SAT`)**: At least one contradiction-free assignment exists across coworkers, conference rooms, and keycard badges.
2. **Uniqueness (`UNSAT` negation)**: Adding `Not(solution)` to the solver returns `unsat`, guaranteeing players never hit an ambiguous 50/50 guess.
3. **Strict Non-Redundancy**: Dropping *any* individual clue—or *any* single atomic sub-clause—immediately yields `> 1` valid solutions, proving every sentence on the player sheet is mathematically necessary.

---

## Puzzle Model: *The Conference Room Badge Mix-Up*

- **Coworkers:** `Priya`, `Tessa`, `Caleb`
- **Conference Rooms (Hallway Order):** `Birch (Rm 301)` (`1`), `Heron (Rm 302)` (`2`), `Linden (Rm 303)` (`3`)
- **Visitor Keycard Badges:** `{4, 6, 9}`
- **Lock Code Rule:** Read the badge numbers in hallway room order: `Birch (Rm 301) - Heron (Rm 302) - Linden (Rm 303)`.

### Z3 Decision Variables & Base Bijections

The model declares 9 integer variables:

- Coworker rooms: `priya_room`, `tessa_room`, `caleb_room` $\in \{1, 2, 3\}$ with `Distinct(...)`
- Coworker badges: `priya_badge`, `tessa_badge`, `caleb_badge` $\in \{4, 6, 9\}$ with `Distinct(...)`
- Room badges: `birch_badge`, `heron_badge`, `linden_badge` $\in \{4, 6, 9\}$ with `Distinct(...)`
- Implication linking: for each coworker, `(room == r) => (coworker_badge == room_badge)`

### Atomic Clues Encoded

| Clue ID | Printed Source | Natural-Language Clue | Z3 Constraint(s) |
|---|---|---|---|
| `clue_1` | Front Desk Sign-In | Priya is carrying a higher-numbered badge than Tessa. | `priya_badge > tessa_badge` |
| `clue_2` | Calendar Invite Note | Caleb is carrying a lower-numbered badge than Tessa, and Priya is not in Linden (Rm 303). | `caleb_badge < tessa_badge`, `priya_room != 3` |
| `clue_3` | IT Keycard Receipt | Whoever walked into Birch (Rm 301) is carrying Badge #6. | `birch_badge == 6` |

---

## Quickstart

```bash
pip install -r requirements.txt
python verify_badge_mixup.py
```

### Verified CLI Output

```text
[1/3] SAT check: sat
      Priya -> Heron (Rm 302) / Badge #9; Tessa -> Birch (Rm 301) / Badge #6; Caleb -> Linden (Rm 303) / Badge #4
      Lock Code (Birch - Heron - Linden): 6 - 9 - 4
[2/3] Uniqueness check (Not(solution)): unsat
[3/3] Strict non-redundancy check (dropping each clue individually):
      Drop clue_1: 4 valid solutions (expected > 1)
      Drop clue_2: 6 valid solutions (expected > 1)
      Drop clue_3: 4 valid solutions (expected > 1)
      Atomic clause non-redundancy check:
      Drop clue_1[0]: 4 valid solutions (expected > 1)
      Drop clue_2[0]: 4 valid solutions (expected > 1)
      Drop clue_2[1]: 2 valid solutions (expected > 1)
      Drop clue_3[0]: 4 valid solutions (expected > 1)
ALL Z3 PROOFS PASSED: SAT + UNIQUE (UNSAT negation) + STRICT NON-REDUNDANCY.
```

---

## Related Print-and-Play Downloads & Free Host Tools

- **Download the verified 2-page free PnP on Itch.io:** [The Conference Room Badge Mix-Up — Free 5-Minute Office Escape Room Mini-Puzzle](https://kitflowstudio.itch.io/conference-room-badge-mix-up-free-office-escape-room) (US Letter & A4, strict `0.0%` color Eco-Ink, pen/pencil only)
- **Full 20–30 minute office escape kit:** [The Missing Launch File](https://kitflowstudio.com/downloads/missing-launch-file-printable-office-escape-room/)
- **Free zero-login browser tools hub:** [KitFlow Free Resources](https://kitflowstudio.com/free-resources/)
- **DIY Escape Room Cipher Maker (Caesar, Atbash, A1Z26 with print-hidden host key):** [Free Tabletop Cipher Wheel Maker](https://kitflowstudio.com/free-tabletop-cipher-wheel-maker/)
- **Studio Home:** [KitFlow Studio (`kitflowstudio.com`)](https://kitflowstudio.com/)

---

## License

MIT License — Copyright (c) 2026 Esfera Group LLC / KitFlow Studio. See [`LICENSE`](./LICENSE).
