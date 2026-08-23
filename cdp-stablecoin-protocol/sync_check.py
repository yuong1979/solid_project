#!/usr/bin/env python3
"""sync_check.py — Linked-document consistency verifier for CDP Stablecoin Protocol.

Checks A-F from MIGRATION-AND-SYNC-PLAN.md. Stdlib only.
Usage: python3 sync_check.py [--files <glob>]
       python3 sync_check.py               # check all files
"""

import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

errors = []
warnings = []

spec_path = os.path.join(SCRIPT_DIR, "cdp-stablecoin-spec-v2.md")
overview_path = os.path.join(SCRIPT_DIR, "cdp-stablecoin-overview.md")
glossary_path = os.path.join(SCRIPT_DIR, "cdp-stablecoin-glossary.md")
readme_path = os.path.join(SCRIPT_DIR, "README.md")
config_path = os.path.join(SCRIPT_DIR, "config.json")


def read(path):
    try:
        with open(path) as f:
            return f.read()
    except FileNotFoundError:
        errors.append(f"FILE {path} — not found")
        return ""


def read_lines(path):
    try:
        with open(path) as f:
            return f.readlines()
    except FileNotFoundError:
        errors.append(f"FILE {path} — not found")
        return []


spec_text = read(spec_path)
overview_text = read(overview_path)
glossary_text = read(glossary_path)
readme_text = read(readme_path)
spec_lines = read_lines(spec_path)
overview_lines = read_lines(overview_path)
glossary_lines = read_lines(glossary_path)
readme_lines = read_lines(readme_path)

# ---- Helpers ----


def find_line(text, target, start=0):
    lines = text.split("\n")
    for i, line in enumerate(lines[start:], start=start + 1):
        if target in line:
            return i
    return None


# ===== CHECK A: Section-reference resolution =====

section_headers = {}  # "5" -> line number
subsection_headers = {}  # "5.3" -> line number
appendix_headers = {}  # "D" -> line number

for i, line in enumerate(spec_lines, 1):
    m = re.match(r"^##\s+(\d+)\.\s", line)
    if m:
        section_headers[m.group(1)] = i
        continue
    m = re.match(r"^###\s+(\d+)\.(\d+)\s", line)
    if m:
        subsection_headers[f"{m.group(1)}.{m.group(2)}"] = i
        continue
    m = re.match(r"^## Appendix ([A-D])", line)
    if m:
        appendix_headers[m.group(1)] = i


def resolve_section_ref(ref_num):
    if ref_num in subsection_headers:
        return True, f"subsection_headers[{ref_num}]"
    parts = ref_num.split(".")
    if parts[0] in section_headers:
        return True, f"section_headers[{parts[0]}]"
    return False, None


def resolve_appendix_ref(let):
    return let in appendix_headers


def check_refs_in_text(text, label):
    lines = text.split("\n")
    for i, line in enumerate(lines, 1):
        for m in re.finditer(r"§(\d+)\.(\d+)", line):
            ref = f"{m.group(1)}.{m.group(2)}"
            ok, _ = resolve_section_ref(ref)
            if not ok:
                errors.append(
                    f"A {label}:{i} — §{ref} has no matching section/subsection header"
                )
        for m in re.finditer(r"(?:^|\s|[(\[]|[→>])§(\d+)(?:[.\s),;:]|$)", line):
            ref = m.group(1)
            if ref in subsection_headers or ref in section_headers:
                continue
            candidate = f"{ref}.0"
            ok, _ = resolve_section_ref(candidate)
            if not ok:
                errors.append(f"A {label}:{i} — §{ref} has no matching section header")
        for m in re.finditer(r"§([A-D])(?:\s|[),;:]|$)", line):
            ref = m.group(1)
            if not resolve_appendix_ref(ref):
                errors.append(f"A {label}:{i} — §{ref} has no matching appendix header")


check_refs_in_text(spec_text, "cdp-stablecoin-spec-v2.md")
check_refs_in_text(overview_text, "cdp-stablecoin-overview.md")
check_refs_in_text(readme_text, "README.md")

# ===== CHECK B: Open-item pointers (Appendix A <-> body) =====

