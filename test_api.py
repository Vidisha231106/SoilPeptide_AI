import requests
base_url = 'https://www.ebi.ac.uk/metagenomics/api/v1'
r = requests.get(f'{base_url}/samples/SRS591973')
print(f'Status: {r.status_code}')
print(f'JSON: {r.json().get("data", {}).get("id")}')
