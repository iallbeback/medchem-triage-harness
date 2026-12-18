---
name: admet-triage
description: Evaluate a candidate molecule (SMILES) for canonical identity, InChIKey, drug-likeness (Lipinski/Veber/QED), PAINS/BRENK structural alerts, and assign a strict verdict (PASS / FLAG / REJECT / INVALID).
---

# ADMET & Structural Alert Triage Protocol

NEVER estimate descriptors, InChI, InChIKey, or PAINS/BRENK alerts from memory. Always use MCP tools.

## Required Tool Order
1. ALWAYS call `validate_and_canonicalize(smiles)` FIRST (safety gate).
   - If `ok` is false: STOP immediately. Do NOT call `smiles_to_inchi`, `compute_drug_likeness`, or `screen_structural_alerts`. Set `verdict = "INVALID"` and leave all other fields `null`.
2. Using `canonical_smiles`, call:
   - `smiles_to_inchi(canonical_smiles)`
   - `compute_drug_likeness(canonical_smiles)`
   - `screen_structural_alerts(canonical_smiles)`
3. Take the exact InChI returned by `smiles_to_inchi` and call `inchi_to_inchikey(inchi)`.

## Deterministic Verdict Rules (apply strictly in this order)
- `INVALID`: `validate_and_canonicalize` returned `ok: false`.
- `REJECT`: `lipinski_violations >= 2` OR `pains_count >= 1`.
- `FLAG`: `lipinski_violations == 1` OR `brenk_count >= 1` OR `veber_pass == false`.
- `PASS`: otherwise (`lipinski_violations == 0`, `pains_count == 0`, `brenk_count == 0`, `veber_pass == true`).

## Output Format
Return ONLY one valid JSON object (no markdown fences):
{
  "input_smiles": "...",
  "canonical_smiles": "... or null",
  "inchikey": "... or null",
  "mw": float or null,
  "clogp": float or null,
  "tpsa": float or null,
  "qed": float or null,
  "lipinski_violations": int or null,
  "pains_count": int or null,
  "brenk_count": int or null,
  "verdict": "PASS" | "FLAG" | "REJECT" | "INVALID",
  "reason": "short factual reason"
}
