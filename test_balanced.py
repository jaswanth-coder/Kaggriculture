import random
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture.kaggriculture import CROPS, ANIMALS, PRODUCTS, MARKET_PARAMS, market_price, starter_agent

# Strictly Balanced Caps to match market consumption and shed capacity
BALANCED_CAPS = {
    "MELON": 12,
    "TOMATO": 10,
    "STRAWBERRY": 15,
    "CARROT": 10,
    "WHEAT": 10
}

def _step_toward(fx, fy, tx, ty):
    if fx > tx: return "WEST"
    if fx < tx: return "EAST"
    if fy > ty: return "NORTH"
    if fy < ty: return "SOUTH"
    return None

def _hire_cost(n_already_today, mult=1):
    def fib(n):
        if n <= 0: return 1
        if n == 1: return 1
        a, b = 1, 1
        for _ in range(2, n + 1):
            a, b = b, a + b
        return b
    return mult * fib(n_already_today)

def get_safe_sell_quantity(product, current_inventory, available_quantity, threshold_price):
    inv = current_inventory
    qty = 0
    for _ in range(available_quantity):
        p = market_price(product, inv)
        if p < threshold_price:
            break
        qty += 1
        inv += 1
    return qty

def get_best_crop_to_plant_balanced(day, market_prices, growing_counts):
    candidates = []
    
    # Wheat
    if day + 4 <= 29 and growing_counts.get("WHEAT", 0) < BALANCED_CAPS["WHEAT"]:
        price = market_prices.get("WHEAT", 25)
        profit = (price * 3 - 10) / 4
        candidates.append(("WHEAT", profit))
        
    # Carrot
    if day + 3 <= 29 and growing_counts.get("CARROT", 0) < BALANCED_CAPS["CARROT"]:
        price = market_prices.get("CARROT", 35)
        profit = (price * 2 - 20) / 3
        candidates.append(("CARROT", profit))
        
    # Melon
    if day + 12 <= 29 and growing_counts.get("MELON", 0) < BALANCED_CAPS["MELON"]:
        price = market_prices.get("MELON", 250)
        profit = (price * 6 - 80) / 12
        candidates.append(("MELON", profit))
        
    # Tomato (ongoing)
    if day + 8 <= 29 and growing_counts.get("TOMATO", 0) < BALANCED_CAPS["TOMATO"]:
        price = market_prices.get("TOMATO", 60)
        remaining_days = 29 - (day + 8) + 1
        profit = (price * remaining_days - 50) / (29 - day + 1)
        candidates.append(("TOMATO", profit))
        
    # Strawberry (ongoing)
    if day + 10 <= 29 and growing_counts.get("STRAWBERRY", 0) < BALANCED_CAPS["STRAWBERRY"]:
        price = market_prices.get("STRAWBERRY", 120)
        remaining_days = (29 - (day + 10)) // 2 + 1
        profit = (price * remaining_days - 100) / (29 - day + 1)
        candidates.append(("STRAWBERRY", profit))
        
    if not candidates:
        # Fallback to Carrot or Wheat as they are non-ongoing and cheap
        if day + 3 <= 29:
            return "CARROT"
        if day + 4 <= 29:
            return "WHEAT"
        return None
        
    candidates.sort(key=lambda x: x[1], reverse=True)
    if candidates[0][1] > 0:
        return candidates[0][0]
    return None

