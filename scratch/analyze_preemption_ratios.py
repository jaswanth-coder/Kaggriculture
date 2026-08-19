import json
import glob

files = sorted(glob.glob('top1 replay file/*.json'))

ratios = {}

for filepath in files:
    with open(filepath) as f:
        data = json.load(f)
    
    info = data.get('info', {})
    teams = info.get('TeamNames', ['P0', 'P1'])
    k_seat = 0 if 'カワシギ' in teams[0] else 1
    steps = data.get('steps', [])
    
    for T in range(len(steps)):
        k_act = steps[T][k_seat].get('action', {}) or {}
        k_market = k_act.get('market', []) or []
        opp_act = steps[T][1 - k_seat].get('action', {}) or {}
        opp_market = opp_act.get('market', []) or []
        
        k_sells = {order[1]: int(order[2]) for order in k_market if len(order) >= 3 and order[0] == 'SELL'}
        opp_sells = {order[1]: int(order[2]) for order in opp_market if len(order) >= 3 and order[0] == 'SELL'}
        
        for item, qty in k_sells.items():
            opp_qty = opp_sells.get(item, 0)
            if qty > opp_qty:
                sold_early = qty - opp_qty
                # Find the future step where opponent scheduled to sell this item
                found_future_step = -1
                future_qty = 0
                for lookahead in range(1, 10):
                    future_step = T + lookahead
                    if future_step >= len(steps):
                        break
                    f_opp_act = steps[future_step][1 - k_seat].get('action', {}) or {}
                    f_opp_market = f_opp_act.get('market', []) or []
                    f_opp_sells = {order[1]: int(order[2]) for order in f_opp_market if len(order) >= 3 and order[0] == 'SELL'}
                    if item in f_opp_sells:
                        found_future_step = future_step
                        future_qty = f_opp_sells[item]
                        break
                
                if found_future_step != -1 and future_qty > 0:
                    ratio = sold_early / future_qty
                    if item not in ratios:
                        ratios[item] = []
                    ratios[item].append(ratio)

for item, lst in ratios.items():
    print(f"\nItem: {item}")
    print(f"  Count: {len(lst)}")
    print(f"  Min ratio: {min(lst):.2f}")
    print(f"  Max ratio: {max(lst):.2f}")
    print(f"  Avg ratio: {sum(lst)/len(lst):.2f}")
    # Print unique values
    unique = sorted(list(set(round(r, 3) for r in lst)))
    print(f"  Unique ratios: {unique[:15]}")
