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

def late_hybrid_agent(obs):
    try:
        step = min(max(0, int(_get(obs, "step", 0) or 0)), len(ses._ACTIONS) - 1)
        day = obs.get("day", 0)
        
        # Get raw action from recorded route
        raw_action = ses._copy_action(ses._ACTIONS[step])
        
        # Apply weed repair
        action = ses._weed_repair_action(obs, raw_action, ses._ACTIONS, step)
        
        if day < 15:
            # Early game: play original actions exactly (including sells) to maximize cash flow velocity
            return ses._align_hands(ses._impact_slots(obs, action), obs)
            
        # Late game (day >= 15): apply smart deferring selling logic
        market = list(action.get("market") or [])
        buy_actions = [order for order in market if order[0] != "SELL"]
        
        private = obs.get("private", {}) or {}
        shed = private.get("shed", {})
        shed_occupancy = sum(shed.values())
        market_prices = obs["market"]["prices"]
        
        sell_actions = []
        for product in PRODUCTS:
            qty_in_shed = shed.get(product, 0)
            if qty_in_shed <= 0:
                continue
                
            base_price = MARKET_PARAMS[product]["base"]
            
            if day == 29:
                sell_actions.append(["SELL", product, qty_in_shed])
            else:
                threshold = base_price * 0.75
                if shed_occupancy > 60:
                    threshold = base_price * 0.40
                if shed_occupancy > 80:
                    threshold = 1.0 # dump to avoid overflow
                    
                current_inv = obs["market"]["inventory"][product]
                safe_qty = get_safe_sell_quantity(product, current_inv, qty_in_shed, threshold)
                
                # Keep buffers for WHEAT and FERTILIZER
                buffer = 0
                if product == "WHEAT":
                    buffer = 4
                elif product == "FERTILIZER":
                    buffer = 2
                    
                sell_qty = max(0, safe_qty - buffer)
                if sell_qty > 0:
                    sell_actions.append(["SELL", product, sell_qty])
                    
        action["market"] = buy_actions + sell_actions
        return ses._align_hands(action, obs)
        
    except Exception as e:
        print("Exception in late_hybrid_agent:", e)
        farm = ses._farm(obs, ses._seat(obs))
        return {
            "farmer": ["PASS"],
            "hands": [["PASS"] for _ in (_get(farm, "hands", []) or [])],
            "market": [],
        }

if __name__ == "__main__":
    env = make("kaggriculture", debug=True)
    
    print("Running Late Hybrid Agent vs Original Economist...")
    rewards_hybrid = []
    rewards_orig = []
    
    # Run over 5 seeds
    for seed in range(5):
        env.reset()
        env.configuration.seed = seed
        env.run([late_hybrid_agent, ses.agent])
        rewards_hybrid.append(env.steps[-1][0].reward)
        rewards_orig.append(env.steps[-1][1].reward)
        print(f"Seed {seed}: Late Hybrid = {rewards_hybrid[-1]}, Original = {rewards_orig[-1]}")
        
    print(f"Average Late Hybrid Reward: {sum(rewards_hybrid)/5.0}")
    print(f"Average Original Reward: {sum(rewards_orig)/5.0}")
