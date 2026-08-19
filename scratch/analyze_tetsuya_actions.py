import json

filepath = 'top1 replay file/new top 1/94458225.json'
with open(filepath) as f:
    data = json.load(f)

teams = data.get('info', {}).get('TeamNames', ['P0', 'P1'])
t_seat = 0 if 'tetsuya' in teams[0].lower() else 1

steps = data.get('steps', [])

# Print actions from step 230 to 250
for T in range(230, 255):
    act = steps[T][t_seat].get('action', {}) or {}
    k_market = act.get('market', []) or []
    k_farmer = act.get('farmer', []) or []
    k_hands = act.get('hands', []) or []
    
    # We print any non-PASS actions or any market orders
    non_pass_farmer = k_farmer if k_farmer != ['PASS'] else ''
    non_pass_hands = [ha for ha in k_hands if ha != ['PASS']]
    
    if k_market or non_pass_farmer or non_pass_hands:
        print(f"Step {T:03d} (Day {T//24} Hr {T%24}):")
        if k_market:
            print(f"  Market: {k_market}")
        if non_pass_farmer:
            print(f"  Farmer: {non_pass_farmer}")
        if non_pass_hands:
            print(f"  Hands : {non_pass_hands}")
