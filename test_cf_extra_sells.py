import json
import zlib
import base64
import math
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture.kaggriculture import CROPS, ANIMALS, PRODUCTS, MARKET_PARAMS, market_price
import strong_economist_source as ses

FINAL_PRODUCTS = ["MELON", "CARROT", "TOMATO", "STRAWBERRY", "EGG", "MILK", "WOOL"]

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

def cf_extra_sells_agent(obs):
    try:
        step = min(max(0, int(_get(obs, "step", 0) or 0)), len(ses._ACTIONS) - 1)
        day = obs.get("day", 0)
        
        # Get raw action from recorded route
        raw_action = ses._copy_action(ses._ACTIONS[step])
        
        # Apply weed repair
        action = ses._weed_repair_action(obs, raw_action, ses._ACTIONS, step)
        
        # Keep 100% of the route's market actions in their exact order
        market = list(action.get("market") or [])
        final_market = list(market)
        
        market_prices = obs["market"]["prices"]
        private = obs.get("private", {}) or {}
        shed = private.get("shed", {})
        shed_occupancy = sum(shed.values())
        
        # Add extra sells to the end of the queue
        if day < 29:
            for product in FINAL_PRODUCTS:
                qty_in_shed = shed.get(product, 0)
                # Count how much the route is already selling in this turn
                already_selling = sum(order[2] for order in market if order[0] == "SELL" and order[1] == product)
                surplus = qty_in_shed - already_selling
                
                if surplus > 0:
                    base_price = MARKET_PARAMS[product]["base"]
                    
                    # We can sell surplus if the price is reasonable or if the shed is getting full
                    threshold = base_price * 0.50
                    if shed_occupancy > 50:
                        threshold = base_price * 0.25
                    if shed_occupancy > 80:
                        threshold = 1.0 # dump to avoid overflow
                        
                    current_inv = obs["market"]["inventory"][product]
                    safe_qty = get_safe_sell_quantity(product, current_inv + already_selling, surplus, threshold)
                    if safe_qty > 0:
                        final_market.append(["SELL", product, safe_qty])
        else:
            # Last day: append sells for all available products in the shed
            for product in PRODUCTS:
                qty_in_shed = shed.get(product, 0)
                already_selling = sum(order[2] for order in market if order[0] == "SELL" and order[1] == product)
                surplus = qty_in_shed - already_selling
                if surplus > 0:
                    final_market.append(["SELL", product, surplus])
                    
        # Slice to max 10 market actions per turn
        action["market"] = final_market[:10]
        return ses._align_hands(ses._impact_slots(obs, action), obs)
        
    except Exception as e:
        print("Exception in cf_extra_sells_agent:", e)
        farm = ses._farm(obs, ses._seat(obs))
        return {
            "farmer": ["PASS"],
            "hands": [["PASS"] for _ in (_get(farm, "hands", []) or [])],
            "market": [],
        }

if __name__ == "__main__":
    env = make("kaggriculture", debug=True)
    
    print("Running Cash-Flow Extra Sells Agent vs Original Economist...")
    rewards_extra = []
    rewards_orig = []
    
    for seed in range(5):
        env.reset()
        env.configuration.seed = seed
        env.run([cf_extra_sells_agent, ses.agent])
        rewards_extra.append(env.steps[-1][0].reward)
        rewards_orig.append(env.steps[-1][1].reward)
        print(f"Seed {seed}: CF Extra Sells = {rewards_extra[-1]}, Original = {rewards_orig[-1]}")
        
    print(f"Average CF Extra Sells Reward: {sum(rewards_extra)/5.0}")
    print(f"Average Original Reward: {sum(rewards_orig)/5.0}")
