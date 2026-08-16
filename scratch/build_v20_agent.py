from pathlib import Path

def build_v20():
    decoded_path = Path("/home/jaswanth/Kaggriculture/decoded_agent.py")
    lines = decoded_path.read_text(encoding="utf-8").splitlines()

    # 1. Version tag
    for idx, line in enumerate(lines):
        if '__version__ =' in line:
            lines[idx] = '__version__ = "V20-super-combined-MoE"'
            break

    # 2. Insert _step() helper before _copy_action
    start_copy = next(i for i, l in enumerate(lines) if 'def _copy_action(action):' in l)
    lines[start_copy:start_copy+1] = [
        'def _step(obs):',
        '    explicit = _get(obs, "step")',
        '    if explicit is not None:',
        '        return int(explicit or 0)',
        '    return int(_get(obs, "day", 0) or 0) * 24 + int(_get(obs, "hour", 0) or 0)',
        '',
        '',
        'def _copy_action(action):'
    ]

    # 3. Fix selector bug
    start_selector = next(i for i, l in enumerate(lines) if 'if state.get("expert") is None and step >= _E279_DECISION_STEP:' in l)
    end_selector = next(i for i, l in enumerate(lines[start_selector:], start_selector) if 'state["expert"] = (' in l) + 3
    lines[start_selector:end_selector] = [
        '    if state.get("expert") is None and step >= _E279_DECISION_STEP:',
        '        shops = tuple(state.get("shops") or ())',
        '        has_yarn = "YARN_STORE" in shops',
        '        has_ice_cream = "ICE_CREAM_SHOP" in shops',
        '        all_yarn = all(s == "YARN_STORE" for s in shops)',
        '        state["expert"] = (',
        '            "high" if (has_yarn and not has_ice_cream and not all_yarn) else "low"',
        '        )'
    ]

    # 4. Preemption + clone confidence variables
    start_vars = next(i for i, l in enumerate(lines) if '_PREEMPT_ENABLED = False' in l)
    end_vars = next(i for i, l in enumerate(lines[start_vars:], start_vars) if '_PREMIUM = ("STRAWBERRY", "MELON", "MILK", "WOOL")' in l) + 1
    lines[start_vars:end_vars] = [
        '_PREEMPT_ENABLED = True',
        '_PREEMPT_FRACTION = 2.0',
        '_PREEMPT_MAX_BATCH = 30',
        '_PREEMPT_MIN_PRICE_RATIO = 0.0',
        '_PREEMPT_MIN_FUTURE_QUANTITY = 4',
        '_PREEMPT_START = 120',
        '_PREEMPT_STOP = 680',
        '_PREMIUM = ("STRAWBERRY", "MELON", "MILK", "WOOL")',
        '',
        '# V20 clone confidence state',
        '_CLONE_CONFIDENCE = 0',
        '_LAST_STEP = -1',
    ]

    # 5. _SHIFT_STATE definition
    start_ss = next(i for i, l in enumerate(lines) if '_SHIFT_STATE = {' in l)
    end_ss = next(i for i, l in enumerate(lines[start_ss:], start_ss) if l.strip() == '}') + 1
    lines[start_ss:end_ss] = [
        '_SHIFT_STATE = {',
        '    0: {"last_step": -1, "shifts": []},',
        '    1: {"last_step": -1, "shifts": []},',
        '}',
    ]

    # 6. Replace preemption + clone functions block
    start_funcs = next(i for i, l in enumerate(lines) if 'def _shift_state(obs, step):' in l)
    end_funcs = next(i for i, l in enumerate(lines[start_funcs:], start_funcs) if 'def _tile_at(farm, position):' in l)
    lines[start_funcs:end_funcs] = [
        'def _tile_value(tile):',
        '    """Get tile dict regardless of Struct vs dict type."""',
        '    if tile is None or tile == "LOCKED":',
        '        return None',
        '    try:',
        '        return tile if isinstance(tile, dict) else {k: getattr(tile, k) for k in ("animal", "crop", "kind") if hasattr(tile, k)}',
        '    except Exception:',
        '        return None',
        '',
        '',
        'def _public_signature(farm):',
        '    counts = {item: 0 for item in (',
        '        "COW", "SHEEP", "GOOSE", "WHEAT", "CARROT", "TOMATO",',
        '        "STRAWBERRY", "MELON", "PASTURE", "COOP", "WEED",',
        '    )}',
        '    tiles = farm.get("tiles") if isinstance(farm, dict) else getattr(farm, "tiles", None) or []',
        '    for row in tiles or []:',
        '        for raw_tile in row or []:',
        '            td = _tile_value(raw_tile)',
        '            if td is None:',
        '                continue',
        '            for key in ("animal", "crop", "kind"):',
        '                value = td.get(key)',
        '                if value in counts:',
        '                    counts[value] += 1',
        '                    break',
        '    # Include shed seed counts in signature (private but visible to self)',
        '    private = farm.get("private") if isinstance(farm, dict) else getattr(farm, "private", None)',
        '    seeds = {}',
        '    if private is not None:',
        '        seeds = private.get("seeds") if isinstance(private, dict) else getattr(private, "seeds", {}) or {}',
        '    positions = []',
        '    farmer = farm.get("farmer") if isinstance(farm, dict) else getattr(farm, "farmer", [0,0])',
        '    hands = farm.get("hands") if isinstance(farm, dict) else getattr(farm, "hands", []) or []',
        '    positions = [farmer, *(hands or [])]',
        '    return (',
        '        len(hands or []),',
        '        tuple(sorted(farm.get("unlocked_quadrants") if isinstance(farm, dict) else getattr(farm, "unlocked_quadrants", []) or [])),',
        '        tuple(sorted(tuple(p) for p in positions)),',
        '        tuple(counts[item] for item in sorted(counts)),',
        '        int(seeds.get("CARROT", 0) if isinstance(seeds, dict) else getattr(seeds, "CARROT", 0) or 0),',
        '    )',
        '',
        '',
        'def _signature_distance(left, right):',
        '    distance = abs(left[0] - right[0])',
        '    distance += 3 * abs(len(left[1]) - len(right[1]))',
        '    distance += sum(abs(a - b) for a, b in zip(left[3], right[3]))',
        '    if left[2] != right[2]:',
        '        distance += 2',
        '    # Seed count difference',
        '    distance += abs(left[4] - right[4])',
        '    return distance',
        '',
        '',
        'def _update_clone_profile(obs, step):',
        '    global _CLONE_CONFIDENCE',
        '    if step not in (4, 24) and not (step >= 48 and step % 24 == 0):',
        '        return',
        '    farms = obs.get("farms", []) if isinstance(obs, dict) else getattr(obs, "farms", []) or []',
        '    if len(farms) < 2:',
        '        return',
        '    player = int((obs.get("player") if isinstance(obs, dict) else getattr(obs, "player", 0)) or 0)',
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
        '    remaining_shifts = []',
        '    due_quantities = {}',
        '    for shift in shifts:',
        '        if shift["due_step"] == step:',
        '            for item, qty in shift["due"].items():',
        '                due_quantities[item] = due_quantities.get(item, 0) + qty',
        '        else:',
        '            remaining_shifts.append(shift)',
        '    state["shifts"] = remaining_shifts',
        '    if not due_quantities:',
        '        return action',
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
        '    if _CLONE_CONFIDENCE < 2:',
        '        return action',
        '    market = list(action.get("market") or [])',
        '    if len(market) >= 10:',
        '        return action',
        '    remaining = _projected_shed(obs, action)',
        '    for raw in market:',
        '        if len(raw) >= 3 and raw[0] == "SELL":',
        '            item = raw[1]',
        '            remaining[item] = max(0, int(remaining.get(item, 0) or 0) - max(0, int(raw[2])))',
        '    prices = _get(_get(obs, "market", {}) or {}, "prices", {}) or {}',
        '    for lookahead in (1, 2):',
        '        future_step = step + lookahead',
        '        if future_step >= len(_ACTIONS):',
        '            continue',
        '        future_sells = {}',
        '        for raw in (_ACTIONS[future_step].get("market") or []):',
        '            if len(raw) >= 3 and raw[0] == "SELL" and raw[1] in _PREMIUM:',
        '                future_sells[raw[1]] = future_sells.get(raw[1], 0) + max(0, int(raw[2]))',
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
        '            market.append(["SELL", item, target])',
        '            remaining[item] = max(0, int(remaining.get(item, 0) or 0) - target)',
        '            shifted[item] = target',
        '        if shifted:',
        '            state["shifts"].append({"due_step": future_step, "due": shifted})',
        '    action["market"] = market[:10]',
        '    return action',
        '',
    ]

    # 7. Update _e279_step to call _step
    start_e279 = next(i for i, l in enumerate(lines) if 'def _e279_step(obs):' in l)
    end_e279 = next(i for i, l in enumerate(lines[start_e279:], start_e279) if 'return int(_get(obs, "day", 0) or 0) * 24 + int(_get(obs, "hour", 0) or 0)' in l) + 1
    lines[start_e279:end_e279] = [
        'def _e279_step(obs):',
        '    return _step(obs)',
    ]

    # 8. Patch agent() body — always-on preemption (confidence hardcoded to 2)
    start_body = next(i for i, l in enumerate(lines) if 'def agent(obs):' in l) + 1
    end_body = next(i for i, l in enumerate(lines[start_body:], start_body) if 'action = _v17_room_guard(obs, action, step)' in l)
    lines[start_body:end_body] = [
        '    try:',
        '        step = min(max(0, _step(obs)), len(_ACTIONS) - 1)',
        '        action = _weed_repair_action(obs, _copy_action(_ACTIONS[step]), step)',
        '        action = _v17_feed_guard(obs, action, step)',
        '        action = _v17_room_evac(obs, action, step)',
        '        ',
        '        global _CLONE_CONFIDENCE, _LAST_STEP',
        '        if step == 0 or step <= _LAST_STEP:',
        '            _LAST_STEP = -1',
        '            _CLONE_CONFIDENCE = 2  # Always-on preemption',
        '        _LAST_STEP = step',
        '        _update_clone_profile(obs, step)',
        '        # Ensure preemption is always active',
        '        if _CLONE_CONFIDENCE < 2:',
        '            _CLONE_CONFIDENCE = 2',
        '        ',
        '        action = _repay_shift(obs, action, step)',
        '        action = _preempt_shift(obs, action, step)',
        '        action = _v17_r5_counter(obs, action, step)',
        '        action = _v17_md_counter(obs, action, step)',
        '        action = _v17_room_guard(obs, action, step)',
        '        action = _terminal_liquidation(obs, action, step)',
        '        return _align_hands(action, obs)',
    ]

    Path("/home/jaswanth/Kaggriculture/combined_agent.py").write_text('\n'.join(lines), encoding="utf-8")
    print("V20 built successfully!")

if __name__ == "__main__":
    build_v20()