appendix_a_rows = {}
in_appendix_a = False
for i, line in enumerate(spec_lines, 1):
    if "## Appendix A" in line:
        in_appendix_a = True
        continue
    if in_appendix_a and re.match(r"^## Appendix [B-Z]", line):
        in_appendix_a = False
        continue
    if in_appendix_a:
        m = re.match(r"^\|\s*(\d+)\s+\|", line)
        if m:
            row_num = int(m.group(1))
            status_m = re.search(r"\|\s*(OPEN|TBD|RESOLVED|DEFERRED)\s+\|", line)
            status = status_m.group(1) if status_m else "UNKNOWN"
            appendix_a_rows[row_num] = {"line": i, "status": status}

body_pointers = {}  # row_num -> count
for i, line in enumerate(spec_lines, 1):
    for m in re.finditer(r"App A #(\d+)", line):
        num = int(m.group(1))
        body_pointers[num] = body_pointers.get(num, 0) + 1

for num in body_pointers:
    if num not in appendix_a_rows:
        errors.append(
            f"B cdp-stablecoin-spec-v2.md:{find_line(spec_text, f'App A #{num}')} — App A #{num} references non-existent Appendix A row"
        )

for num, info in appendix_a_rows.items():
    if info["status"] in ("OPEN", "TBD"):
        count = body_pointers.get(num, 0)
        if count == 0:
            st = info["status"]
            warnings.append(
                f"B cdp-stablecoin-spec-v2.md (Appendix A row {num}) — Row #{num} status={st} but has no inline pointers from body"
            )

# ===== CHECK C: TOC <-> headers =====

in_toc = False
for i, line in enumerate(spec_lines, 1):
    stripped = line.rstrip()
    if "## Table of Contents" in stripped:
        in_toc = True
        continue
    if not in_toc:
        continue
    if stripped == "" or stripped.startswith("##"):
        continue
    if not stripped.startswith("- ") and not stripped.startswith("  - "):
        continue
    m = re.search(r"§(\d+)(?:\.(\d+))?", stripped)
    if m:
        if m.group(2):
            ref = f"{m.group(1)}.{m.group(2)}"
            if ref not in subsection_headers and ref not in section_headers:
                warnings.append(
                    f"C cdp-stablecoin-spec-v2.md:{i} — TOC entry §{ref} has no matching header"
                )
        else:
            ref = m.group(1)
            if ref not in section_headers:
                warnings.append(
                    f"C cdp-stablecoin-spec-v2.md:{i} — TOC entry §{ref} has no matching header"
                )
    m = re.search(r"(\d+)\.(\d+)\s", stripped)
    if m and "§" not in stripped:
        ref = f"{m.group(1)}.{m.group(2)}"
        if ref not in subsection_headers:
            warnings.append(
                f"C cdp-stablecoin-spec-v2.md:{i} — TOC entry {ref} has no matching header"
            )
    am = re.search(r"Appendix ([A-D])", stripped)
    if am:
        let = am.group(1)
        if let not in appendix_headers:
            warnings.append(
                f"C cdp-stablecoin-spec-v2.md:{i} — TOC entry Appendix {let} has no matching header"
            )

# ===== CHECK D: Glossary coverage (both directions) =====

symbols_to_check = [
    "D_G",
    "D_non-PSM",
    "C_psm",
    "C_red",
    "C_sp",
    "K_red",
    "K_sp",
    "S_ratio",
    "RHS",
    "LW",
    "W_Total",
    "I_G",
    "R_psm",
    "P_INF",
    "Q_psm",
    "S_psm",
    "D_psm",
    "D_sp",
    "D_red",
]

glossary_symbol_rows = []
for i, line in enumerate(glossary_lines, 1):
    m = re.match(r"^\|\s*`([^`]+)`\s+\|", line)
    if m:
        glossary_symbol_rows.append((i, m.group(1)))

glossary_symbols_set = set()
for _, sym in glossary_symbol_rows:
    glossary_symbols_set.add(sym)

