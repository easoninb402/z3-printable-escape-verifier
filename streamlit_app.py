#!/usr/bin/env python3
"""Interactive Streamlit showcase for z3-printable-escape-verifier."""

from __future__ import annotations

import re

import streamlit as st

from verify_badge_mixup import (
    CLUE_TEXTS,
    EXPECTED_LOCK_CODE,
    ROOM_NAMES,
    build_model,
    count_solutions,
)

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _encode_cipher(word: str, method: str, shift: int) -> tuple[str, str, list[str]]:
    """Encode an A-Z phrase and return (encoded, rule_text, mapped_alphabet)."""
    clean = re.sub(r"[^A-Z ]", "", word.upper()).strip() or "KEYVAULT"
    clean = clean[:18]
    if method == "Caesar Shift":
        mapped = [ALPHABET[(i + shift) % 26] for i in range(26)]
        out = "".join(
            " " if ch == " " else ALPHABET[(ALPHABET.index(ch) + shift) % 26]
            for ch in clean
        )
        rule = (
            f"Caesar Shift +{shift}: shift each letter backward by {shift} "
            "positions on the lookup table to decode."
        )
    elif method == "Atbash Mirror":
        mapped = [ALPHABET[25 - i] for i in range(26)]
        out = "".join(
            " " if ch == " " else ALPHABET[25 - ALPHABET.index(ch)]
            for ch in clean
        )
        rule = "Atbash Mirror: reflect every letter across A <-> Z."
    else:
        mapped = [str(i + 1) for i in range(26)]
        tokens = [
            "/" if ch == " " else str(ALPHABET.index(ch) + 1)
            for ch in clean
        ]
        out = " - ".join(tokens)
        rule = "A1Z26 Numbers: convert each number back to its 1-26 alphabet letter."
    return out, rule, mapped


def _format_solution_rows(solutions: list[dict[str, int]]) -> list[dict[str, str]]:
    """Convert raw Z3 integer models into readable assignment rows."""
    rows: list[dict[str, str]] = []
    for idx, sol in enumerate(solutions, start=1):
        code = f"{sol['birch_badge']} - {sol['heron_badge']} - {sol['linden_badge']}"
        rows.append(
            {
                "#": str(idx),
                "Priya": f"{ROOM_NAMES[sol['priya_room']]} (Badge #{sol['priya_badge']})",
                "Tessa": f"{ROOM_NAMES[sol['tessa_room']]} (Badge #{sol['tessa_badge']})",
                "Caleb": f"{ROOM_NAMES[sol['caleb_room']]} (Badge #{sol['caleb_badge']})",
                "Lock Code (Birch-Heron-Linden)": code,
            }
        )
    return rows


