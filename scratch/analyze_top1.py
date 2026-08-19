import json
import glob
import os

files = sorted(glob.glob('top1 replay file/*.json'))

def analyze_match(filepath):
    with open(filepath) as f:
        data = json.load(f)
    
    info = data.get('info', {})
    teams = info.get('TeamNames', ['P0', 'P1'])
    episode_id = info.get('EpisodeId', 'unknown')
    seed = info.get('seed', 'unknown')
    
    # Identify which seat is Kawashigi
    k_seat = -1
    for i, name in enumerate(teams):
        if 'カワシギ' in name or 'kawashigi' in name.lower():
            k_seat = i
            break
    if k_seat == -1:
        print(f"Kawashigi not found in {filepath}. Teams: {teams}")
        return
        
    print(f"\n==================================================")
    print(f"EPISODE: {episode_id} | SEED: {seed}")
    print(f"Kawashigi Seat: Player {k_seat} | Opponent: {teams[1 - k_seat]}")
    print(f"Final Score: Kawashigi={data['rewards'][k_seat]} | Opponent={data['rewards'][1 - k_seat]}")
    print(f"==================================================")
    
    steps = data.get('steps', [])
    
    # We want to track over time:
    # - Hired hands hired
    # - Quadrants unlocked
    # - Geese, Cows, Sheep bought
    # - What crops are planted
    # - Market buys
    
    quadrants_unlocked = set()
    hands_hired_by_day = {} # day -> max hands
    animals_bought = []
    crops_planted = {}
    town_shops = []
    
    # First, let's look at town center shops unlocked
    # These are usually present in observation.town.unlocked_shops
    first_obs = steps[1][0].get('observation', {})
    town = first_obs.get('town', {}) or {}
    unlocked_shops = town.get('unlocked_shops', []) or []
    print(f"Town shops: {unlocked_shops}")
    
    for step_idx in range(len(steps)):
        # actions executed at step T are in steps[T][k_seat]['action'] (sometimes stored in steps[T-1][k_seat]['action'] depending on replay schema)
        # Kaggle replays: steps[T][player_idx]['action'] is the action executed for transition to T+1, or action returned at step T.
        # Let's inspect step format. In kaggle replays, steps[T][player_idx] has 'action' key which is the action submitted at step T.
        agent_step = steps[step_idx][k_seat]
        action = agent_step.get('action')
        obs = agent_step.get('observation', {})
        if not action or not isinstance(action, dict):
            continue
            
        day = step_idx // 24
        hour = step_idx % 24
        
        # Check quadrant unlocks
        farm = obs.get('farms', [])[k_seat] if obs and len(obs.get('farms', [])) > k_seat else {}
        unlocked = farm.get('unlocked_quadrants', []) or []
        for q in unlocked:
            if q not in quadrants_unlocked:
                quadrants_unlocked.add(q)
                print(f"Step {step_idx:03d} (Day {day} Hr {hour}): Unlocked Quadrant {q}")
                
        # Check hands count
        hands = farm.get('hands', []) or []
        if len(hands) > 0:
            hands_hired_by_day[day] = max(hands_hired_by_day.get(day, 0), len(hands))
            
        # Check market buys for animals
        market = action.get('market', []) or []
        for order in market:
            if len(order) >= 3 and order[0] == 'BUY_ANIMAL':
                animals_bought.append((step_idx, order[1], order[2]))
                print(f"Step {step_idx:03d} (Day {day} Hr {hour}): Bought Animal {order[1]} x{order[2]}")
            elif len(order) >= 3 and order[0] == 'BUY_LAND':
                print(f"Step {step_idx:03d} (Day {day} Hr {hour}): Bought Land {order[1]}")
                
        # Check crop planting
        # Farmer planting
        farmer_act = action.get('farmer', []) or []
        if len(farmer_act) >= 2 and farmer_act[0] == 'PLANT':
            crop = farmer_act[1]
            crops_planted[crop] = crops_planted.get(crop, 0) + 1
        # Hands planting
        hands_act = action.get('hands', []) or []
        for ha in hands_act:
            if len(ha) >= 2 and ha[0] == 'PLANT':
                crop = ha[1]
                crops_planted[crop] = crops_planted.get(crop, 0) + 1
                
    print(f"Hired Hands max per Day: {dict(sorted(hands_hired_by_day.items()))}")
    print(f"Total crops planted: {crops_planted}")

for f in files:
    analyze_match(f)
