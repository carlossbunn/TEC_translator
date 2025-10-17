
#!/usr/bin/env python3
# -*- coding: utf-8 -*-


"""
Turing Machine Model Translator
- Input:  .in file for morphett.info/turing/turing.html
  First line is ";S" (Sipser/semi-infinite) or ";I" (doubly infinite).
- Output: .out file that runs on the opposite model.

This script implements the translation patterns you outlined, packaged cleanly:
- Sipser -> Doubly Infinite: inserts an initial routine to shift right and mark the left edge,
  and rewrites state "0" to "ini" while preserving original transitions.
- Doubly Infinite -> Sipser: adds left ("#") and right ("&") sentinels and the round-trip routines
  that guarantee space on both sides while returning to the calling state.

Assumptions
- Alphabet is {0,1,_} in the input machines (as per task: languages over {0,1}, '_' is blank).
- Morphett simulator wildcards "*" are allowed (as per the simulator's extended syntax).
- State "0" is the initial state in the input, per spec.
"""

from dataclasses import dataclass
from pathlib import Path
import re
from typing import List, Tuple, Set

Transition = List[str]  # [state, read, write, move, next_state]

def load_program(path: Path) -> Tuple[str, List[Transition]]:
    """
    Load .in file, detect header ;S or ;I, and parse transitions.
    Strips inline comments that start with ';' anywhere on a line.
    Returns (model, transitions).
    """
    text = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    # Drop empty lines
    lines = [ln for ln in text if ln.strip() != ""]
    if not lines:
        raise ValueError("Arquivo de entrada vazio.")
    header = lines[0].strip()
    if not header.startswith(";"):
        raise ValueError("A primeira linha deve iniciar com ';S' ou ';I'.")
    if header[:2] not in (";S", ";I"):
        raise ValueError("Cabeçalho inválido. Use ';S' (Sipser) ou ';I' (Duplamente Infinita).")
    model = "S" if header.startswith(";S") else "I"

    transitions: List[Transition] = []
    for ln in lines[1:]:
        # Remove inline comments beginning with ';'
        if ";" in ln:
            ln = ln.split(";", 1)[0]
        ln = ln.strip()
        if not ln:
            continue
        parts = ln.split()
        if len(parts) != 5:
            raise ValueError(f"Linha inválida (esperado 5 campos): {ln!r}")
        transitions.append(parts)
    return model, transitions

def write_program(path: Path, header: str, transitions: List[Transition]) -> None:
    """
    Write output program with given header (';S' or ';I') and transitions.
    """
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(header + "\n")
        for t in transitions:
            f.write(" ".join(t) + "\n")

def rename_initial_zero_to_ini(transitions: List[Transition]) -> List[Transition]:
    """
    Replace any occurrence of state '0' (source or target) with 'ini'.
    """
    out: List[Transition] = []
    for s, r, w, m, n in transitions:
        if s == "0":
            s = "ini"
        if n == "0":
            n = "ini"
        out.append([s, r, w, m, n])
    return out

def collect_states_and_symbols(transitions: List[Transition]) -> Tuple[Set[str], Set[str]]:
    states: Set[str] = set()
    symbols: Set[str] = set()
    for s, r, w, m, n in transitions:
        states.add(s)
        states.add(n)
        if r != "_":
            symbols.add(r)
        # We don't add '#' or '&' from existing programs per spec.
    return states, symbols

# --------------------------- S -> I (Sipser to Doubly Infinite) ---------------------------

def routine_initial_sipser() -> List[Transition]:
    """
    Initial routine that writes '#' at far left and shifts input right preserving 0/1 parity,
    then returns to beginning and jumps to 'ini'.
    Mirrors the user's 'insere_rotina_inicial_sipser' (cleaned order).
    """
    return [
        ['0', '0', '#', 'r', 'passa0'],
        ['0', '1', '#', 'r', 'passa1'],

        ['passa0', '0', '0', 'r', 'passa0'],
        ['passa0', '1', '0', 'r', 'passa1'],
        ['passa0', '_', '0', 'r', 'retornaInicio'],

        ['passa1', '0', '1', 'r', 'passa0'],
        ['passa1', '1', '1', 'r', 'passa1'],
        ['passa1', '_', '1', 'r', 'retornaInicio'],

        ['retornaInicio', '*', '*', 'l', 'retornaInicio'],
        ['retornaInicio', '#', '#', 'r', 'ini'],

        # If '#' ever read during normal exec, just step right and continue.
        ['*', '#', '#', 'r', '*'],
    ]

