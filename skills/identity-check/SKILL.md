---
name: identity-check
description: Verify canonical identity (InChI, InChIKey) of a query and reference molecule and compute their Morgan Tanimoto similarity.
---

# Molecular Identity & Similarity Protocol

Always compute identifiers and similarity strictly through MCP tools.

## Required Tool Order
1. Call `validate_and_canonicalize(query_smiles)` and `validate_and_canonicalize(reference_smiles)`.
2. For both valid canonical SMILES, call `smiles_to_inchi`, then `inchi_to_inchikey`.
3. Call `tanimoto_similarity(query_canonical, reference_canonical)`.

## Output Format
Return ONLY one valid JSON object (no markdown fences):
{
  "query_inchikey": "... or null",
  "reference_inchikey": "... or null",
  "tanimoto": float or null,
  "same_connectivity": true | false | null
}
