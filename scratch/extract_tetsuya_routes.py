import json

def extract_route(filepath, output_path):
    with open(filepath) as f:
        data = json.load(f)
    teams = data.get('info', {}).get('TeamNames', ['P0', 'P1'])
    t_seat = 0 if 'tetsuya' in teams[0].lower() else 1
    steps = data.get('steps', [])
    extracted = []
    for T in range(len(steps)):
        act = steps[T][t_seat].get('action', {}) or {}
        clean_action = {
            'farmer': act.get('farmer', ['PASS']) or ['PASS'],
            'hands': act.get('hands', []) or [],
            'market': act.get('market', []) or []
        }
        extracted.append(clean_action)
    with open(output_path, 'w') as out:
        json.dump(extracted, out)
    print(f"Extracted {len(extracted)} steps to {output_path}")

extract_route('top1 replay file/new top 1/94545578.json', 'scratch/tetsuya_sheep_route.json')
extract_route('top1 replay file/new top 1/94439800.json', 'scratch/tetsuya_cow_route.json')
