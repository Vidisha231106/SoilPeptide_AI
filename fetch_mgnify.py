import requests

def fetch_sample_data(sample_id):
    base_url = "https://www.ebi.ac.uk/metagenomics/api/v1"
    print(f"--- Processing {sample_id} ---")
    
    # Step 1: Get Sample
    sample_url = f"{base_url}/samples/{sample_id}"
    try:
        r = requests.get(sample_url)
        r.raise_for_status()
        sample_data = r.json()
    except Exception as e:
        print(f"Error fetching sample {sample_id}: {e}")
        return

    # Study IDs
    studies = [s['id'] for s in sample_data['data']['relationships'].get('studies', {}).get('data', [])]
    
    # Step 2: Traverse to analyses
    # Often via: samples -> runs -> analyses
    runs_url = sample_data['data']['relationships'].get('runs', {}).get('links', {}).get('related')
    analysis_accessions = []
    download_links = []

    if runs_url:
        runs_data = requests.get(runs_url).json()
        for run in runs_data.get('data', []):
            analyses_url = run['relationships'].get('analyses', {}).get('links', {}).get('related')
            if analyses_url:
                analyses_data = requests.get(analyses_url).json()
                for analysis in analyses_data.get('data', []):
                    acc = analysis['id']
                    analysis_accessions.append(acc)
                    
                    # Step 3: Downloads for each analysis
                    downloads_url = analysis['relationships'].get('downloads', {}).get('links', {}).get('related')
                    if downloads_url:
                        downloads_data = requests.get(downloads_url).json()
                        for dl in downloads_data.get('data', []):
                            attr = dl.get('attributes', {})
                            alias = attr.get('alias', '')
                            # Filter for protein/faa
                            if any(x in alias.lower() for x in ['protein', '.faa', 'predicted']):
                                download_links.append(f"{alias} | {dl['links'].get('self')}")

    # Print results
    print(f"ID: {sample_id}")
    print(f"Study IDs: {', '.join(studies)}")
    print(f"Analysis Accessions: {', '.join(analysis_accessions)}")
    print("Candidate Downloads:")
    for link in list(set(download_links)):
        print(f"  - {link}")
    print("\n")

samples = ["SRS591973", "SRS591969"]
for s in samples:
    fetch_sample_data(s)
