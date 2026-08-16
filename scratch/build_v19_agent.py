from pathlib import Path

def build_v19():
    decoded_path = Path("/home/jaswanth/Kaggriculture/decoded_agent.py")
    lines = decoded_path.read_text(encoding="utf-8").splitlines()
    
    # 1. Update version tag
    for idx, line in enumerate(lines):
        if '__version__ =' in line:
            lines[idx] = '__version__ = "V19-super-combined-MoE"'
            break
            
    # 2. Add robust _step helper function
    start_copy = -1
    for idx, line in enumerate(lines):
        if 'def _copy_action(action):' in line:
            start_copy = idx
            break
    assert start_copy != -1, "_copy_action not found"
    
    new_step_lines = [
        'def _step(obs):',
        '    explicit = _get(obs, "step")',
        '    if explicit is not None:',
        '        return int(explicit or 0)',
        '    return int(_get(obs, "day", 0) or 0) * 24 + int(_get(obs, "hour", 0) or 0)',
        '',
        '',
        'def _copy_action(action):'
    ]
    lines[start_copy:start_copy+1] = new_step_lines
            
    # 3. Fix selector bug (order-independent dominated check)
    start_selector = -1
    end_selector = -1
    for idx, line in enumerate(lines):
        if 'if state.get("expert") is None and step >= _E279_DECISION_STEP:' in line:
            start_selector = idx
        if start_selector != -1 and 'state["expert"] = (' in line:
            end_selector = idx + 3
            break
            
    assert start_selector != -1 and end_selector != -1, "Selector logic bounds not found"
    
    new_selector_lines = [
        '    if state.get("expert") is None and step >= _E279_DECISION_STEP:',
        '        shops = tuple(state.get("shops") or ())',
        '        has_yarn = "YARN_STORE" in shops',
        '        has_ice_cream = "ICE_CREAM_SHOP" in shops',
        '        all_yarn = all(s == "YARN_STORE" for s in shops)',
        '        state["expert"] = (',
        '            "high" if (has_yarn and not has_ice_cream and not all_yarn) else "low"',
        '        )'
    ]
    
    lines[start_selector:end_selector] = new_selector_lines
    
    # 4. Update preemption variables
    start_vars = -1
    end_vars = -1
    for idx, line in enumerate(lines):
        if '_PREEMPT_ENABLED = False' in line:
            start_vars = idx
        if start_vars != -1 and '_PREMIUM = ("STRAWBERRY", "MELON", "MILK", "WOOL")' in line:
            end_vars = idx + 1
            break
            
    assert start_vars != -1 and end_vars != -1, "Preempt variables bounds not found"
    
    new_vars_lines = [
        '_PREEMPT_ENABLED = True',
        '_PREEMPT_FRACTION = 2.0',
        '_PREEMPT_MAX_BATCH = 30',
        '_PREEMPT_MIN_PRICE_RATIO = 0.0',
        '_PREEMPT_MIN_FUTURE_QUANTITY = 4',
        '_PREEMPT_START = 120',
        '_PREEMPT_STOP = 680',
        '_PREMIUM = ("STRAWBERRY", "MELON", "MILK", "WOOL")',
        '',
        '# --- V19 clone confidence variables ---',
        '_CLONE_CONFIDENCE = 0',
        '_LAST_STEP = -1'
    ]
    
    lines[start_vars:end_vars] = new_vars_lines
    
    # 5. Update _SHIFT_STATE definition
    start_shift_state = -1
    end_shift_state = -1
    for idx, line in enumerate(lines):
        if '_SHIFT_STATE = {' in line:
            start_shift_state = idx
        if start_shift_state != -1 and line.strip() == '}':
            end_shift_state = idx + 1
            break
            
    assert start_shift_state != -1 and end_shift_state != -1, "SHIFT_STATE bounds not found"
    
    new_shift_state_lines = [
        '_SHIFT_STATE = {',
        '    0: {"last_step": -1, "shifts": []},',
        '    1: {"last_step": -1, "shifts": []},',
        '}'
    ]
    
    lines[start_shift_state:end_shift_state] = new_shift_state_lines
    
    # 6. Replace preemption functions
    start_funcs = -1
    end_funcs = -1
    for idx, line in enumerate(lines):
        if 'def _shift_state(obs, step):' in line:
            start_funcs = idx
        if start_funcs != -1 and 'def _tile_at(farm, position):' in line:
            end_funcs = idx
            break
            
    assert start_funcs != -1 and end_funcs != -1, "Preempt functions bounds not found"
    
    new_funcs_lines = [
        'def _public_signature(farm):',
        '    counts = {item: 0 for item in (',
        '        "COW", "SHEEP", "GOOSE", "WHEAT", "CARROT", "TOMATO",',
        '        "STRAWBERRY", "MELON", "PASTURE", "COOP", "WEED",',
        '    )}',
        '    for row in farm.get("tiles", []) or []:',
        '        for tile in row or []:',
        '            if not isinstance(tile, dict):',
        '                continue',
        '            for key in ("animal", "crop", "kind"):',
        '                value = tile.get(key)',
        '                if value in counts:',
        '                    counts[value] += 1',
        '                    break',
        '    positions = [farm.get("farmer", [0, 0]), *(farm.get("hands", []) or [])]',
        '    return (',
        '        len(farm.get("hands", []) or []),',
        '        tuple(sorted(farm.get("unlocked_quadrants", []) or [])),',
        '        tuple(sorted(tuple(position) for position in positions)),',
        '        tuple(counts[item] for item in sorted(counts)),',
        '    )',
        '',
        '',
        'def _signature_distance(left, right):',
        '    distance = abs(left[0] - right[0])',
        '    distance += 3 * abs(len(left[1]) - len(right[1]))',
        '    distance += sum(abs(a - b) for a, b in zip(left[3], right[3]))',
        '    if left[2] != right[2]:',
        '        distance += 2',
        '    return distance',
        '',
        '',
        'def _update_clone_profile(obs, step):',
        '    global _CLONE_CONFIDENCE',
        '    if step not in (4, 24) and not (step >= 48 and step % 24 == 0):',
        '        return',
        '    farms = obs.get("farms", []) or []',
        '    if len(farms) < 2:',
        '        return',
        '    player = int(obs.get("player", 0) or 0)',
        '    distance = _signature_distance(',
        '        _public_signature(farms[player]),',
        '        _public_signature(farms[1 - player]),',
        '    )',
        '    if distance <= 1:',
        '        _CLONE_CONFIDENCE = min(8, _CLONE_CONFIDENCE + 1)',
        '    elif distance <= 4:',
        '        _CLONE_CONFIDENCE = max(0, _CLONE_CONFIDENCE - 1)',
        '    else:',
        '        _CLONE_CONFIDENCE = max(0, _CLONE_CONFIDENCE - 3)',
        '',
        '',
        'def _shift_state(obs, step):',
        '    seat = _seat(obs)',
        '    state = _SHIFT_STATE[seat]',
        '    if step == 0 or step < int(state.get("last_step", -1)):',
        '        state = {"last_step": step, "shifts": []}',
        '        _SHIFT_STATE[seat] = state',
        '    state["last_step"] = step',
        '    return state',
        '',
        '',
        'def _repay_shift(obs, action, step):',
        '    if not _PREEMPT_ENABLED:',
        '        return action',
        '    state = _shift_state(obs, step)',
        '    shifts = state.get("shifts", [])',
        '    ',
        '    remaining_shifts = []',
        '    due_quantities = {}',
        '    for shift in shifts:',
        '        if shift["due_step"] == step:',
        '            for item, qty in shift["due"].items():',
        '                due_quantities[item] = due_quantities.get(item, 0) + qty',
        '        else:',
        '            remaining_shifts.append(shift)',
        '            ',
        '    state["shifts"] = remaining_shifts',
        '    ',
        '    if not due_quantities:',
        '        return action',
        '    ',
        '    market = []',
        '    for raw in action.get("market", []) or []:',
        '        order = list(raw)',
        '        if len(order) >= 3 and order[0] == "SELL" and due_quantities.get(order[1], 0) > 0:',
        '            item = order[1]',
        '            requested = max(0, int(order[2]))',
        '            reduction = min(requested, due_quantities[item])',
        '            requested -= reduction',
        '            due_quantities[item] -= reduction',
        '            if requested <= 0:',
        '                continue',
        '            order[2] = requested',
        '        market.append(order)',
        '    action["market"] = market',
        '    return action',
        '',
        '',
        'def _preempt_shift(obs, action, step):',
        '    if not _PREEMPT_ENABLED or not (_PREEMPT_START <= step < _PREEMPT_STOP):',
        '        return action',
        '    state = _shift_state(obs, step)',
        '    ',
        '    # Use clone confidence gate',
        '    if _CLONE_CONFIDENCE < 2:',
        '        return action',
        '    ',
        '    market = list(action.get("market") or [])',
        '    if len(market) >= 10:',
        '        return action',
        '    ',
        '    remaining = _projected_shed(obs, action)',
        '    for raw in market:',
        '        if len(raw) >= 3 and raw[0] == "SELL":',
        '            item = raw[1]',
        '            remaining[item] = max(0, int(remaining.get(item, 0) or 0) - max(0, int(raw[2])))',
        '    ',
        '    prices = _get(_get(obs, "market", {}) or {}, "prices", {}) or {}',
        '    ',
        '    # Preempt up to 2 steps ahead to frontrun standard clones',
        '    for lookahead in (1, 2):',
        '        future_step = step + lookahead',
        '        if future_step >= len(_ACTIONS):',
        '            continue',
        '        ',
        '        future_sells = {}',
        '        for raw in (_ACTIONS[future_step].get("market") or []):',
        '            if len(raw) >= 3 and raw[0] == "SELL" and raw[1] in _PREMIUM:',
        '                future_sells[raw[1]] = future_sells.get(raw[1], 0) + max(0, int(raw[2]))',
        '        ',
        '        shifted = {}',
        '        for item in _PREMIUM:',
        '            future_quantity = max(0, int(future_sells.get(item, 0) or 0))',
        '            if future_quantity < _PREEMPT_MIN_FUTURE_QUANTITY:',
        '                continue',
        '            base_price = float(_MARKET_PARAMS[item][0])',
        '            if float(_get(prices, item, 0) or 0) < base_price * _PREEMPT_MIN_PRICE_RATIO:',
        '                continue',
        '            target = min(',
        '                max(0, int(remaining.get(item, 0) or 0)),',
        '                future_quantity,',
        '                _PREEMPT_MAX_BATCH,',
        '                max(1, int(round(future_quantity * _PREEMPT_FRACTION))),',
        '            )',
        '            if target <= 0 or len(market) >= 10:',
        '                continue',
        '            ',
        '            market.append(["SELL", item, target])',
        '            remaining[item] = max(0, int(remaining.get(item, 0) or 0) - target)',
        '            shifted[item] = target',
        '        ',
        '        if shifted:',
        '            state["shifts"].append({"due_step": future_step, "due": shifted})',
        '    ',
        '    action["market"] = market[:10]',
        '    return action',
        ''
    ]
    
    lines[start_funcs:end_funcs] = new_funcs_lines
    
    # 7. Update agent(obs) implementation
    start_agent_body = -1
    end_agent_body = -1
    for idx, line in enumerate(lines):
        if 'def agent(obs):' in line:
            start_agent_body = idx + 1
        if start_agent_body != -1 and 'action = _v17_room_guard(obs, action, step)' in line:
            end_agent_body = idx
            break
            
    assert start_agent_body != -1 and end_agent_body != -1, "Agent body bounds not found"
    
    new_agent_body_lines = [
        '    try:',
        '        step = min(max(0, _step(obs)), len(_ACTIONS) - 1)',
        '        action = _weed_repair_action(obs, _copy_action(_ACTIONS[step]), step)',
        '        action = _v17_feed_guard(obs, action, step)',
        '        action = _v17_room_evac(obs, action, step)',
        '        ',
        '        # Update clone confidence',
        '        global _LAST_STEP',
        '        if step == 0 or step <= _LAST_STEP:',
        '            _LAST_STEP = -1',
        '        _LAST_STEP = step',
        '        _update_clone_profile(obs, step)',
        '        ',
        '        action = _repay_shift(obs, action, step)',
        '        action = _preempt_shift(obs, action, step)',
        '        action = _v17_r5_counter(obs, action, step)',
        '        action = _v17_md_counter(obs, action, step)'
    ]
    
    lines[start_agent_body:end_agent_body] = new_agent_body_lines
    
    # 8. Update _e279_step to call _step
    start_e279_step = -1
    end_e279_step = -1
    for idx, line in enumerate(lines):
        if 'def _e279_step(obs):' in line:
            start_e279_step = idx
        if start_e279_step != -1 and 'return int(_get(obs, "day", 0) or 0) * 24 + int(_get(obs, "hour", 0) or 0)' in line:
            end_e279_step = idx + 1
            break
            
    assert start_e279_step != -1 and end_e279_step != -1, "_e279_step bounds not found"
    
    new_e279_step_lines = [
        'def _e279_step(obs):',
        '    return _step(obs)'
    ]
    lines[start_e279_step:end_e279_step] = new_e279_step_lines
    
    # Save the file as combined_agent.py
    Path("/home/jaswanth/Kaggriculture/combined_agent.py").write_text('\n'.join(lines), encoding="utf-8")
    print("Successfully built clean combined_agent.py (V19)")

if __name__ == "__main__":
    build_v19()
