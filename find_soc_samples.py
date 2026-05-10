#!/usr/bin/env python3
"""
Find soil metagenomics samples with SOC (Soil Organic Carbon) metadata.

This script:
1. Queries MGnify API for soil samples with carbon-related metadata
2. Identifies samples with quantified SOC/TOC values
3. Finds MGnify Pipeline 5.0 analyses for those samples
4. Returns download URLs for protein FASTA files (.faa)
"""

import requests
import json
import sys
from typing import List, Dict, Optional

BASE_URL = "https://www.ebi.ac.uk/metagenomics/api/v1"
SEARCH_TERMS = ["carbon", "soc", "toc", "organic", "soil carbon"]
PIPELINE_VERSION = "5.0"

def query_soil_samples(pages=50, verbose=False) -> Dict:
    """
    Query MGnify for soil samples and scan metadata for carbon fields.
    Returns dict of {study_id: [samples_with_carbon_metadata]}
    """
    url = f"{BASE_URL}/biomes/root:Environmental:Terrestrial:Soil/samples?page_size=100"
    
    results = {
        "total_samples": 0,
        "total_studies": set(),
        "studies_with_carbon_metadata": {},
        "metadata_keys_found": set(),
    }
    
    current_page = 0
    
    try:
        while current_page < pages and url:
            if verbose:
                print(f"[Page {current_page + 1}] Fetching: {url}")
            
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            samples = data.get("data", [])
            results["total_samples"] += len(samples)
            
            for sample in samples:
                sample_id = sample.get("id", "UNKNOWN")
                sample_attrs = sample.get("attributes", {})
                metadata = sample_attrs.get("sample-metadata", [])
                
                # Extract study IDs
                study_ids = []
                if "studies" in sample.get("relationships", {}):
                    for study_rel in sample["relationships"]["studies"].get("data", []):
                        study_ids.append(study_rel["id"])
                
                results["total_studies"].update(study_ids)
                
                # Check for carbon-related metadata
                carbon_fields = []
                for item in metadata:
                    key = item.get("key", "").lower()
                    value = item.get("value", "")
                    
                    if any(term in key for term in SEARCH_TERMS):
                        carbon_fields.append({
                            "key": item.get("key", ""),
                            "value": value,
                            "unit": item.get("unit", "")
                        })
                        results["metadata_keys_found"].add(item.get("key", ""))
                
                # If this sample has carbon metadata, store it
                if carbon_fields:
                    for study_id in study_ids:
                        if study_id not in results["studies_with_carbon_metadata"]:
                            results["studies_with_carbon_metadata"][study_id] = []
                        
                        results["studies_with_carbon_metadata"][study_id].append({
                            "sample_id": sample_id,
                            "biosample": sample_attrs.get("biosample", ""),
                            "carbon_metadata": carbon_fields,
                            "location": {
                                "lat": sample_attrs.get("latitude"),
                                "lon": sample_attrs.get("longitude")
                            }
                        })
                        
                        if verbose:
                            print(f"  ✓ Found carbon metadata in {sample_id} (Study: {study_id})")
                            for cf in carbon_fields:
                                print(f"    - {cf['key']}: {cf['value']} {cf.get('unit', '')}")
            
            # Get next page
            url = data.get("links", {}).get("next")
            current_page += 1
            
    except Exception as e:
        print(f"Error during query: {e}", file=sys.stderr)
    
    return results

