import json
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture.kaggriculture import CROPS, ANIMALS, PRODUCTS, MARKET_PARAMS, market_price, starter_agent

SHOPS = {
  "BAKERY": ["EGG", "WHEAT"],
  "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
  "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"],
  "YARN_STORE": ["WOOL"],
  "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"],
  "PET_CAFE": ["CARROT"],
  "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"],
  "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"]
}

TOWN_CENTER_PRODUCTS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL']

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

def make_agent(caps=None, hands_config=None, use_predictive=True, sell_threshold_mult=1.0):
    if caps is None:
        caps = {"MELON": 99, "STRAWBERRY": 99, "TOMATO": 99, "CARROT": 99, "WHEAT": 99}
    if hands_config is None:
        hands_config = {1: 2, 2: 5, 3: 8, 4: 10}

    def agent(obs):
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

        def estimate_future_price(crop, days_ahead):
            market = obs["market"]
            current_inv = market["inventory"][crop]
            
            unlocked_shops = obs["town"].get("unlocked_shops", [])
            shop_rate = 0
            for shop_name in unlocked_shops:
                products = SHOPS.get(shop_name, [])
                if crop in products:
                    multiplier = 2 if len(products) == 1 else 1
                    shop_rate += multiplier * 6
                    
            center_mult = 1
            if day >= 20: center_mult = 4
            elif day >= 10: center_mult = 2
                
            center_rate = center_mult * 2 if crop in TOWN_CENTER_PRODUCTS else 0
            daily_consumption = shop_rate + center_rate
            total_consumption = daily_consumption * days_ahead
            
            future_supply = 0
            for f in obs["farms"]:
                b_size = len(f["tiles"])
                for y in range(b_size):
                    for x in range(b_size):
                        tile = f["tiles"][y][x]
                        if isinstance(tile, dict) and tile.get("kind") == "PLANT" and tile["crop"] == crop:
                            planted_day = tile["planted_day"]
                            crop_data = CROPS[crop]
                            if crop_data["ongoing"]:
                                first_yield = planted_day + crop_data["first_yield_day"]
                                interval = crop_data["interval"]
                                for d in range(day, day + days_ahead + 1):
                                    if d >= first_yield and (d - first_yield) % interval == 0:
                                        future_supply += 1.5
                            else:
                                harvest_day = planted_day + crop_data["max_yield_day"]
                                if day <= harvest_day <= day + days_ahead:
                                    future_supply += crop_data["max_yield"]
                                    
            future_inv = max(0, current_inv + future_supply - total_consumption)
            return market_price(crop, int(future_inv))

        def get_best_crop_to_plant():
            candidates = []
            
            # Wheat
            if day + 4 <= 29 and growing_counts.get("WHEAT", 0) < caps.get("WHEAT", 99):
                price = estimate_future_price("WHEAT", 4) if use_predictive else market_prices.get("WHEAT", 25)
                profit = (price * 3 - 10) / 4
                candidates.append(("WHEAT", profit))
                
            # Carrot
            if day + 3 <= 29 and growing_counts.get("CARROT", 0) < caps.get("CARROT", 99):
                price = estimate_future_price("CARROT", 3) if use_predictive else market_prices.get("CARROT", 35)
                profit = (price * 2 - 20) / 3
                candidates.append(("CARROT", profit))
                
            # Melon
            if day + 12 <= 29 and growing_counts.get("MELON", 0) < caps.get("MELON", 99):
                price = estimate_future_price("MELON", 12) if use_predictive else market_prices.get("MELON", 250)
                profit = (price * 6 - 80) / 12
                candidates.append(("MELON", profit))
                
            # Tomato (ongoing)
            if day + 8 <= 29 and growing_counts.get("TOMATO", 0) < caps.get("TOMATO", 99):
                price = estimate_future_price("TOMATO", 8) if use_predictive else market_prices.get("TOMATO", 60)
                remaining_days = 29 - (day + 8) + 1
                profit = (price * remaining_days - 50) / (29 - day + 1)
                candidates.append(("TOMATO", profit))
                
            # Strawberry (ongoing)
            if day + 10 <= 29 and growing_counts.get("STRAWBERRY", 0) < caps.get("STRAWBERRY", 99):
                price = estimate_future_price("STRAWBERRY", 10) if use_predictive else market_prices.get("STRAWBERRY", 120)
                remaining_days = (29 - (day + 10)) // 2 + 1
                profit = (price * remaining_days - 100) / (29 - day + 1)
                candidates.append(("STRAWBERRY", profit))
                
            if not candidates:
                return None
                
            candidates.sort(key=lambda x: x[1], reverse=True)
            if candidates[0][1] > 0:
                return candidates[0][0]
            return None

        # 1. Determine market actions
        market = []
        
        # Hire hands at hour 0
        local_money = farm["money"]
        if hour == 0:
            n_unlocked = len(farm["unlocked_quadrants"])
            target_hands = hands_config.get(n_unlocked, 2)
            hires_today = farm["hires_today"]
            for _ in range(target_hands):
                cost = _hire_cost(hires_today)
                if local_money >= cost:
                    market.append(["HIRE"])
                    local_money -= cost
                    hires_today += 1
                    
        # Buy land
        n_land_unlocked = len(farm["unlocked_quadrants"])
        if n_land_unlocked == 1 and local_money >= 1050:
            market.append(["BUY_LAND"])
            local_money -= 1000
        elif n_land_unlocked == 2 and local_money >= 2100:
            market.append(["BUY_LAND"])
            local_money -= 2000
        elif n_land_unlocked == 3 and local_money >= 4150:
            market.append(["BUY_LAND"])
            local_money -= 4000
            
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
                    threshold = base_price * max(0.2, (0.8 - 0.5 * (shed_occupancy / 100.0))) * sell_threshold_mult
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
        for x, y in empty_tiles:
            crop = get_best_crop_to_plant()
            if crop:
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

        real_seeds = dict(seeds)
        for x, y in empty_tiles:
            crop = get_best_crop_to_plant()
            if crop and real_seeds.get(crop, 0) > 0:
                tasks.append({"x": x, "y": y, "op": f"PLANT_{crop}", "priority": 3})
                real_seeds[crop] -= 1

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
        
    return agent

