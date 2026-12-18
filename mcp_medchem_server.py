"""Hardened FastMCP server: validation gate, drug-likeness, PAINS/BRENK alerts, Tanimoto."""

from __future__ import annotations

import json
import re
from fastmcp import FastMCP
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import Crippen, Descriptors, QED, rdFingerprintGenerator, rdMolDescriptors
from rdkit.Chem.FilterCatalog import FilterCatalog, FilterCatalogParams

# Подавляем логи RDKit, чтобы не мешать протоколу MCP поверх stdio
RDLogger.DisableLog("rdApp.*")

MAX_SMILES_LEN = 300
MAX_HEAVY_ATOMS = 150
MAX_ALERTS_RETURNED = 10


def _build_catalog(catalog_enum):
    params = FilterCatalogParams()
    params.AddCatalog(catalog_enum)
    return FilterCatalog(params)


PAINS_CATALOG = _build_catalog(FilterCatalogParams.FilterCatalogs.PAINS)
BRENK_CATALOG = _build_catalog(FilterCatalogParams.FilterCatalogs.BRENK)
MORGAN_GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)

mcp = FastMCP("medchem-triage")


def _safe_parse(smiles: str):
    """Строгая проверка SMILES: длина, управляющие символы, синтаксис, число тяжёлых атомов."""
    if not isinstance(smiles, str):
        return None, "smiles_must_be_string"
    s = smiles.strip()
    if not s:
        return None, "empty_smiles"
    if len(s) > MAX_SMILES_LEN:
        return None, f"smiles_too_long (len={len(s)}, max={MAX_SMILES_LEN})"
    if re.search(r"[\x00-\x1f\x7f]", s):
        return None, "control_characters_forbidden"
    mol = Chem.MolFromSmiles(s)
    if mol is None:
        return None, "invalid_smiles_syntax_or_valence"
    heavy = mol.GetNumHeavyAtoms()
    if heavy > MAX_HEAVY_ATOMS:
        return None, f"too_many_heavy_atoms ({heavy} > {MAX_HEAVY_ATOMS})"
    return mol, None


@mcp.tool
def validate_and_canonicalize(smiles: str) -> str:
    """Safety gate: validate SMILES limits/syntax and return canonical SMILES, formula, heavy_atoms."""
    mol, err = _safe_parse(smiles)
    if err:
        return json.dumps({"ok": False, "error": err}, ensure_ascii=False)
    canon = Chem.MolToSmiles(mol, canonical=True, isomericSmiles=True)
    return json.dumps({
        "ok": True,
        "canonical_smiles": canon,
        "formula": rdMolDescriptors.CalcMolFormula(mol),
        "heavy_atoms": int(mol.GetNumHeavyAtoms()),
        "num_fragments": len(Chem.GetMolFrags(mol)),
    }, ensure_ascii=False)


@mcp.tool
def compute_drug_likeness(smiles: str) -> str:
    """Compute RDKit physicochemical descriptors, Lipinski Ro5 violations, Veber pass, and QED."""
    mol, err = _safe_parse(smiles)
    if err:
        return json.dumps({"ok": False, "error": err}, ensure_ascii=False)
    mw = float(Descriptors.MolWt(mol))
    clogp = float(Crippen.MolLogP(mol))
    hbd = int(rdMolDescriptors.CalcNumLipinskiHBD(mol))
    hba = int(rdMolDescriptors.CalcNumLipinskiHBA(mol))
    tpsa = float(rdMolDescriptors.CalcTPSA(mol))
    rot_bonds = int(rdMolDescriptors.CalcNumRotatableBonds(mol))
    qed = float(QED.qed(mol))

    violations = []
    if mw > 500.0:
        violations.append("MW>500")
    if clogp > 5.0:
        violations.append("cLogP>5")
    if hbd > 5:
        violations.append("HBD>5")
    if hba > 10:
        violations.append("HBA>10")

    veber_pass = (rot_bonds <= 10) and (tpsa <= 140.0)
    return json.dumps({
        "ok": True,
        "mw": round(mw, 2),
        "clogp": round(clogp, 2),
        "hbd": hbd,
        "hba": hba,
        "tpsa": round(tpsa, 2),
        "rot_bonds": rot_bonds,
        "qed": round(qed, 3),
        "lipinski_violations": len(violations),
        "lipinski_details": violations,
        "veber_pass": veber_pass,
    }, ensure_ascii=False)


@mcp.tool
def screen_structural_alerts(smiles: str) -> str:
    """Screen molecule against RDKit PAINS and BRENK structural alert catalogs."""
    mol, err = _safe_parse(smiles)
    if err:
        return json.dumps({"ok": False, "error": err}, ensure_ascii=False)
    pains_matches = [m.GetDescription() for m in PAINS_CATALOG.GetMatches(mol)]
    brenk_matches = [m.GetDescription() for m in BRENK_CATALOG.GetMatches(mol)]
    return json.dumps({
        "ok": True,
        "pains_count": len(pains_matches),
        "pains_alerts": pains_matches[:MAX_ALERTS_RETURNED],
        "brenk_count": len(brenk_matches),
        "brenk_alerts": brenk_matches[:MAX_ALERTS_RETURNED],
    }, ensure_ascii=False)


@mcp.tool
def tanimoto_similarity(smiles_a: str, smiles_b: str) -> str:
    """Compute Morgan (radius=2, 2048-bit) Tanimoto similarity between two SMILES strings."""
    mol_a, err_a = _safe_parse(smiles_a)
    if err_a:
        return json.dumps({"ok": False, "error": f"smiles_a:{err_a}"}, ensure_ascii=False)
    mol_b, err_b = _safe_parse(smiles_b)
    if err_b:
        return json.dumps({"ok": False, "error": f"smiles_b:{err_b}"}, ensure_ascii=False)
    fp_a = MORGAN_GEN.GetFingerprint(mol_a)
    fp_b = MORGAN_GEN.GetFingerprint(mol_b)
    sim = float(DataStructs.TanimotoSimilarity(fp_a, fp_b))
    return json.dumps({"ok": True, "tanimoto": round(sim, 4)}, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
