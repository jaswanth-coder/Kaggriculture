import re
from pathlib import Path

def build_v18():
    combined_path = Path("/home/jaswanth/Kaggriculture/combined_agent.py")
    code = combined_path.read_text(encoding="utf-8")
    
    # 1. Update version
    code = code.replace('__version__ = "E279-V17-demand-dominance-MoE"', '__version__ = "V18-super-combined-MoE"')
    
    # 2. Fix selector bug (order-independent dominated check)
    old_selector = """    if state.get("expert") is None and step >= _E279_DECISION_STEP:
        shops = tuple(state.get("shops") or ())
        dominated = (
            len(shops) >= 2
            and shops[0] == "ICE_CREAM_SHOP"
            and shops[1] == "YARN_STORE"
        )
        state["expert"] = (
            "high" if "YARN_STORE" in shops and not dominated else "low"
        )"""
        
    new_selector = """    if state.get("expert") is None and step >= _E279_DECISION_STEP:
        shops = tuple(state.get("shops") or ())
        has_yarn = "YARN_STORE" in shops
        has_ice_cream = "ICE_CREAM_SHOP" in shops
        all_yarn = all(s == "YARN_STORE" for s in shops)
        state["expert"] = (
            "high" if (has_yarn and not has_ice_cream and not all_yarn) else "low"
        )"""
        
    assert old_selector in code, "Selector logic not found or already modified"
    code = code.replace(old_selector, new_selector)
    
    # 3. Add C95 state variables
    old_preempt_variables = """_PREEMPT_ENABLED = True
_PREEMPT_FRACTION = 2.0
_PREEMPT_MAX_BATCH = 30
_PREEMPT_MAX_CLONE_DISTANCE = 20
_PREEMPT_MIN_PRICE_RATIO = 0.0
_PREEMPT_MIN_FUTURE_QUANTITY = 4
_PREEMPT_START = 120
_PREEMPT_STOP = 680
_PREMIUM = ("STRAWBERRY", "MELON", "MILK", "WOOL")"""

    new_preempt_variables = """# --- C95 preemption variables ---
_FRONT_RUN_HORIZON = 1
_FRONT_RUN_ITEMS = ("MELON", "STRAWBERRY", "MILK", "WOOL")
_BASE_PRICE = {"MELON": 250, "STRAWBERRY": 120, "MILK": 160, "WOOL": 200}
_GLUT_WEIGHT = {"MELON": 3.5, "STRAWBERRY": 2.0, "MILK": 2.0, "WOOL": 3.2}
_CLONE_CONFIDENCE = 0
_LAST_STEP = -1

_C94_SPLIT_ITEMS = ('WHEAT', 'FERTILIZER')
_C94_SPLIT_CAPS = {'WHEAT': 10, 'FERTILIZER': 5}
_C94_SPLIT_START = 120
_C94_SPLIT_STOP = 715
_C94_SPLIT_HORIZON = 1
_C94_DEBT = {0: {}, 1: {}}
_C94_LAST = {0: -1, 1: -1}"""

    assert old_preempt_variables in code, "Preempt variables not found"
    code = code.replace(old_preempt_variables, new_preempt_variables)
    
    # 4. Remove old preempt functions
    old_preempt_funcs = """def _shift_state(obs, step):
    seat = _seat(obs)
    state = _SHIFT_STATE[seat]
    if step == 0 or step < int(state.get("last_step", -1)):
        state = {"last_step": step, "shifts": []}
        _SHIFT_STATE[seat] = state
    state["last_step"] = step
    return state


def _repay_shift(obs, action, step):
    if not _PREEMPT_ENABLED:
        return action
    state = _shift_state(obs, step)
    shifts = state.get("shifts", [])
    
    remaining_shifts = []
    due_quantities = {}
    for shift in shifts:
        if shift["due_step"] == step:
            for item, qty in shift["due"].items():
                due_quantities[item] = due_quantities.get(item, 0) + qty
        else:
            remaining_shifts.append(shift)
            
    state["shifts"] = remaining_shifts
    
    if not due_quantities:
        return action
        
    market = []
    for raw in action.get("market", []) or []:
        order = list(raw)
        if len(order) >= 3 and order[0] == "SELL" and due_quantities.get(order[1], 0) > 0:
            item = order[1]
            requested = max(0, int(order[2]))
            reduction = min(requested, due_quantities[item])
            requested -= reduction
            due_quantities[item] -= reduction
            if requested <= 0:
                continue
            order[2] = requested
        market.append(order)
    action["market"] = market
    return action


def _future_sells(step):
    if step + 1 >= len(_ACTIONS):
        return {}
    result = {}
    for raw in (_ACTIONS[step + 1].get("market") or []):
        if len(raw) >= 3 and raw[0] == "SELL" and raw[1] in _PREMIUM:
            result[raw[1]] = result.get(raw[1], 0) + max(0, int(raw[2]))
    return result


def _preempt_shift(obs, action, step):
    if not _PREEMPT_ENABLED or not (_PREEMPT_START <= step < _PREEMPT_STOP):
        return action
    state = _shift_state(obs, step)
    if _clone_distance(obs) > _PREEMPT_MAX_CLONE_DISTANCE:
        return action
        
    market = list(action.get("market") or [])
    if len(market) >= 10:
        return action
        
    remaining = _projected_shed(obs, action)
    for raw in market:
        if len(raw) >= 3 and raw[0] == "SELL":
            item = raw[1]
            remaining[item] = max(0, int(remaining.get(item, 0) or 0) - max(0, int(raw[2])))
            
    prices = _get(_get(obs, "market", {}) or {}, "prices", {}) or {}
    
    # Preempt up to 2 steps ahead to frontrun standard clones
    for lookahead in (1, 2):
        future_step = step + lookahead
        if future_step >= len(_ACTIONS):
            continue
            
        future_sells = {}
        for raw in (_ACTIONS[future_step].get("market") or []):
            if len(raw) >= 3 and raw[0] == "SELL" and raw[1] in _PREMIUM:
                future_sells[raw[1]] = future_sells.get(raw[1], 0) + max(0, int(raw[2]))
                
        shifted = {}
        for item in _PREMIUM:
            future_quantity = max(0, int(future_sells.get(item, 0) or 0))
            if future_quantity < _PREEMPT_MIN_FUTURE_QUANTITY:
                continue
            base_price = float(_MARKET_PARAMS[item][0])
            if float(_get(prices, item, 0) or 0) < base_price * _PREEMPT_MIN_PRICE_RATIO:
                continue
            target = min(
                max(0, int(remaining.get(item, 0) or 0)),
                future_quantity,
                _PREEMPT_MAX_BATCH,
                max(1, int(round(future_quantity * _PREEMPT_FRACTION))),
            )
            if target <= 0 or len(market) >= 10:
                continue
                
            market.append(["SELL", item, target])
            remaining[item] = max(0, int(remaining.get(item, 0) or 0) - target)
            shifted[item] = target
            
        if shifted:
            state["shifts"].append({"due_step": future_step, "due": shifted})
            
    action["market"] = market[:10]
    return action"""

    new_preempt_funcs = """# --- C95 Preemption and Sale Splitting Logic ---

def _public_signature(farm):
    counts = {item: 0 for item in (
        "COW", "SHEEP", "GOOSE", "WHEAT", "CARROT", "TOMATO",
        "STRAWBERRY", "MELON", "PASTURE", "COOP", "WEED",
    )}
    for row in farm.get("tiles", []) or []:
        for tile in row or []:
            if not isinstance(tile, dict):
                continue
            for key in ("animal", "crop", "kind"):
                value = tile.get(key)
                if value in counts:
                    counts[value] += 1
                    break
    positions = [farm.get("farmer", [0, 0]), *(farm.get("hands", []) or [])]
    return (
        len(farm.get("hands", []) or []),
        tuple(sorted(farm.get("unlocked_quadrants", []) or [])),
        tuple(sorted(tuple(position) for position in positions)),
        tuple(counts[item] for item in sorted(counts)),
    )


def _signature_distance(left, right):
    distance = abs(left[0] - right[0])
    distance += 3 * abs(len(left[1]) - len(right[1]))
    distance += sum(abs(a - b) for a, b in zip(left[3], right[3]))
    if left[2] != right[2]:
        distance += 2
    return distance


def _update_clone_profile(obs, step):
    global _CLONE_CONFIDENCE
    if step not in (4, 24) and not (step >= 48 and step % 24 == 0):
        return
    farms = obs.get("farms", []) or []
    if len(farms) < 2:
        return
    player = int(obs.get("player", 0) or 0)
    distance = _signature_distance(
        _public_signature(farms[player]),
        _public_signature(farms[1 - player]),
    )
    if distance <= 1:
        _CLONE_CONFIDENCE = min(8, _CLONE_CONFIDENCE + 1)
    elif distance <= 4:
        _CLONE_CONFIDENCE = max(0, _CLONE_CONFIDENCE - 1)
    else:
        _CLONE_CONFIDENCE = max(0, _CLONE_CONFIDENCE - 3)


def _front_run(action, obs, step):
    if _CLONE_CONFIDENCE < 2 or _FRONT_RUN_HORIZON <= 0:
        return
    orders = list(action.get("market", []) or [])
    if len(orders) >= 10:
        return
    already = {}
    for order in orders:
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            already[order[1]] = already.get(order[1], 0) + max(0, int(order[2] or 0))
    planned = {}
    end = min(len(_ACTIONS), step + _FRONT_RUN_HORIZON + 1)
    for future_step in range(step + 1, end):
        distance = future_step - step
        for order in _ACTIONS[future_step].get("market", []) or []:
            if not (
                isinstance(order, list) and len(order) >= 3
                and order[0] == "SELL" and order[1] in _FRONT_RUN_ITEMS
            ):
                continue
            item = order[1]
            quantity = max(0, int(order[2] or 0))
            if item not in planned:
                planned[item] = [distance, quantity]
            else:
                planned[item][1] += quantity
    shed = (obs.get("private") or {}).get("shed") or {}
    prices = ((obs.get("market") or {}).get("prices") or {})
    choices = []
    for item, (distance, quantity) in planned.items():
        available = max(0, int(shed.get(item, 0) or 0) - already.get(item, 0))
        quantity = min(available, quantity)
        if quantity <= 0:
            continue
        price = float(prices.get(item, _BASE_PRICE[item]) or 0)
        priority = (
            price * quantity * _GLUT_WEIGHT[item]
            + (_FRONT_RUN_HORIZON + 1 - distance) * _BASE_PRICE[item]
        )
        choices.append((priority, item, quantity))
    if choices:
        _, item, quantity = max(choices)
        orders.append(["SELL", item, quantity])
        action["market"] = orders[:10]


def _c94_reset(obs, step):
    seat = 1 if int(obs.get("player", 0) or 0) == 1 else 0
    if step == 0 or step <= _C94_LAST[seat]:
        _C94_DEBT[seat] = {}
    _C94_LAST[seat] = step
    return seat


def _c94_repay(action, debt):
    if not debt:
        return action
    out = []
    for raw in action.get("market") or []:
        order = list(raw)
        if len(order) >= 3 and order[0] == "SELL" and debt.get(order[1], 0) > 0:
            item = order[1]
            quantity = max(0, int(order[2] or 0))
            reduction = min(quantity, debt[item])
            quantity -= reduction
            debt[item] -= reduction
            if quantity <= 0:
                continue
            order[2] = quantity
        out.append(order)
    action["market"] = out
    return action


def _c94_split(action, obs, step, debt_schedule):
    future_step = step + _C94_SPLIT_HORIZON
    if (
        not _C94_SPLIT_ITEMS
        or step < _C94_SPLIT_START
        or step >= _C94_SPLIT_STOP
        or future_step >= len(_ACTIONS)
    ):
        return action
    future = {}
    for order in _ACTIONS[future_step].get("market") or []:
        if len(order) >= 3 and order[0] == "SELL" and order[1] in _C94_SPLIT_ITEMS:
            future[order[1]] = future.get(order[1], 0) + max(0, int(order[2] or 0))
    if not future:
        return action
    market = list(action.get("market") or [])
    if len(market) >= 10:
        return action
    committed = {}
    for order in market:
        if len(order) >= 3 and order[0] == "SELL":
            committed[order[1]] = committed.get(order[1], 0) + max(0, int(order[2] or 0))
    shed = (obs.get("private") or {}).get("shed") or {}
    for item in _C94_SPLIT_ITEMS:
        if len(market) >= 10:
            break
        planned = future.get(item, 0)
        cap = int(_C94_SPLIT_CAPS.get(item, planned) or planned)
        available = max(0, int(shed.get(item, 0) or 0) - committed.get(item, 0))
        quantity = min(planned, cap, available)
        if quantity <= 0:
            continue
        market.append(["SELL", item, quantity])
        due = debt_schedule.setdefault(future_step, {})
        due[item] = due.get(item, 0) + quantity
    action["market"] = market
    return action"""

    assert old_preempt_funcs in code, "Preempt functions not found"
    code = code.replace(old_preempt_funcs, new_preempt_funcs)
    
    # 5. Replace inside agent(obs):
    old_agent_body = """        action = _weed_repair_action(obs, _copy_action(_ACTIONS[step]), step)
        action = _v17_feed_guard(obs, action, step)
        action = _v17_room_evac(obs, action, step)
        action = _repay_shift(obs, action, step)
        action = _rank_sell_slots(obs, action, None)
        action = _preempt_shift(obs, action, step)
        action = _v17_r5_counter(obs, action, step)"""

    new_agent_body = """        action = _weed_repair_action(obs, _copy_action(_ACTIONS[step]), step)
        action = _v17_feed_guard(obs, action, step)
        action = _v17_room_evac(obs, action, step)
        
        # 1. Update clone profile
        global _LAST_STEP
        if step == 0 or step <= _LAST_STEP:
            _LAST_STEP = -1
        _LAST_STEP = step
        _update_clone_profile(obs, step)
        
        # 2. Split repay
        seat = _c94_reset(obs, step)
        debt_schedule = _C94_DEBT[seat]
        due = debt_schedule.pop(step, {})
        action = _c94_repay(action, due)
        if due:
            carry = debt_schedule.setdefault(step + 1, {})
            for item, quantity in due.items():
                if quantity > 0:
                    carry[item] = carry.get(item, 0) + quantity
                    
        # 3. Split sales
        action = _c94_split(action, obs, step, debt_schedule)
        
        # 4. Premium front-run
        _front_run(action, obs, step)
        
        action = _v17_r5_counter(obs, action, step)"""

    assert old_agent_body in code, "Agent body not found"
    code = code.replace(old_agent_body, new_agent_body)
    
    combined_path.write_text(code, encoding="utf-8")
    print("Successfully built combined_agent.py (V18)")

if __name__ == "__main__":
    build_v18()
