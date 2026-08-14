import json
import zlib
import base64
import math
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture.kaggriculture import CROPS, ANIMALS, PRODUCTS, MARKET_PARAMS, market_price
import strong_economist_source as ses

def _get(value, key, default=None):
    if isinstance(value, dict):
        return value.get(key, default)
    getter = getattr(value, "get", None)
    if callable(getter):
        return getter(key, default)
    return getattr(value, key, default)

def get_swapped_crop(route_crop, market_prices):
    if route_crop in ("STRAWBERRY", "TOMATO"):
        sb_price = market_prices.get("STRAWBERRY", 120)
        tm_price = market_prices.get("TOMATO", 60)
        if tm_price * 1.0 > sb_price * 0.5:
            return "TOMATO"
        return "STRAWBERRY"
    elif route_crop in ("MELON", "CARROT", "WHEAT"):
        ml_price = market_prices.get("MELON", 250)
        cr_price = market_prices.get("CARROT", 35)
        wh_price = market_prices.get("WHEAT", 25)
        
        ml_profit = (ml_price * 6 - 80) / 12
        cr_profit = (cr_price * 2 - 20) / 3
        wh_profit = (wh_price * 3 - 10) / 4
        
        best = max([("MELON", ml_profit), ("CARROT", cr_profit), ("WHEAT", wh_profit)], key=lambda x: x[1])
        return best[0]
    return route_crop

def swapping_route_agent(obs):
    try:
        step = min(max(0, int(_get(obs, "step", 0) or 0)), len(ses._ACTIONS) - 1)
        day = obs.get("day", 0)
        market_prices = obs["market"]["prices"]
        private = obs.get("private", {}) or {}
        
        # Get raw action from recorded route
        raw_action = ses._copy_action(ses._ACTIONS[step])
        
        # 1. Swap PLANT actions in raw_action
        # Farmer
        f_act = raw_action.get("farmer", ["PASS"])
        if f_act and f_act[0] == "PLANT":
            raw_action["farmer"] = ["PLANT", get_swapped_crop(f_act[1], market_prices)]
            
        # Hands
        hands = raw_action.get("hands", [])
        for i, h_act in enumerate(hands):
            if h_act and h_act[0] == "PLANT":
                hands[i] = ["PLANT", get_swapped_crop(h_act[1], market_prices)]
        raw_action["hands"] = hands
        
        # Apply weed repair on the swapped action
        action = ses._weed_repair_action(obs, raw_action, ses._ACTIONS, step)
        
        # 2. Separate buy and sell actions from market
        market = list(action.get("market") or [])
        buy_actions = [order for order in market if order[0] not in ("BUY_SEED", "SELL")]
        route_sells = [order for order in market if order[0] == "SELL"]
        
        # 3. Dynamic seed buying look-ahead
        seeds_needed = {}
        for s in range(step, min(step + 6, len(ses._ACTIONS))):
            future_act = ses._copy_action(ses._ACTIONS[s])
            # Farmer
            future_f = future_act.get("farmer", ["PASS"])
            if future_f and future_f[0] == "PLANT":
                swapped = get_swapped_crop(future_f[1], market_prices)
                seeds_needed[swapped] = seeds_needed.get(swapped, 0) + 1
            # Hands
            for future_h in future_act.get("hands", []):
                if future_h and future_h[0] == "PLANT":
                    swapped = get_swapped_crop(future_h[1], market_prices)
                    seeds_needed[swapped] = seeds_needed.get(swapped, 0) + 1
                    
        for crop, needed in seeds_needed.items():
            have = private.get("seeds", {}).get(crop, 0)
            buy_qty = max(0, needed - have)
            if buy_qty > 0:
                buy_actions.append(["BUY_SEED", crop, buy_qty])
                
        # 4. Sells: keep them exactly as in the route to maintain cash flow velocity
        action["market"] = buy_actions + route_sells
        return ses._align_hands(ses._impact_slots(obs, action), obs)
        
    except Exception as e:
        print("Exception in swapping_route_agent:", e)
        farm = ses._farm(obs, ses._seat(obs))
        return {
            "farmer": ["PASS"],
            "hands": [["PASS"] for _ in (_get(farm, "hands", []) or [])],
            "market": [],
        }

if __name__ == "__main__":
    env = make("kaggriculture", debug=True)
    
    print("Running Swapping Route Agent vs Original Economist...")
    rewards_swap = []
    rewards_orig = []
    
    for seed in range(5):
        env.reset()
        env.configuration.seed = seed
        env.run([swapping_route_agent, ses.agent])
        rewards_swap.append(env.steps[-1][0].reward)
        rewards_orig.append(env.steps[-1][1].reward)
        print(f"Seed {seed}: Swapping = {rewards_swap[-1]}, Original = {rewards_orig[-1]}")
        
    print(f"Average Swapping Reward: {sum(rewards_swap)/5.0}")
    print(f"Average Original Reward: {sum(rewards_orig)/5.0}")
