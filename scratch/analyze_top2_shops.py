import json
import glob

files = sorted(glob.glob('top1 replay file/top2/*.json'))

for filepath in files:
    with open(filepath) as f:
        data = json.load(f)
    
    info = data.get('info', {})
    teams = info.get('TeamNames', ['P0', 'P1'])
    episode_id = info.get('EpisodeId', 'unknown')
    
    t_seat = 0 if 'thomas' in teams[0].lower() or 'tschinkel' in teams[0].lower() else 1
    steps = data.get('steps', [])
    
    # Get town shops at step 168
    obs_168 = steps[168][0].get('observation', {})
    town = obs_168.get('town', {}) or {}
    unlocked_shops = town.get('unlocked_shops', []) or []
    
    # Identify route based on animals at step 320
    farm = steps[320][t_seat].get('observation', {}).get('farms', [])[t_seat]
    cows = 0
    sheep = 0
    for row in farm.get('tiles', []) or []:
        for tile in row or []:
            if isinstance(tile, dict) and tile.get('animal') == 'COW':
                cows += 1
            elif isinstance(tile, dict) and tile.get('animal') == 'SHEEP':
                sheep += 1
            # Handle Struct objects
            elif hasattr(tile, 'animal'):
                if getattr(tile, 'animal') == 'COW':
                    cows += 1
                elif getattr(tile, 'animal') == 'SHEEP':
                    sheep += 1
                    
    route = "UNKNOWN"
    if cows >= 6 and sheep <= 4:
        route = "COW-HIGH"
    elif sheep >= 6:
        route = "SHEEP-HIGH"
    else:
        route = "LOW-BALANCED"
        
    print(f"Episode {episode_id} | Shops: {unlocked_shops} | Selected Route: {route} (Cows: {cows}, Sheep: {sheep})")
