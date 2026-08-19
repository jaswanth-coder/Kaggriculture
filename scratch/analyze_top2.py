import json
import glob

files = sorted(glob.glob('top1 replay file/top2/*.json'))

def analyze_top2(filepath):
    with open(filepath) as f:
        data = json.load(f)
    
    info = data.get('info', {})
    teams = info.get('TeamNames', ['P0', 'P1'])
    episode_id = info.get('EpisodeId', 'unknown')
    seed = info.get('seed', 'unknown')
    
    # Identify which seat is Thomas Tschinkel
    t_seat = -1
    for i, name in enumerate(teams):
        if 'thomas' in name.lower() or 'tschinkel' in name.lower():
            t_seat = i
            break
    if t_seat == -1:
        print(f"Thomas Tschinkel not found in {filepath}. Teams: {teams}")
        return
        
    print(f"\n==================================================")
    print(f"EPISODE: {episode_id} | SEED: {seed}")
    print(f"Thomas Tschinkel Seat: Player {t_seat} | Opponent: {teams[1 - t_seat]}")
    print(f"Final Score: Thomas Tschinkel={data['rewards'][t_seat]} | Opponent={data['rewards'][1 - t_seat]}")
    print(f"==================================================")
    
    steps = data.get('steps', [])
    
    quadrants_unlocked = set()
    hands_hired_by_day = {}
    animals_bought = []
    crops_planted = {}
    
    for step_idx in range(len(steps)):
        agent_step = steps[step_idx][t_seat]
        action = agent_step.get('action')
        obs = agent_step.get('observation', {})
        if not action or not isinstance(action, dict):
            continue
            
        day = step_idx // 24
        hour = step_idx % 24
        
        farm = obs.get('farms', [])[t_seat] if obs and len(obs.get('farms', [])) > t_seat else {}
        unlocked = farm.get('unlocked_quadrants', []) or []
        for q in unlocked:
            if q not in quadrants_unlocked:
                quadrants_unlocked.add(q)
                print(f"Step {step_idx:03d} (Day {day} Hr {hour}): Unlocked Quadrant {q}")
                
        hands = farm.get('hands', []) or []
        if len(hands) > 0:
            hands_hired_by_day[day] = max(hands_hired_by_day.get(day, 0), len(hands))
            
        market = action.get('market', []) or []
        for order in market:
            if len(order) >= 3 and order[0] == 'BUY_ANIMAL':
                animals_bought.append((step_idx, order[1], order[2]))
                print(f"Step {step_idx:03d} (Day {day} Hr {hour}): Bought Animal {order[1]} x{order[2]}")
            elif len(order) >= 3 and order[0] == 'BUY_LAND':
                print(f"Step {step_idx:03d} (Day {day} Hr {hour}): Bought Land {order[1]}")
                
        farmer_act = action.get('farmer', []) or []
        if len(farmer_act) >= 2 and farmer_act[0] == 'PLANT':
            crop = farmer_act[1]
            crops_planted[crop] = crops_planted.get(crop, 0) + 1
        hands_act = action.get('hands', []) or []
        for ha in hands_act:
            if len(ha) >= 2 and ha[0] == 'PLANT':
                crop = ha[1]
                crops_planted[crop] = crops_planted.get(crop, 0) + 1
                
    print(f"Hired Hands max per Day: {dict(sorted(hands_hired_by_day.items()))}")
    print(f"Total crops planted: {crops_planted}")

for f in files:
    analyze_top2(f)