# Now let's evaluate different versions against starter_agent
env = make("kaggriculture", debug=True)

# 1. Non-predictive coordinate agent (the one that got 19017)
print("Evaluating non-predictive agent...")
agent_non_pred = make_agent(use_predictive=False)
env.run([agent_non_pred, starter_agent])
print(f"Non-predictive vs Starter: {env.steps[-1][0].reward} vs {env.steps[-1][1].reward}")

# 2. Predictive agent with no caps (got 14369)
print("Evaluating predictive agent (no caps)...")
agent_pred_no_caps = make_agent(use_predictive=True)
env.run([agent_pred_no_caps, starter_agent])
print(f"Predictive (no caps) vs Starter: {env.steps[-1][0].reward} vs {env.steps[-1][1].reward}")

# 3. Non-predictive agent with crop caps
print("Evaluating non-predictive agent with crop caps...")
caps = {"MELON": 15, "STRAWBERRY": 25, "TOMATO": 25, "CARROT": 15, "WHEAT": 15}
agent_non_pred_caps = make_agent(use_predictive=False, caps=caps)
env.run([agent_non_pred_caps, starter_agent])
print(f"Non-predictive with caps vs Starter: {env.steps[-1][0].reward} vs {env.steps[-1][1].reward}")

# 4. Non-predictive agent with different hand configuration (e.g. more hands)
print("Evaluating non-predictive agent with more hands...")
hands_config = {1: 3, 2: 6, 3: 9, 4: 12}
agent_more_hands = make_agent(use_predictive=False, hands_config=hands_config)
env.run([agent_more_hands, starter_agent])
print(f"More hands vs Starter: {env.steps[-1][0].reward} vs {env.steps[-1][1].reward}")
