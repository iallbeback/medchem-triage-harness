---
name: smiles-to-inchikey
description: Convert a single SMILES string into InChI and InChIKey using the inchi MCP server tools in order.
---

# SMILES -> InChIKey Protocol

Never invent InChI or InChIKey from memory. Always use MCP tools.

## Required Tool Order
1. Call `validate_and_canonicalize(smiles)` first to verify the SMILES is safe and valid.
2. Call `smiles_to_inchi(canonical_smiles)`.
3. Call `inchi_to_inchikey(inchi)` using the exact InChI string returned in step 2.

## Output Format
Return ONLY one valid JSON object (no markdown fences):
{
  "canonical_smiles": "... or null",
  "inchi": "... or null",
  "inchikey": "... or null"
}
