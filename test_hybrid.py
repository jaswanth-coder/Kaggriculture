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

def hybrid_agent(obs):
    try:
        step = min(max(0, int(_get(obs, "step", 0) or 0)), len(ses._ACTIONS) - 1)
        day = obs.get("day", 0)
        
        # Get raw action from recorded route
        raw_action = ses._copy_action(ses._ACTIONS[step])
        
        # Apply weed repair
        action = ses._weed_repair_action(obs, raw_action, ses._ACTIONS, step)
        
        # Separate buy and sell actions
        market = list(action.get("market") or [])
        buy_actions = [order for order in market if order[0] != "SELL"]
        
        # Dynamically generate sell actions
        private = obs.get("private", {}) or {}
        shed = private.get("shed", {})
        shed_occupancy = sum(shed.values())
        
        sell_actions = []
        for product in PRODUCTS:
            qty_in_shed = shed.get(product, 0)
            if qty_in_shed > 0:
                if day == 29:
                    sell_actions.append(["SELL", product, qty_in_shed])
                else:
                    base_price = MARKET_PARAMS[product]["base"]
                    # Dynamic selling threshold
                    threshold = base_price * max(0.2, (0.8 - 0.5 * (shed_occupancy / 100.0)))
                    current_inv = obs["market"]["inventory"][product]
                    safe_qty = get_safe_sell_quantity(product, current_inv, qty_in_shed, threshold)
                    if safe_qty > 0:
                        sell_actions.append(["SELL", product, safe_qty])
                        
        action["market"] = buy_actions + sell_actions
        return ses._align_hands(action, obs)
        
    except Exception as e:
        print("Exception in hybrid_agent:", e)
        farm = ses._farm(obs, ses._seat(obs))
        return {
            "farmer": ["PASS"],
            "hands": [["PASS"] for _ in (_get(farm, "hands", []) or [])],
            "market": [],
        }

if __name__ == "__main__":
    env = make("kaggriculture", debug=True)
    
    # Run hybrid agent against original economist agent
    print("Running Hybrid Agent vs Original Economist...")
    rewards_hybrid = []
    rewards_orig = []
    
    for seed in range(5):
        env.reset()
        env.configuration.seed = seed
        env.run([hybrid_agent, ses.agent])
        rewards_hybrid.append(env.steps[-1][0].reward)
        rewards_orig.append(env.steps[-1][1].reward)
        print(f"Seed {seed}: Hybrid = {rewards_hybrid[-1]}, Original = {rewards_orig[-1]}")
        
    print(f"Average Hybrid Reward: {sum(rewards_hybrid)/5.0}")
    print(f"Average Original Reward: {sum(rewards_orig)/5.0}")
