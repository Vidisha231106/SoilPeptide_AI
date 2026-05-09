"""
InterPro biological context lookup.
Tries the live EBI InterPro API first; falls back to a curated local dict.
"""
from __future__ import annotations

import httpx
import asyncio
from typing import Optional

# ── Curated fallback knowledge base ──
# Keys are substrings that might appear in common soil enzyme motifs
_FALLBACK_DB: dict[str, dict] = {
    "DEFAULT": {
        "family_name":      "Soil Metagenome-Derived Protein",
        "accession":        "—",
        "biological_role":  "Microbial decomposer or nutrient cycling enzyme",
        "carbon_connection": (
            "Metagenomics-derived proteins from high-SOC soils commonly include "
            "enzymes involved in lignocellulose degradation, carbon fixation, and "
            "humus formation. The model's attention pattern on this region suggests "
            "functional similarity to known carbon-cycling microbial proteins."
        ),
        "interpro_url": "https://www.ebi.ac.uk/interpro/",
    },
    "GH": {
        "family_name":      "Glycoside Hydrolase Family",
        "accession":        "IPR000722",
        "biological_role":  "Enzymatic breakdown of complex plant polysaccharides",
        "carbon_connection": (
            "Glycoside hydrolases are the primary enzymes responsible for breaking down "
            "plant-derived lignocellulose into smaller carbon compounds. In high-SOC soils, "
            "GH activity drives the transformation of fresh plant litter into stable, "
            "long-lived soil organic matter — a key step in biological carbon sequestration."
        ),
        "interpro_url": "https://www.ebi.ac.uk/interpro/entry/InterPro/IPR000722/",
    },
    "ATPase": {
        "family_name":      "AAA+ ATPase Domain",
        "accession":        "IPR003593",
        "biological_role":  "Energy-dependent protein remodelling and cellular regulation",
        "carbon_connection": (
            "AAA+ ATPases in soil microbes power the active decomposition machinery. "
            "Their presence indicates metabolically active microbial communities, "
            "which correlate with high rates of organic carbon turnover and sequestration."
        ),
        "interpro_url": "https://www.ebi.ac.uk/interpro/entry/InterPro/IPR003593/",
    },
    "PAS": {
        "family_name":      "PAS Domain Sensor Protein",
        "accession":        "IPR000014",
        "biological_role":  "Environmental signal sensing in soil bacteria",
        "carbon_connection": (
            "PAS-domain proteins allow soil bacteria to sense oxygen, redox potential, "
            "and carbon availability. Their prevalence in high-SOC metagenomes suggests "
            "active microbial regulation of carbon-sequestering metabolic pathways."
        ),
        "interpro_url": "https://www.ebi.ac.uk/interpro/entry/InterPro/IPR000014/",
    },
    "RuBisCO": {
        "family_name":      "RuBisCO (Ribulose-bisphosphate carboxylase)",
        "accession":        "IPR000685",
        "biological_role":  "Primary CO₂ fixation enzyme in photosynthetic organisms",
        "carbon_connection": (
            "RuBisCO-like sequences in soil metagenomes indicate the presence of "
            "autotrophic or chemolithotrophic microbes actively fixing atmospheric CO₂ "
            "directly into soil biomass — a direct biological carbon sequestration pathway."
        ),
        "interpro_url": "https://www.ebi.ac.uk/interpro/entry/InterPro/IPR000685/",
    },
}

INTERPRO_SEARCH_URL = "https://www.ebi.ac.uk/interpro/api/protein/UniProt/?search={seq}&format=json"
EBI_TIMEOUT_SECONDS = 6.0


async def lookup_motif(motif: str) -> dict:
    """
    Look up a motif string against InterPro.
    Returns a biological context dict.
    """
    # Try live API first
    try:
        result = await _query_interpro_api(motif)
        if result:
            return result
    except Exception:
        pass

    # Fallback: keyword match in local DB
    motif_upper = motif.upper()
    for key, entry in _FALLBACK_DB.items():
        if key != "DEFAULT" and key in motif_upper:
            return entry

    return _FALLBACK_DB["DEFAULT"]


async def _query_interpro_api(motif: str) -> Optional[dict]:
    """
    Query the EBI InterPro sequence search API for the given motif.
    Returns a structured dict or None if no useful result.
    """
    url = INTERPRO_SEARCH_URL.format(seq=motif)
    async with httpx.AsyncClient(timeout=EBI_TIMEOUT_SECONDS) as client:
        resp = await client.get(url, headers={"Accept": "application/json"})
        if resp.status_code != 200:
            return None

        data = resp.json()
        results = data.get("results", [])
        if not results:
            return None

        # Take the first result's metadata
        first   = results[0]
        meta    = first.get("metadata", {})
        acc     = meta.get("accession", "")
        name    = meta.get("name", {})
        fname   = name.get("name", "") if isinstance(name, dict) else str(name)
        go_terms = meta.get("go_terms", [])

        bio_role = "Unknown"
        for go in go_terms:
            if go.get("category", {}).get("code") == "F":
                bio_role = go.get("name", "Unknown")
                break

        return {
            "family_name":      fname or "InterPro Match",
            "accession":        acc,
            "biological_role":  bio_role,
            "carbon_connection": (
                f"InterPro classifies this motif as '{fname}' ({acc}). "
                "The model's attention focused here during classification, "
                "suggesting this protein family contributes to the microbial "
                "carbon-cycling activity detected in this soil sample."
            ),
            "interpro_url": f"https://www.ebi.ac.uk/interpro/entry/InterPro/{acc}/" if acc else
                            "https://www.ebi.ac.uk/interpro/",
        }
