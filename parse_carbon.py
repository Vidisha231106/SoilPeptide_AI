import requests
import re

base_url = 'https://www.ebi.ac.uk/metagenomics/api/latest/biomes/root:Environmental:Terrestrial:Soil/samples?experiment_type=metagenomic&page_size=100'
next_url = base_url
pages_to_scan = 10
scanned_samples = 0
carbon_data = []

while next_url and pages_to_scan > 0:
    try:
        response = requests.get(next_url)
        if response.status_code != 200:
            break
        
        data = response.json()
        for sample in data.get('data', []):
            scanned_samples += 1
            accession = sample.get('id', 'N/A')
            attributes = sample.get('attributes', {})
            metadata = attributes.get('sample-metadata', [])
            
            # Use data instead of relationships for simpler access if possible, 
            # but relationships is standard in JSON:API
            rels = sample.get('relationships', {})
            study_data = rels.get('studies', {}).get('data', [])
            study_ids = [s.get('id', 'N/A') for s in study_data]
            
            for item in metadata:
                key = str(item.get('key', '')).lower()
                name = str(item.get('name', '')).lower()
                if 'total organic carbon' in key or 'total organic carbon' in name:
                    val_str = str(item.get('value', ''))
                    unit = item.get('unit', '')
                    match = re.search(r'[-+]?\d*\.\d+|\d+', val_str)
                    if match:
                        try:
                            val_num = float(match.group())
                            carbon_data.append({
                                'accession': accession,
                                'value': val_num,
                                'unit': unit,
                                'studies': study_ids
                            })
                            break
                        except ValueError:
                            continue
        
        next_url = data.get('links', {}).get('next')
        pages_to_scan -= 1
    except Exception as e:
        print(f'Error: {e}')
        break

carbon_data.sort(key=lambda x: x['value'])

print(f'Total samples scanned: {scanned_samples}')
print(f'Total with matched carbon metadata: {len(carbon_data)}')

if carbon_data:
    print('\nLowest 5:')
    for d in carbon_data[:5]:
        print(f"ID: {d['accession']}, Val: {d['value']}, Unit: {d['unit']}, Studies: {', '.join(d['studies'])}")
        
    print('\nHighest 5:')
    for d in reversed(carbon_data[-5:]):
        print(f"ID: {d['accession']}, Val: {d['value']}, Unit: {d['unit']}, Studies: {', '.join(d['studies'])}")

print('\nAPI key/auth needed: No')