def get_sample_downloads(sample_id: str, verbose=False) -> List[Dict]:
    """
    For a given sample ID, find all Pipeline 5.0 protein FASTA download links.
    """
    downloads = []
    
    try:
        # Get sample details
        sample_url = f"{BASE_URL}/samples/{sample_id}"
        sample_resp = requests.get(sample_url, timeout=30)
        sample_resp.raise_for_status()
        sample_data = sample_resp.json()
        
        # Find runs
        runs_url = sample_data["data"]["relationships"].get("runs", {}).get("links", {}).get("related")
        if not runs_url:
            return downloads
        
        runs_resp = requests.get(runs_url, timeout=30)
        runs_resp.raise_for_status()
        runs_data = runs_resp.json()
        
        for run in runs_data.get("data", []):
            run_id = run.get("id", "")
            
            # Find analyses for this run
            analyses_url = run["relationships"].get("analyses", {}).get("links", {}).get("related")
            if not analyses_url:
                continue
            
            analyses_resp = requests.get(analyses_url, timeout=30)
            analyses_resp.raise_for_status()
            analyses_data = analyses_resp.json()
            
            for analysis in analyses_data.get("data", []):
                analysis_id = analysis.get("id", "")
                
                # Check pipeline version
                pipeline_version = analysis.get("attributes", {}).get("pipeline-version", "")
                if PIPELINE_VERSION not in pipeline_version:
                    continue
                
                # Get downloads
                downloads_url = analysis["relationships"].get("downloads", {}).get("links", {}).get("related")
                if not downloads_url:
                    continue
                
                downloads_resp = requests.get(downloads_url, timeout=30)
                downloads_resp.raise_for_status()
                downloads_data = downloads_resp.json()
                
                for dl in downloads_data.get("data", []):
                    dl_attrs = dl.get("attributes", {})
                    alias = dl_attrs.get("alias", "")
                    
                    # Filter for protein FASTA
                    if any(x in alias.lower() for x in [".faa", "protein", "predicted cds"]):
                        downloads.append({
                            "run_id": run_id,
                            "analysis_id": analysis_id,
                            "pipeline_version": pipeline_version,
                            "file_alias": alias,
                            "download_url": dl["links"].get("self", ""),
                            "file_size": dl_attrs.get("file-size", ""),
                            "md5": dl_attrs.get("checksum", "")
                        })
                        
                        if verbose:
                            print(f"  ✓ Found {alias} ({dl_attrs.get('file-size', 'N/A')})")
    
    except Exception as e:
        if verbose:
            print(f"  Error fetching downloads for {sample_id}: {e}", file=sys.stderr)
    
    return downloads

def main():
    print("=" * 80)
    print("SEARCHING FOR SOIL SAMPLES WITH SOC METADATA")
    print("=" * 80)
    print()
    
    # Stage 1: Find samples with carbon metadata
    print("Stage 1: Scanning soil samples for carbon-related metadata...")
    print("(This may take a minute...)\n")
    
    results = query_soil_samples(pages=100, verbose=False)
    
    print(f"✓ Scanned {results['total_samples']} samples across {len(results['total_studies'])} studies")
    print(f"✓ Found {len(results['metadata_keys_found'])} unique carbon-related metadata fields")
    print(f"✓ Identified {len(results['studies_with_carbon_metadata'])} studies with carbon metadata\n")
    
    if results["metadata_keys_found"]:
        print("Metadata fields found containing 'carbon', 'soc', 'toc', etc.:")
        for key in sorted(results["metadata_keys_found"]):
            print(f"  - {key}")
    print()
    
    # Stage 2: For each study, get download links
    if results["studies_with_carbon_metadata"]:
        print("=" * 80)
        print("Stage 2: Fetching download links for samples with carbon metadata")
        print("=" * 80)
        print()
        
        output_samples = []
        
        for study_id, samples in results["studies_with_carbon_metadata"].items():
            print(f"\nStudy: {study_id}")
            print(f"  Samples with carbon metadata: {len(samples)}")
            
            for sample in samples[:3]:  # Limit to first 3 per study for speed
                sample_id = sample["sample_id"]
                print(f"\n  Sample: {sample_id}")
                print(f"    Biosample: {sample['biosample']}")
                print(f"    Carbon metadata:")
                for cf in sample["carbon_metadata"]:
                    print(f"      - {cf['key']}: {cf['value']} {cf['unit']}")
                
                # Get downloads
                downloads = get_sample_downloads(sample_id, verbose=True)
                
                if downloads:
                    for dl in downloads:
                        print(f"      ✓ Download available: {dl['file_alias']}")
                        output_samples.append({
                            "study_id": study_id,
                            "sample_id": sample_id,
                            "biosample": sample["biosample"],
                            "carbon_data": sample["carbon_metadata"],
                            "download_info": dl
                        })
                else:
                    print(f"      ✗ No Pipeline {PIPELINE_VERSION} protein FASTA available")
        
        # Stage 3: Save results
        if output_samples:
            print("\n" + "=" * 80)
            print(f"FOUND {len(output_samples)} CANDIDATE SAMPLES FOR DOWNLOAD")
            print("=" * 80)
            print()
            
            output_file = "soc_samples_found.json"
            with open(output_file, "w") as f:
                json.dump(output_samples, f, indent=2)
            print(f"✓ Saved to: {output_file}\n")
            
            # Print summary table
            print("\nCandidate samples:")
            print(f"{'Study':<15} {'Sample':<15} {'SOC/TOC Value':<20} {'Download':<50}")
            print("-" * 100)
            for item in output_samples[:10]:
                soc_val = ", ".join([f"{c['value']}{c['unit']}" for c in item['carbon_data']])
                print(f"{item['study_id']:<15} {item['sample_id']:<15} {soc_val:<20} {item['download_info']['file_alias']:<50}")
    else:
        print("No samples with carbon metadata found in the first pages scanned.")
        print("Try running with more pages or check different biome definitions.")

if __name__ == "__main__":
    main()