def convert_sipser_to_inf(transitions: List[Transition]) -> List[Transition]:
    """
    1) Rename '0' -> 'ini' in both source/target.
    2) Prepend the initial routine.
    """
    out = rename_initial_zero_to_ini(transitions)
    # Place original transitions first or last? Putting originals first is okay;
    # the initial '0' transitions will be shadowed by our routine since the head starts at state 0.
    # To be explicit, we append the routine at the end.
    out.extend(routine_initial_sipser())
    return out

# --------------------------- I -> S (Doubly Infinite to Sipser) ---------------------------

def routine_initial_infinite() -> List[Transition]:
    """
    Places left '#' and right '&' sentinels, then returns to start and jumps to 'ini'.
    Mirrors 'insere_rotina_inicial_infinita'.
    """
    return [
        ['0', '0', '#', 'r', 'passa0'],
        ['0', '1', '#', 'r', 'passa1'],

        ['passa0', '0', '0', 'r', 'passa0'],
        ['passa0', '1', '0', 'r', 'passa1'],
        ['passa0', '_', '0', 'r', 'marcaFim'],

        ['passa1', '0', '1', 'r', 'passa0'],
        ['passa1', '1', '1', 'r', 'passa1'],
        ['passa1', '_', '1', 'r', 'marcaFim'],

        ['marcaFim', '_', '&', 'l', 'retornaInicio'],

        ['retornaInicio', '*', '*', 'l', 'retornaInicio'],
        ['retornaInicio', '#', '#', 'r', 'ini'],
    ]

def convert_inf_to_sipser(transitions: List[Transition]) -> List[Transition]:
    """
    Implements the user's 'faz_duplaInf' logic:
    - Rename '0'->'ini' for both source & target to preserve original transitions.
    - Add initial routine (left '#' and right '&').
    - For every (state, symbol) in the alphabet, generate the passing/shift/return scaffolding
      that ensures space and returns to caller, including right-edge expansion with '&'.
    """
    base = rename_initial_zero_to_ini(transitions)
    states, symbols = collect_states_and_symbols(base)

    out: List[Transition] = []
    out.extend(base)
    out.extend(routine_initial_infinite())

    # 1st loop: seed passaHash and walk to blanks
    for q in states:
        for a in symbols:
            out.append([f"{q}passaHash", a, "_", "r", f"{q}passaHash{a}"])
        out.append([q, "#", "#", "r", f"{q}passaHash"])
        out.append([f"{q}passaHash", "_", "_", "r", f"{q}passaHashBranco"])
        out.append([f"{q}passaHashBranco", "_", "_", "r", f"{q}passaHashBranco"])
        for a in symbols:
            out.append([f"{q}passaHashBranco", a, "_", "r", f"{q}passaHash{a}"])

    # 2nd loop: streaming swap while passing the hash
    for q in states:
        for a in symbols:
            for b in symbols:
                out.append([f"{q}passaHash{a}", b, a, "r", f"{q}passaHash{b}"])

    # 3rd loop: return to q after allocating and shifting
    for a in symbols:
        for q in states:
            out.append([f"{q}passaHashBranco{a}", "_", "0", "r", q])
            out.append([f"{q}passaHash{a}", "_", a, "r", f"{a}volta{q}"])
            out.append([f"{a}volta{q}", "*", "*", "l", f"{a}volta{q}"])
            out.append([f"{a}volta{q}", "#", "#", "r", q])

    # Right-edge expansion for all states except the known initial routine states
    exclude = {"0", "passa0", "passa1", "marcaFim", "retornaInicio"}
    observed_first_states = set(t[0] for t in out if t[0] not in exclude)
    for q in sorted(observed_first_states):
        out.append([q, "&", "_", "r", f"espacoDireita{q}"])
        out.append([f"espacoDireita{q}", "_", "&", "l", q])

    return out

def translate(input_path: Path, output_path: Path) -> str:
    model, transitions = load_program(input_path)
    if model == "S":
        out_transitions = convert_sipser_to_inf(transitions)
        write_program(output_path, ";I", out_transitions)
        return "S→I"
    else:
        out_transitions = convert_inf_to_sipser(transitions)
        write_program(output_path, ";S", out_transitions)
        return "I→S"

def main():
    import argparse
    p = argparse.ArgumentParser(description="Tradutor de MT (Sipser ↔ Duplamente Infinita) para morphett.info")
    p.add_argument("input", type=Path, help="Arquivo .in de entrada (primeira linha ;S ou ;I)")
    p.add_argument("-o", "--output", type=Path, help="Arquivo .out de saída (default: <input>.out)")
    args = p.parse_args()

    input_path: Path = args.input
    if not input_path.exists():
        raise SystemExit(f"Arquivo não encontrado: {input_path}")
    output_path: Path = args.output or input_path.with_suffix(".out")

    mode = translate(input_path, output_path)
    print(f"Conversão concluída ({mode}). Saída em: {output_path}")

if __name__ == "__main__":
    main()