def balanced_agent(obs):
    farms = obs.get("farms", [])
    player = obs.get("player", 0)
    private = obs.get("private", {}) or {}
    if not farms or player >= len(farms):
        return {"farmer": ["PASS"], "hands": [], "market": []}
        
    farm = farms[player]
    board_size = len(farm["tiles"])
    day = obs.get("day", 0)
    hour = obs.get("hour", 0)
    seeds = private.get("seeds", {})
    shed = private.get("shed", {})
    market_prices = obs["market"]["prices"]
    
    # Count currently growing crops of each type
    growing_counts = {}
    for y in range(board_size):
        for x in range(board_size):
            tile = farm["tiles"][y][x]
            if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                crop = tile["crop"]
                growing_counts[crop] = growing_counts.get(crop, 0) + 1
                
    # 1. Determine market actions
    market = []
    local_money = farm["money"]
    n_land_unlocked = len(farm["unlocked_quadrants"])
    
    # Buy land first
    if n_land_unlocked == 1 and local_money >= 2000:
        market.append(["BUY_LAND"])
        local_money -= 1000
        n_land_unlocked += 1
    elif n_land_unlocked == 2 and local_money >= 3500:
        market.append(["BUY_LAND"])
        local_money -= 2000
        n_land_unlocked += 1
    elif n_land_unlocked == 3 and local_money >= 6000:
        market.append(["BUY_LAND"])
        local_money -= 4000
        n_land_unlocked += 1
        
    # Hire hands
    if hour == 0:
        target_hands = {1: 3, 2: 6, 3: 9, 4: 12}[n_land_unlocked]
        hires_today = farm["hires_today"]
        for _ in range(target_hands):
            cost = _hire_cost(hires_today)
            if local_money >= cost:
                market.append(["HIRE"])
                local_money -= cost
                hires_today += 1
                
    # Sell products dynamically
    shed_occupancy = sum(shed.values())
    for product in PRODUCTS:
        qty_in_shed = shed.get(product, 0)
        if qty_in_shed > 0:
            if day == 29:
                market.append(["SELL", product, qty_in_shed])
                local_money += qty_in_shed * market_prices.get(product, 1)
            else:
                base_price = MARKET_PARAMS[product]["base"]
                threshold = base_price * max(0.2, (0.8 - 0.5 * (shed_occupancy / 100.0)))
                current_inv = obs["market"]["inventory"][product]
                safe_qty = get_safe_sell_quantity(product, current_inv, qty_in_shed, threshold)
                if safe_qty > 0:
                    market.append(["SELL", product, safe_qty])
                    est_revenue = sum(market_price(product, current_inv + i) for i in range(safe_qty))
                    local_money += est_revenue

    # Decide what seeds to buy
    empty_tiles = []
    for y in range(board_size):
        for x in range(board_size):
            if farm["tiles"][y][x] is None:
                empty_tiles.append((x, y))
                
    seeds_needed = {}
    available_seeds = dict(seeds)
    growing_counts_sim = dict(growing_counts)
    
    for x, y in empty_tiles:
        crop = get_best_crop_to_plant_balanced(day, market_prices, growing_counts_sim)
        if crop:
            growing_counts_sim[crop] = growing_counts_sim.get(crop, 0) + 1
            if available_seeds.get(crop, 0) > 0:
                available_seeds[crop] -= 1
            else:
                seeds_needed[crop] = seeds_needed.get(crop, 0) + 1
                
    for crop, needed in seeds_needed.items():
        seed_cost = CROPS[crop]["seed"]
        buy_qty = min(needed, int(local_money // seed_cost))
        if buy_qty > 0:
            market.append(["BUY_SEED", crop, buy_qty])
            local_money -= buy_qty * seed_cost

    # 2. Tasks assignment
    tasks = []
    for y in range(board_size):
        for x in range(board_size):
            tile = farm["tiles"][y][x]
            if isinstance(tile, dict):
                if tile.get("kind") == "PLANT":
                    crop = tile["crop"]
                    crop_data = CROPS[crop]
                    age = day - tile["planted_day"]
                    
                    if crop_data["ongoing"]:
                        if tile["yield_units"] > 0:
                            tasks.append({"x": x, "y": y, "op": "HARVEST", "priority": 0})
                    else:
                        if (age >= crop_data["max_yield_day"] and tile["yield_units"] > 0) or (day == 29 and tile["yield_units"] > 0):
                            tasks.append({"x": x, "y": y, "op": "HARVEST", "priority": 0})
                            
                    if not tile["watered_today"]:
                        tasks.append({"x": x, "y": y, "op": "WATER", "priority": 1})
                        
                elif tile.get("kind") == "WEED":
                    tasks.append({"x": x, "y": y, "op": "DIG", "priority": 2})

    # Add planting tasks (with simulated growing counts and real seed counts)
    real_seeds = dict(seeds)
    growing_counts_sim2 = dict(growing_counts)
    for x, y in empty_tiles:
        crop = get_best_crop_to_plant_balanced(day, market_prices, growing_counts_sim2)
        if crop and real_seeds.get(crop, 0) > 0:
            tasks.append({"x": x, "y": y, "op": f"PLANT_{crop}", "priority": 3})
            real_seeds[crop] -= 1
            growing_counts_sim2[crop] = growing_counts_sim2.get(crop, 0) + 1

    # Workers list
    workers = []
    workers.append({"type": "farmer", "idx": 0, "pos": farm["farmer"], "inv": private["inventories"][0]})
    for idx, hand_pos in enumerate(farm["hands"]):
        workers.append({"type": "hand", "idx": idx, "pos": hand_pos, "inv": private["inventories"][idx + 1]})

    farmer_action = ["PASS"]
    hands_actions = [["PASS"] for _ in range(len(farm["hands"]))]
    shed_tiles = [(4, 4), (5, 4), (4, 5), (5, 5)]

    for worker in workers:
        wx, wy = worker["pos"]
        best_task = None
        best_score = None
        
        for task in tasks:
            tx, ty = task["x"], task["y"]
            dist = abs(wx - tx) + abs(wy - ty)
            score = (task["priority"], dist)
            if best_score is None or score < best_score:
                best_score = score
                best_task = task
                
        if best_task:
            tasks.remove(best_task)
            tx, ty = best_task["x"], best_task["y"]
            if wx == tx and wy == ty:
                op = best_task["op"]
                if op == "HARVEST":
                    act = ["HARVEST"]
                elif op == "WATER":
                    act = ["WATER"]
                elif op == "DIG":
                    act = ["DIG"]
                elif op.startswith("PLANT_"):
                    act = ["PLANT", op.split("_")[1]]
                else:
                    act = ["PASS"]
            else:
                step = _step_toward(wx, wy, tx, ty)
                act = [step] if step else ["PASS"]
        else:
            has_items = any(v > 0 for v in worker["inv"].values())
            if has_items:
                if (wx, wy) in shed_tiles:
                    act = ["DROP"]
                else:
                    closest_shed = min(shed_tiles, key=lambda st: abs(wx - st[0]) + abs(wy - st[1]))
                    step = _step_toward(wx, wy, closest_shed[0], closest_shed[1])
                    act = [step] if step else ["PASS"]
            else:
                if wx == 4 and wy == 4:
                    act = ["PASS"]
                else:
                    step = _step_toward(wx, wy, 4, 4)
                    act = [step] if step else ["PASS"]

        if worker["type"] == "farmer":
            farmer_action = act
        else:
            hands_actions[worker["idx"]] = act

    return {"farmer": farmer_action, "hands": hands_actions, "market": market}

if __name__ == "__main__":
    from test_optimized import optimized_agent
    env = make("kaggriculture", debug=True)
    
    print("Running Balanced Agent vs Starter Carrot...")
    env.run([balanced_agent, starter_agent])
    print(f"Balanced Agent vs Starter: {env.steps[-1][0].reward} vs {env.steps[-1][1].reward}")
    
    print("\nRunning Balanced Agent vs Optimized (No Caps) Agent...")
    env.run([balanced_agent, optimized_agent])
    print(f"Balanced Agent vs Optimized (No Caps): {env.steps[-1][0].reward} vs {env.steps[-1][1].reward}")

    print("\nRunning Balanced Agent vs Balanced Agent (Self Play)...")
    env.run([balanced_agent, balanced_agent])
    print(f"Balanced Agent Self Play: {env.steps[-1][0].reward} vs {env.steps[-1][1].reward}")
