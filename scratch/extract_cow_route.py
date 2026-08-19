import json

filepath = 'top1 replay file/top2/94079899.json'
with open(filepath) as f:
    data = json.load(f)

teams = data.get('info', {}).get('TeamNames', ['P0', 'P1'])
t_seat = 0 if 'thomas' in teams[0].lower() or 'tschinkel' in teams[0].lower() else 1

steps = data.get('steps', [])

extracted_actions = []

for step_idx in range(len(steps)):
    agent_step = steps[step_idx][t_seat]
    action = agent_step.get('action', {}) or {}
    
    # We want to keep:
    # - farmer action
    # - hands actions
    # - market orders
    # Clean the action format to exactly match our _ACTIONS sequence
    clean_action = {
        'farmer': action.get('farmer', ['PASS']) or ['PASS'],
        'hands': action.get('hands', []) or [],
        'market': action.get('market', []) or []
    }
    
    extracted_actions.append(clean_action)

# Write to a JSON file
with open('scratch/cow_route_actions.json', 'w') as out:
    json.dump(extracted_actions, out)

print(f"Extracted {len(extracted_actions)} steps of the COW-HIGH route to scratch/cow_route_actions.json")
