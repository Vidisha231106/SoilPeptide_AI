import requests

def query_mgnify():
    base_url = "https://www.ebi.ac.uk/metagenomics/api/latest/biomes/root:Environmental:Terrestrial:Soil/samples?experiment_type=metagenomic&page_size=100"
    pages_to_fetch = 10
    search_terms = ["carbon", "toc", "organic", "soc"]
    
    found_keys = set()
    sample_count = 0
    
    current_url = base_url
    try:
        for i in range(pages_to_fetch):
            if not current_url:
                break
                
            response = requests.get(current_url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            samples = data.get("data", [])
            sample_count += len(samples)
            
            for sample in samples:
                metadata = sample.get("attributes", {}).get("sample-metadata", [])
                for item in metadata:
                    key = item.get("key", "")
                    if any(term in key.lower() for term in search_terms):
                        found_keys.add(key)
            
            if len(found_keys) > 0 and i >= 2: # Keep going if we need samples but stop after 3 pages if we have something or 10 if we don't
                break
                
            current_url = data.get("links", {}).get("next")
            
        print(f"Total samples processed: {sample_count}")
        print(f"Total matching metadata keys found: {len(found_keys)}")
        if found_keys:
            print("Examples of matching keys:")
            for key in sorted(list(found_keys))[:10]:
                print(f"- {key}")
        else:
            print("No matching keys found in the first 1000 samples.")
                
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == '__main__':
    query_mgnify()
