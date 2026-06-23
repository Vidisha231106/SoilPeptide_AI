"""
InterPro biological context lookup.
Uses EBI InterProScan to run real sequence scanning.
"""
from __future__ import annotations

import asyncio
import os
from typing import Optional

import httpx
IPRSCAN_BASE_URL = "https://www.ebi.ac.uk/Tools/services/rest/iprscan5"
IPRSCAN_RUN_URL = f"{IPRSCAN_BASE_URL}/run"
IPRSCAN_STATUS_URL = f"{IPRSCAN_BASE_URL}/status/{{job_id}}"
IPRSCAN_RESULT_URL = f"{IPRSCAN_BASE_URL}/result/{{job_id}}/json"
EBI_TIMEOUT_SECONDS = float(os.getenv("INTERPROSCAN_HTTP_TIMEOUT", "30"))
IPRSCAN_POLL_SECONDS = float(os.getenv("INTERPROSCAN_POLL_SECONDS", "1.0"))
IPRSCAN_JOB_TIMEOUT_SECONDS = float(os.getenv("INTERPROSCAN_JOB_TIMEOUT", "120"))


async def lookup_sequence(sequence: str) -> Optional[dict]:
    """
    Scan a full protein sequence with InterProScan.
    Returns a biological context dict or None if no match.
    """
    if not sequence:
        return None

    try:
        data = await _run_interproscan(sequence)
    except Exception:
        return None

    if not data:
        return None

    hit = _extract_primary_hit(data)
    if not hit:
        return None

    return _build_context(hit)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_list(name: str) -> list[str] | None:
    raw = os.getenv(name)
    if not raw:
        return None
    items = [item.strip() for item in raw.split(",") if item.strip()]
    return items or None


async def _run_interproscan(sequence: str) -> Optional[dict]:
    data = {
        "sequence": sequence,
        "stype": "p",
        "goterms": str(_env_bool("INTERPROSCAN_GOTERMS", True)).lower(),
        "pathways": str(_env_bool("INTERPROSCAN_PATHWAYS", True)).lower(),
    }

    appl = _env_list("INTERPROSCAN_APPL")
    if appl:
        data["appl"] = ",".join(appl)

    email = os.getenv("INTERPROSCAN_EMAIL")
    if email:
        data["email"] = email

    async with httpx.AsyncClient(timeout=EBI_TIMEOUT_SECONDS) as client:
        submit = await client.post(IPRSCAN_RUN_URL, data=data)
        if submit.status_code != 200:
            return None

        job_id = submit.text.strip()
        if not job_id:
            return None

        finished = await _wait_for_job(client, job_id)
        if not finished:
            return None

        result = await client.get(
            IPRSCAN_RESULT_URL.format(job_id=job_id),
            headers={"Accept": "application/json"},
        )
        if result.status_code != 200:
            return None
        return result.json()


async def _wait_for_job(client: httpx.AsyncClient, job_id: str) -> bool:
    deadline = asyncio.get_event_loop().time() + IPRSCAN_JOB_TIMEOUT_SECONDS
    while asyncio.get_event_loop().time() < deadline:
        status = await client.get(IPRSCAN_STATUS_URL.format(job_id=job_id))
        if status.status_code != 200:
            return False
        state = status.text.strip().upper()
        if state == "FINISHED":
            return True
        if state in {"ERROR", "FAILURE", "FAILED", "NOT_FOUND"}:
            return False
        await asyncio.sleep(IPRSCAN_POLL_SECONDS)
    return False


def _extract_primary_hit(data: dict) -> Optional[dict]:
    results = data.get("results") or []
    for result in results:
        matches = result.get("matches") or []
        for match in matches:
            entry = match.get("entry") or {}
            signature = match.get("signature") or {}
            family_name = entry.get("name") or signature.get("name") or ""
            accession = entry.get("accession") or signature.get("accession") or ""

            library = ""
            lib_release = signature.get("signatureLibraryRelease") or signature.get(
                "signature_library_release"
            )
            if isinstance(lib_release, dict):
                library = lib_release.get("library") or lib_release.get("library_name") or ""

            go_terms = entry.get("goXrefs") or entry.get("go_terms") or match.get("go_terms") or []
            bio_role = _extract_go_function(go_terms)

            if family_name or accession:
                return {
                    "family_name": family_name or "InterProScan match",
                    "accession": accession or "—",
                    "biological_role": bio_role,
                    "library": library,
                }
    return None


def _extract_go_function(go_terms: list[dict]) -> str:
    for go in go_terms:
        category = go.get("category")
        if isinstance(category, dict):
            category = category.get("code") or category.get("name")
        category_text = str(category).upper()
        if category_text in {"F", "MF", "MOLECULAR_FUNCTION"}:
            return go.get("name") or go.get("term") or "Unknown"
    return "Unknown"


def _build_context(hit: dict) -> dict:
    family_name = hit.get("family_name", "InterProScan match")
    accession = hit.get("accession", "—")
    bio_role = hit.get("biological_role", "Unknown")
    library = hit.get("library", "")

    if accession and accession != "—":
        if accession.startswith("IPR"):
            url = f"https://www.ebi.ac.uk/interpro/entry/InterPro/{accession}/"
        else:
            url = f"https://www.ebi.ac.uk/interpro/search/text/{accession}/"
    else:
        url = "https://www.ebi.ac.uk/interpro/"

    source = f"{library} / InterProScan" if library else "InterProScan"
    carbon_connection = (
        f"{source} matched {family_name} ({accession}). "
        f"Reported function: {bio_role}."
    )

    return {
        "family_name": family_name,
        "accession": accession,
        "biological_role": bio_role,
        "carbon_connection": carbon_connection,
        "interpro_url": url,
    }
