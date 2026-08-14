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

def empty_shed_pr_agent(obs):
    try:
        step = min(max(0, int(_get(obs, "step", 0) or 0)), len(ses._ACTIONS) - 1)
        day = obs.get("day", 0)
        
        # Get raw action from recorded route
        raw_action = ses._copy_action(ses._ACTIONS[step])
        
        # Apply weed repair
        action = ses._weed_repair_action(obs, raw_action, ses._ACTIONS, step)
        
        market = list(action.get("market") or [])
        buy_actions = [order for order in market if order[0] != "SELL"]
        route_sells = [order for order in market if order[0] == "SELL"]
        
        market_prices = obs["market"]["prices"]
        private = obs.get("private", {}) or {}
        shed = private.get("shed", {})
        shed_occupancy = sum(shed.values())
        
        final_sells = []
        
        # 1. Filter route sells: keep them unless shed is empty and price is crashed
        for order in route_sells:
            product = order[1]
            qty = order[2]
            base_price = MARKET_PARAMS[product]["base"]
            price = market_prices.get(product, 1)
            
            if day == 29:
                final_sells.append(order)
            else:
                # If shed is very empty and price is crashed, defer the sell
                if shed_occupancy <= 15 and price < base_price * 0.35:
                    # Defer
                    continue
                else:
                    qty_in_shed = shed.get(product, 0)
                    actual_qty = min(qty, qty_in_shed)
                    if actual_qty > 0:
                        final_sells.append(["SELL", product, actual_qty])
                        
        # 2. If shed occupancy is high (> 15), aggressively sell surplus to bring it back down
        if day < 29 and shed_occupancy > 15:
            # We want to sell any surplus products in the shed
            for product in PRODUCTS:
                qty_in_shed = shed.get(product, 0)
                already_selling = sum(order[2] for order in final_sells if order[1] == product)
                surplus = qty_in_shed - already_selling
                if surplus > 0:
                    base_price = MARKET_PARAMS[product]["base"]
                    price = market_prices.get(product, 1)
                    
                    # Sell surplus using a very low threshold to ensure they get sold and keep shed open
                    current_inv = obs["market"]["inventory"][product]
                    safe_qty = get_safe_sell_quantity(product, current_inv + already_selling, surplus, base_price * 0.20)
                    if safe_qty > 0:
                        final_sells.append(["SELL", product, safe_qty])
                        
        action["market"] = buy_actions + final_sells
        return ses._align_hands(ses._impact_slots(obs, action), obs)
        
    except Exception as e:
        print("Exception in empty_shed_pr_agent:", e)
        farm = ses._farm(obs, ses._seat(obs))
        return {
            "farmer": ["PASS"],
            "hands": [["PASS"] for _ in (_get(farm, "hands", []) or [])],
            "market": [],
        }

if __name__ == "__main__":
    env = make("kaggriculture", debug=True)
    
    print("Running Empty Shed PR Agent vs Original Economist...")
    rewards_pr = []
    rewards_orig = []
    
    for seed in range(5):
        env.reset()
        env.configuration.seed = seed
        env.run([empty_shed_pr_agent, ses.agent])
        rewards_pr.append(env.steps[-1][0].reward)
        rewards_orig.append(env.steps[-1][1].reward)
        print(f"Seed {seed}: Empty Shed PR = {rewards_pr[-1]}, Original = {rewards_orig[-1]}")
        
    print(f"Average Empty Shed PR Reward: {sum(rewards_pr)/5.0}")
    print(f"Average Original Reward: {sum(rewards_orig)/5.0}")
