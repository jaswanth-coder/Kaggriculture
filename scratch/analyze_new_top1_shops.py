import json
import glob

files = sorted(glob.glob('top1 replay file/new top 1/*.json'))

for filepath in files:
    with open(filepath) as f:
        data = json.load(f)
    
    info = data.get('info', {})
    teams = info.get('TeamNames', ['P0', 'P1'])
    episode_id = info.get('EpisodeId', 'unknown')
    
    t_seat = 0 if 'tetsuya' in teams[0].lower() else 1
    steps = data.get('steps', [])
    
    # Get town shops at step 168
    obs_168 = steps[168][0].get('observation', {})
    town = obs_168.get('town', {}) or {}
    unlocked_shops = town.get('unlocked_shops', []) or []
    
    # Check if tetsuya bought GOOSE
    goose_bought = 0
    for T in range(len(steps)):
        act = steps[T][t_seat].get('action', {}) or {}
        market = act.get('market', []) or []
        for order in market:
            if len(order) >= 3 and order[0] == 'BUY_ANIMAL' and order[1] == 'GOOSE':
                goose_bought += int(order[2])
                
    # Check how many carrots planted
    carrots = 0
    for T in range(len(steps)):
        act = steps[T][t_seat].get('action', {}) or {}
        # farmer
        f_act = act.get('farmer', []) or []
        if len(f_act) >= 2 and f_act[0] == 'PLANT' and f_act[1] == 'CARROT':
            carrots += 1
        # hands
        h_acts = act.get('hands', []) or []
        for ha in h_acts:
            if len(ha) >= 2 and ha[0] == 'PLANT' and ha[1] == 'CARROT':
                carrots += 1
                
    print(f"Episode {episode_id} | Shops: {unlocked_shops} | Geese Bought: {goose_bought} | Carrots Planted: {carrots}")