# Used-but-undef: symbol appears in spec-v2/overview but no glossary Symbol row
for sym in symbols_to_check:
    in_spec_or_overview = (
        re.search(re.escape(sym), spec_text) is not None
        or re.search(re.escape(sym), overview_text) is not None
    )
    if in_spec_or_overview and sym not in glossary_symbols_set:
        errors.append(f"D {sym} — used in spec/overview but has no glossary Symbol row")

# Dead term: glossary row whose symbol/text appears nowhere in spec-v2 or overview
for line_num, sym in glossary_symbol_rows:
    appears = (
        re.search(re.escape(sym), spec_text) is not None
        or re.search(re.escape(sym), overview_text) is not None
    )
    if not appears:
        term_match = re.search(
            r"\|\s*`[^`]+`\s+\|\s*([^|]+)\s+\|", glossary_lines[line_num - 1]
        )
        term = term_match.group(1).strip() if term_match else "(unknown)"
        warnings.append(
            f"D cdp-stablecoin-glossary.md:{line_num} — symbol `{sym}` ({term}) appears nowhere in spec or overview (dead term)"
        )

# ===== CHECK E: Value-sentinel consistency =====

sentinels = [
    (r"0\.80", "circuit breaker threshold 0.80"),
    (r"\$0\.995|1\.005", "corridor $0.995/$1.005"),
    (r"90%", "LTV ceiling 90%"),
    (r"0\.3%", "entry/exit fee 0.3%"),
    (r"8%", "liquidation discount 8%"),
    (r"\+1\.50%|1\.50%", "automation premium 1.50%"),
    (r"~20%|20%", "K_red ~20%"),
    (r"~25%|25%", "K_sp ~25%"),
]

for pattern, description in sentinels:
    if not re.search(pattern, spec_text):
        errors.append(
            f"E cdp-stablecoin-spec-v2.md — sentinel not found: {description} ({pattern})"
        )

# Cross-check config.json
try:
    with open(config_path) as f:
        config = json.load(f)
except (FileNotFoundError, json.JSONDecodeError) as e:
    errors.append(f"E config.json — cannot read or parse: {e}")
    config = {}

pc = config.get("protocol_constants", {})
params = config.get("parameters", {})

# circuit-breaker threshold
cb_config = pc.get("circuit_breaker_w_total_threshold")
if cb_config is not None and re.search(r"0\.80", spec_text) is None:
    errors.append(
        f"E config.json protocol_constants.circuit_breaker_w_total_threshold={cb_config} but not found in spec"
    )

# alpha exponents
alpha_sp = pc.get("alpha_sp")
alpha_lin = pc.get("alpha_linear")
if alpha_sp is not None and "α = 2" not in spec_text and "α=2" not in spec_text:
    errors.append(
        f"E config.json protocol_constants.alpha_sp={alpha_sp} but spec says α=2 for Stability Pool"
    )

# k_sp range
k_sp_vals = params.get("k_sp", [])
if k_sp_vals and 0.25 in k_sp_vals and re.search(r"~25%|25%", spec_text) is None:
    errors.append("E k_sp range includes 0.25 but spec does not mention ~25%")

# k_red range
k_red_vals = params.get("k_red", [])
if k_red_vals and 0.20 in k_red_vals and re.search(r"~20%|20%", spec_text) is None:
    errors.append("E k_red range includes 0.20 but spec does not mention ~20%")

# ===== CHECK F: README refs =====

for i, line in enumerate(readme_lines, 1):
    for m in re.finditer(r"§(\d+)\.(\d+)", line):
        ref = f"{m.group(1)}.{m.group(2)}"
        ok, _ = resolve_section_ref(ref)
        if not ok:
            errors.append(
                f"F README.md:{i} — §{ref} has no matching section/subsection header"
            )
    for m in re.finditer(r"Appendix ([A-D])", line):
        let = m.group(1)
        if let not in appendix_headers:
            errors.append(
                f"F README.md:{i} — Appendix {let} has no matching appendix header"
            )

# ===== SUMMARY =====

print(f"\nSUMMARY: {len(errors)} error(s), {len(warnings)} warning(s)\n")

for e in errors:
    print(f"  ERROR  {e}")
for w in warnings:
    print(f"  WARNING  {w}")

print()

sys.exit(1 if errors else 0)
