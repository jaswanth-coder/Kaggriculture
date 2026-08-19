import json
import glob

files = sorted(glob.glob('top1 replay file/*.json'))

preemption_records = []

for filepath in files:
    with open(filepath) as f:
        data = json.load(f)
    
    info = data.get('info', {})
    teams = info.get('TeamNames', ['P0', 'P1'])
    k_seat = 0 if 'カワシギ' in teams[0] else 1
    
    steps = data.get('steps', [])
    for T in range(len(steps)):
        # Kawashigi's action
        k_act = steps[T][k_seat].get('action', {}) or {}
        k_market = k_act.get('market', []) or []
        
        # Opponent's action (which represents the baseline route)
        opp_act = steps[T][1 - k_seat].get('action', {}) or {}
        opp_market = opp_act.get('market', []) or []
        
        # We look for cases where Kawashigi sells an item that the opponent does not sell,
        # or sells a different quantity, which indicates preemption.
        k_sells = {order[1]: int(order[2]) for order in k_market if len(order) >= 3 and order[0] == 'SELL'}
        opp_sells = {order[1]: int(order[2]) for order in opp_market if len(order) >= 3 and order[0] == 'SELL'}
        
        for item, qty in k_sells.items():
            opp_qty = opp_sells.get(item, 0)
            if qty > opp_qty:
                # Kawashigi sold more of this item than the baseline opponent.
                # Let's find when the opponent (baseline) scheduled to sell this item in the future steps.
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
                
                if found_future_step != -1:
                    preemption_records.append({
                        'episode': info.get('EpisodeId'),
                        'step': T,
                        'item': item,
                        'sold_early': qty - opp_qty,
                        'lookahead': found_future_step - T,
                        'future_qty': future_qty
                    })

print(f"Total preemption events extracted: {len(preemption_records)}")

# Group by lookahead to see the distribution
lookahead_counts = {}
item_counts = {}
for rec in preemption_records:
    lookahead_counts[rec['lookahead']] = lookahead_counts.get(rec['lookahead'], 0) + 1
    item_counts[rec['item']] = item_counts.get(rec['item'], 0) + 1

print("\nPreemption Lookahead Steps Distribution:")
for lh, cnt in sorted(lookahead_counts.items()):
    print(f"Lookahead {lh} steps: {cnt} times")

print("\nPreempted Items Distribution:")
for item, cnt in sorted(item_counts.items()):
    print(f"Item {item}: {cnt} times")

# Let's inspect some of the specific events
print("\nSample Preemption Events (first 15):")
for rec in preemption_records[:15]:
    print(f"Episode {rec['episode']} | Step {rec['step']:03d} | Item: {rec['item']} | Sold Early: {rec['sold_early']} | Lookahead: {rec['lookahead']} steps | Future Scheduled Qty: {rec['future_qty']}")