def main() -> None:
    st.set_page_config(
        page_title="Z3 Printable Escape Verifier | KitFlow Studio",
        page_icon="🔐",
        layout="wide",
    )

    with st.sidebar:
        st.header("KitFlow Studio Links")
        st.markdown(
            """
- [KitFlow Studio Home](https://kitflowstudio.com/)
- [4 Free Zero-Login Browser Tools](https://kitflowstudio.com/free-resources/)
- [Print-Ready Cipher Wheel Maker](https://kitflowstudio.com/free-tabletop-cipher-wheel-maker/)
- [Full Office Escape Kit ($9)](https://kitflowstudio.com/downloads/missing-launch-file-printable-office-escape-room/)
- [Free 2-Page PnP on Itch.io](https://kitflowstudio.itch.io/conference-room-badge-mix-up-free-office-escape-room)
- [Zenodo DOI: 10.5281/zenodo.24914994](https://doi.org/10.5281/zenodo.24914994)
            """
        )
        st.caption(
            "MIT-licensed Z3 SMT verifier built for 0.0% color Eco-Ink "
            "printable logic puzzles (US Letter & A4)."
        )

    st.title("Z3 Printable Escape Verifier")
    st.caption(
        "Formal SAT, uniqueness, and atomic non-redundancy proof for "
        "*The Conference Room Badge Mix-Up* (KitFlow Studio)."
    )

    tab1, tab2 = st.tabs(
        [
            "Live Z3 Uniqueness & Non-Redundancy Prover",
            "DIY Cipher Preview (Caesar / Atbash / A1Z26)",
        ]
    )

    vars_map, base_constraints, clues = build_model()

    with tab1:
        st.subheader("Toggle Printed Clues to Test Strict Non-Redundancy")
        st.write(
            "All four atomic clauses below are required for a unique solution "
            f"(hallway lock code `{EXPECTED_LOCK_CODE}`). Uncheck any single clause "
            "to watch Z3 enumerate the ambiguous models that appear immediately."
        )

        col1, col2 = st.columns(2)
        with col1:
            use_c1 = st.checkbox(
                f"Clue 1 (Front Desk): {CLUE_TEXTS['clue_1']}",
                value=True,
            )
            use_c2a = st.checkbox(
                "Clue 2a (Calendar): Caleb holds a lower-numbered badge than Tessa.",
                value=True,
            )
        with col2:
            use_c2b = st.checkbox(
                "Clue 2b (Calendar): Priya is not in Linden (Rm 303).",
                value=True,
            )
            use_c3 = st.checkbox(
                f"Clue 3 (IT Receipt): {CLUE_TEXTS['clue_3']}",
                value=True,
            )

        active_clauses: list = []
        if use_c1:
            active_clauses.append(clues["clue_1"][0])
        if use_c2a:
            active_clauses.append(clues["clue_2"][0])
        if use_c2b:
            active_clauses.append(clues["clue_2"][1])
        if use_c3:
            active_clauses.append(clues["clue_3"][0])

        solutions = count_solutions(
            base_constraints,
            {"active": active_clauses},
            vars_map,
            limit=20,
        )

        if len(solutions) == 1:
            sol = solutions[0]
            lock_code = f"{sol['birch_badge']} - {sol['heron_badge']} - {sol['linden_badge']}"
            st.success(
                f"SAT + UNIQUE (`Not(solution)` is UNSAT) — Exactly 1 valid model. "
                f"Hallway Lock Code: `{lock_code}`"
            )
        elif len(solutions) > 1:
            st.warning(
                f"AMBIGUOUS ({len(solutions)} valid models found) — Dropping an active "
                "clause breaks uniqueness. Players would be forced to guess."
            )
        else:
            st.error("UNSAT — No valid assignment satisfies the active constraints.")

        if solutions:
            st.dataframe(
                _format_solution_rows(solutions),
                use_container_width=True,
                hide_index=True,
            )

        with st.expander("Full Leave-One-Out Non-Redundancy Audit Matrix"):
            audit_items = [
                ("All clues active (baseline)", None),
                ("Drop Clue 1 (Priya > Tessa)", ("clue_1", 0)),
                ("Drop Clue 2a (Caleb < Tessa)", ("clue_2", 0)),
                ("Drop Clue 2b (Priya != Linden)", ("clue_2", 1)),
                ("Drop Clue 3 (Birch == 6)", ("clue_3", 0)),
            ]
            audit_rows = []
            for label, skip in audit_items:
                subset = {
                    cid: [
                        cl
                        for idx, cl in enumerate(cl_list)
                        if skip is None or not (cid == skip[0] and idx == skip[1])
                    ]
                    for cid, cl_list in clues.items()
                }
                cnt = len(count_solutions(base_constraints, subset, vars_map, limit=20))
                audit_rows.append(
                    {
                        "Check": label,
                        "Valid Models": cnt,
                        "Result": "Unique (PASS)" if cnt == 1 else "Ambiguous (> 1)",
                    }
                )
            st.dataframe(audit_rows, use_container_width=True, hide_index=True)

    with tab2:
        st.subheader("Quick Escape Room Cipher Preview")
        c1, c2, c3 = st.columns([2, 1.5, 1])
        with c1:
            secret_word = st.text_input(
                "Secret Answer Word (A-Z, max 18 chars)",
                value="KEYVAULT",
                max_chars=18,
            )
        with c2:
            method = st.selectbox(
                "Cipher Method",
                ["Caesar Shift", "Atbash Mirror", "A1Z26 Numbers"],
            )
        with c3:
            shift = st.slider(
                "Caesar Shift",
                min_value=1,
                max_value=25,
                value=3,
                disabled=(method != "Caesar Shift"),
            )

        encoded, rule_text, mapped = _encode_cipher(secret_word, method, shift)
        st.markdown(f"### Encoded Player Clue: `{encoded}`")
        st.info(rule_text)

        lookup_rows = [
            {"Row": "Plain", **{ch: ch for ch in ALPHABET}},
            {"Row": "Code", **{ch: mapped[i] for i, ch in enumerate(ALPHABET)}},
        ]
        st.dataframe(lookup_rows, use_container_width=True, hide_index=True)

        st.markdown(
            "**Need a print-ready sheet that hides the Host Answer Key automatically?** "
            "Use our zero-login web tool: "
            "[Printable Escape Room Cipher & Secret Code Maker](https://kitflowstudio.com/free-tabletop-cipher-wheel-maker/) "
            "(uses native `@media print` CSS for crisp 0% color ink output on US Letter & A4)."
        )


if __name__ == "__main__":
    main()
