"""RL METHOD / RL MODELS - V1 baseline agent for Kaggriculture.

This is NOT a trained deep-RL policy (no gradient-based training happened
here). It is a hand-built greedy "value model" baseline that follows the
decomposition described in the team's reference framing:

    Predictions -> Candidate Actions -> Value Model -> Planner -> Action

Concretely, each turn it:
  1. Estimates an approximate expected-profit-per-day for every plantable
     crop and every raisable animal, given the known growth/yield table and
     the *current* market sell price (this stands in for "price forecasting"
     + "value estimation": Q(state, action) ~= expected $/day starting now).
  2. Ranks crops by that estimate ("task ranking") and commits to growing
     the best 1-2 crops for the rest of the current day; separately picks
     the single best-value animal to raise.
  3. Runs a simple per-unit planner: every farmer/hand independently
     harvests ready tiles, waters thirsty tiles, clears weeds, or plants
     empty tiles with the chosen crop, walking toward the nearest such tile
     otherwise. One unit is dedicated to tending animals once we have
     enough hands to spare it (buy/build/place/feed/harvest/care).
  4. Buys seed and land to keep expanding capacity, hires extra hands as
     land grows, and sells the shed every turn (reserving enough wheat to
     keep animals fed rather than selling it out from under them).
  5. Won't plant a crop that can't reach first_yield_day before the season
     ends (endgame awareness), so it stops wasting seed money late-game.

Deliberately out of scope for V1 (left for a future iteration): fertilizer,
opponent-aware play, and staggering shed sales to avoid crashing
premium-good prices. See RL_MODELS/README.md for the roadmap.

Tested locally against the kaggle_environments "kaggriculture" env's builtin
"random" and "starter" agents, and against this repo's tuned submission.py
(see test_rl_agent.py in this folder).
"""

import copy

# --- Crop / animal tables (mirror kaggriculture.py's CROPS/ANIMALS; duplicated
# here because a Kaggle submission must be self-contained). ---
CROPS = {
    "WHEAT":      {"seed": 10,  "first_yield_day": 2,  "max_yield_day": 4,  "interval": 0, "max_yield": 6, "ongoing": False, "base_price": 25},
    "CARROT":     {"seed": 20,  "first_yield_day": 2,  "max_yield_day": 3,  "interval": 0, "max_yield": 4, "ongoing": False, "base_price": 35},
    "TOMATO":     {"seed": 50,  "first_yield_day": 8,  "max_yield_day": 8,  "interval": 1, "max_yield": 4, "ongoing": True,  "base_price": 60},
    "STRAWBERRY": {"seed": 100, "first_yield_day": 10, "max_yield_day": 10, "interval": 2, "max_yield": 4, "ongoing": True,  "base_price": 120},
    "MELON":      {"seed": 80,  "first_yield_day": 10, "max_yield_day": 12, "interval": 0, "max_yield": 6, "ongoing": False, "base_price": 250},
}
ANIMALS = {
    "GOOSE": {"cost": 300, "structure": "COOP",    "first_yield_day": 4, "interval": 1, "max_held": 4, "product": "EGG",  "base_price": 50},
    "COW":   {"cost": 400, "structure": "PASTURE", "first_yield_day": 8, "interval": 2, "max_held": 6, "product": "MILK", "base_price": 160},
    "SHEEP": {"cost": 500, "structure": "PASTURE", "first_yield_day": 6, "interval": 3, "max_held": 6, "product": "WOOL", "base_price": 200},
}
LAND_ORDER = ["NE", "SW", "SE"]
LAND_PRICES = [1000, 2000, 4000]

# How many of the top-ranked crops to actively grow at once. Spreading across
# 2 crops avoids dumping everything on one crop and crashing its own price.
_TOP_N_CROPS = 2
# Seed buffer to keep on hand per active crop.
_SEED_BUFFER = 6
# Re-rank crops once per in-game day (24 turns) rather than every turn, so we
# don't thrash between crops turn-to-turn.
_TURNS_PER_DAY = 24
# How many concurrently-growing tiles a single crop-tending unit can
# realistically water every single day (travel + action cost) without some
# falling behind and turning into weeds. Tuned empirically -- an earlier
# version with no cap planted more tiles than one farmer could reach daily,
# and most died as weeds before ever being harvested (see
# RL_MODELS/README.md "V0 lessons learned").
_MAX_TILES_PER_UNIT = 2
# Base hired-hand target before any land has been bought.
_BASE_TARGET_HANDS = 2
# Extra hands to target per additional quadrant of land owned, since more
# land means more tiles that need daily watering.
_HANDS_PER_EXTRA_QUADRANT = 2
# Hard cap on hired hands/day -- fib hiring cost grows quickly, and there's
# a limit to how many units can usefully be routed around one farm anyway.
_MAX_TARGET_HANDS = 10
# How many animals to keep at once. Kept small in V1 -- one dedicated unit
# handles all of them (buy/build/place/feed/harvest/care), and each extra
# animal is another FEED that has to happen every single day without fail.
_TARGET_ANIMALS = 3
# Season length, used for endgame awareness (don't plant a crop that can't
# mature before the season ends). Read from `configuration.episodeSteps`
# when available; falls back to the competition default (30 days).
_DEFAULT_TOTAL_DAYS = 30

_STATE = {
    0: {"active_crops": [], "active_animal": None, "last_day": -1},
    1: {"active_crops": [], "active_animal": None, "last_day": -1},
}


def _get(obj, key, default=None):
    """obs / farm entries may be dicts or a Struct-like object; support both."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    getter = getattr(obj, "get", None)
    if callable(getter):
        return getter(key, default)
    return getattr(obj, key, default)


def _crop_value_per_day(crop, price):
    """Rough expected $/day if we plant+tend this crop starting now.

    Not a rigorous simulation of the price-impact curve -- just a greedy
    point estimate at the current price, per the "value estimation" step of
    the decomposition. Good enough to rank crops against each other.
    """
    c = CROPS[crop]
    if c["ongoing"]:
        cycles = c["max_yield"]
        span_days = max(1, c["max_yield_day"] + (cycles - 1) * max(1, c["interval"]))
        revenue = price * cycles
    else:
        # Conservative: assume ~70% of the fertilizer-free max yield, since
        # V0/V1 doesn't fertilize.
        est_units = c["max_yield"] * 0.7
        span_days = max(1, c["max_yield_day"] + 1)
        revenue = price * est_units
    return (revenue - c["seed"]) / span_days


def _animal_value_per_day(animal, price):
    """Steady-state $/day once producing, minus the upfront cost amortized
    over a rough 20-day payback horizon -- crude, but enough to rank the 3
    animals against each other and against crops."""
    a = ANIMALS[animal]
    per_cycle_days = max(1, a["interval"])
    steady_state = price / per_cycle_days
    return steady_state - a["cost"] / 20.0


def _fib(n):
    a, b = 1, 1
    for _ in range(max(0, n)):
        a, b = b, a + b
    return a


def _crop_can_still_mature(crop, day, total_days):
    """Endgame awareness: don't plant a crop that won't reach first_yield_day
    before the season ends -- that just burns the seed cost for nothing.
    Leaves a 1-day safety margin so there's still a turn left to harvest."""
    return day + CROPS[crop]["first_yield_day"] < total_days


def _rank_crops(prices, day, total_days):
    scored = []
    for crop, c in CROPS.items():
        if not _crop_can_still_mature(crop, day, total_days):
            continue
        price = prices.get(crop, c["base_price"]) or c["base_price"]
        scored.append((crop, _crop_value_per_day(crop, price)))
    scored.sort(key=lambda item: item[1], reverse=True)
    return [crop for crop, _score in scored]


def _rank_animals(prices, day, total_days):
    scored = []
    for animal, a in ANIMALS.items():
        if day + a["first_yield_day"] >= total_days:
            continue
        price = prices.get(a["product"], a["base_price"]) or a["base_price"]
        scored.append((animal, _animal_value_per_day(animal, price)))
    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[0][0] if scored else None


def _tile_is_harvestable(tile, day):
    """A plant only actually harvests once it reaches first_yield_day; before
    that HARVEST is a silent no-op even though yield_units already shows a
    banked value of 1. (Found by testing against the real engine -- see
    RL_MODELS/README.md "V0 lessons learned".)"""
    if not (isinstance(tile, dict) and tile.get("kind") == "PLANT"):
        return False
    if int(tile.get("yield_units", 0) or 0) <= 0:
        return False
    crop_data = CROPS.get(tile.get("crop"))
    if not crop_data:
        return False
    return (day - int(tile.get("planted_day", 0) or 0)) >= crop_data["first_yield_day"]


def _tile_needs_water(tile):
    return isinstance(tile, dict) and tile.get("kind") == "PLANT" and not tile.get("watered_today", False)


def _tile_is_empty(tile):
    return tile is None


def _tile_is_weed(tile):
    return isinstance(tile, dict) and tile.get("kind") == "WEED"


def _find_nearest(tiles, pos, predicate, claimed):
    px, py = pos
    best = None
    best_dist = None
    for y, row in enumerate(tiles):
        for x, tile in enumerate(row):
            if (x, y) in claimed:
                continue
            if not predicate(tile):
                continue
            dist = abs(x - px) + abs(y - py)
            if best_dist is None or dist < best_dist:
                best_dist = dist
                best = (x, y)
    return best


def _step_toward(pos, target):
    px, py = pos
    tx, ty = target
    dx, dy = tx - px, ty - py
    if dx == 0 and dy == 0:
        return None
    if abs(dx) >= abs(dy):
        return "EAST" if dx > 0 else "WEST"
    return "SOUTH" if dy > 0 else "NORTH"


def _shed_tiles(board_size):
    half = board_size // 2
    return [(half - 1, half - 1), (half, half - 1), (half - 1, half), (half, half)]


def _nearest_shed_tile(pos, board_size):
    px, py = pos
    tiles = _shed_tiles(board_size)
    return min(tiles, key=lambda t: abs(t[0] - px) + abs(t[1] - py))


def _is_shed_adjacent(pos, board_size):
    return tuple(pos) in set(_shed_tiles(board_size))


# --------------------------------------------------------------------------
# Crop/weed/harvest planner -- runs for every unit NOT dedicated to animals.
# --------------------------------------------------------------------------

def _decide_unit(pos, tiles, active_crops, seeds, claimed, can_plant_more, day):
    x, y = pos
    tile = tiles[y][x] if 0 <= y < len(tiles) and 0 <= x < len(tiles[0]) else None
    harvestable = lambda t: _tile_is_harvestable(t, day)  # noqa: E731

    if harvestable(tile):
        return ["HARVEST"], None
    if _tile_needs_water(tile):
        return ["WATER"], None
    if _tile_is_weed(tile):
        return ["DIG"], None
    if _tile_is_empty(tile) and can_plant_more:
        for crop in active_crops:
            if seeds.get(crop, 0) > 0:
                return ["PLANT", crop], None

    # Nothing to do here -- find the nearest useful tile.
    target = _find_nearest(tiles, pos, harvestable, claimed)
    if target is None:
        target = _find_nearest(tiles, pos, _tile_needs_water, claimed)
    if target is None:
        # Weeds are dead space until dug -- worth reclaiming even before
        # planting, since a cleared tile becomes plantable next turn.
        target = _find_nearest(tiles, pos, _tile_is_weed, claimed)
    if target is None and can_plant_more and any(seeds.get(c, 0) > 0 for c in active_crops):
        target = _find_nearest(tiles, pos, _tile_is_empty, claimed)

    if target is None:
        return ["PASS"], None

    direction = _step_toward(pos, target)
    return ([direction] if direction else ["PASS"]), target


def _count_own_plants(tiles):
    count = 0
    for row in tiles:
        for tile in row:
            if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                count += 1
    return count


# --------------------------------------------------------------------------
# Animal planner -- runs for exactly one dedicated unit (once we have spare
# hands). Handles the whole lifecycle: pick up a bought animal from the
# shed, build a structure if needed, place the animal, then every day
# after: fetch wheat, feed, harvest, care, collect fertilizer.
# --------------------------------------------------------------------------

def _find_structure(tiles, kind, needs_animal, claimed):
    """Nearest (x, y) of a structure of `kind`, either occupied or not."""
    best = None
    for y, row in enumerate(tiles):
        for x, tile in enumerate(row):
            if (x, y) in claimed:
                continue
            if not (isinstance(tile, dict) and tile.get("kind") == kind):
                continue
            has_animal = "animal" in tile
            if needs_animal and not has_animal:
                continue
            if not needs_animal and has_animal:
                continue
            best = (x, y)
            return best  # any match is fine; structures are interchangeable
    return best


def _decide_animal_unit(pos, tiles, inventory, shed, active_animal, board_size, claimed):
    if active_animal is None:
        return ["PASS"], None

    a = ANIMALS[active_animal]
    structure_kind = a["structure"]
    x, y = pos
    tile = tiles[y][x] if 0 <= y < len(tiles) and 0 <= x < len(tiles[0]) else None
    inv_animal = int(inventory.get(active_animal, 0) or 0)
    inv_wheat = int(inventory.get("WHEAT", 0) or 0)

    on_occupied_structure = (
        isinstance(tile, dict) and tile.get("kind") == structure_kind and "animal" in tile
    )
    if on_occupied_structure:
        if int(tile.get("yield_units", 0) or 0) > 0:
            return ["HARVEST"], None
        if not tile.get("fed_today", False):
            if inv_wheat > 0:
                return ["FEED"], None
            # else: need to go get wheat first -- fall through to movement.
        elif not tile.get("cared_today", False):
            return ["CARE"], None
        elif tile.get("fertilizer_available", False):
            return ["COLLECT_FERTILIZER"], None

    # Carrying a bought animal that needs a home.
    if inv_animal > 0:
        empty_structure = _find_structure(tiles, structure_kind, False, claimed)
        if empty_structure is not None:
            if tuple(pos) == empty_structure:
                return ["PLACE", active_animal], None
            direction = _step_toward(pos, empty_structure)
            return ([direction] if direction else ["PASS"]), empty_structure
        # No structure yet -- build one on an empty tile.
        if tile is None:
            return [f"BUILD_{ 'COOP' if structure_kind == 'COOP' else 'PASTURE' }"], None
        empty_tile = _find_nearest(tiles, pos, _tile_is_empty, claimed)
        if empty_tile is not None:
            direction = _step_toward(pos, empty_tile)
            return ([direction] if direction else ["PASS"]), empty_tile
        return ["PASS"], None

    # Does any placed animal need wheat right now?
    occupied = _find_structure(tiles, structure_kind, True, claimed)
    needs_feed = False
    if occupied is not None:
        ox, oy = occupied
        occ_tile = tiles[oy][ox]
        needs_feed = isinstance(occ_tile, dict) and not occ_tile.get("fed_today", False)

    if needs_feed and inv_wheat <= 0:
        if _is_shed_adjacent(pos, board_size):
            if int(shed.get("WHEAT", 0) or 0) > 0:
                return ["PICKUP", "WHEAT", _TARGET_ANIMALS], None
            return ["PASS"], None
        target = _nearest_shed_tile(pos, board_size)
        direction = _step_toward(pos, target)
        return ([direction] if direction else ["PASS"]), None

    if needs_feed and inv_wheat > 0:
        if occupied is not None:
            if tuple(pos) == occupied:
                return ["FEED"], None
            direction = _step_toward(pos, occupied)
            return ([direction] if direction else ["PASS"]), occupied

    # Is there a bought-but-unplaced animal waiting in the shed?
    if int(shed.get(active_animal, 0) or 0) > 0:
        if _is_shed_adjacent(pos, board_size):
            return ["PICKUP", active_animal, 1], None
        target = _nearest_shed_tile(pos, board_size)
        direction = _step_toward(pos, target)
        return ([direction] if direction else ["PASS"]), None

    # Anything ready to harvest/care/collect on an existing structure?
    ready = _find_structure(tiles, structure_kind, True, claimed)
    if ready is not None:
        rx, ry = ready
        ready_tile = tiles[ry][rx]
        if int(ready_tile.get("yield_units", 0) or 0) > 0 or not ready_tile.get("cared_today", False) or ready_tile.get("fertilizer_available", False):
            if tuple(pos) == ready:
                if int(ready_tile.get("yield_units", 0) or 0) > 0:
                    return ["HARVEST"], None
                if not ready_tile.get("cared_today", False):
                    return ["CARE"], None
                return ["COLLECT_FERTILIZER"], None
            direction = _step_toward(pos, ready)
            return ([direction] if direction else ["PASS"]), ready

    return ["PASS"], None


def _core_agent(obs, configuration=None):
    total_days = _DEFAULT_TOTAL_DAYS
    if configuration is not None:
        episode_steps = _get(configuration, "episodeSteps", None)
        turns_per_day = _get(configuration, "turnsPerDay", _TURNS_PER_DAY) or _TURNS_PER_DAY
        if episode_steps:
            total_days = max(1, int(episode_steps) // int(turns_per_day))

    player = int(_get(obs, "player", 0) or 0)
    farms = list(_get(obs, "farms", []) or [])
    if not farms or player >= len(farms):
        return {"farmer": ["PASS"], "hands": [], "market": []}
    farm = farms[player]
    private = _get(obs, "private", {}) or {}
    market = _get(obs, "market", {}) or {}
    prices = dict(_get(market, "prices", {}) or {})
    seeds = dict(_get(private, "seeds", {}) or {})
    shed = dict(_get(private, "shed", {}) or {})
    inventories = list(_get(private, "inventories", []) or [])
    tiles = list(_get(farm, "tiles", []) or [])
    board_size = len(tiles) or 10
    money = float(_get(farm, "money", 0) or 0)
    unlocked_quadrants = list(_get(farm, "unlocked_quadrants", []) or [])
    n_extra_land = max(0, len(unlocked_quadrants) - 1)

    day = int(_get(obs, "day", 0) or 0)
    hour = int(_get(obs, "hour", 0) or 0)
    state = _STATE[player]

    if day != state["last_day"] or not state["active_crops"]:
        state["active_crops"] = _rank_crops(prices, day, total_days)[:_TOP_N_CROPS]
        state["active_animal"] = _rank_animals(prices, day, total_days)
        state["last_day"] = day
    active_crops = state["active_crops"]
    active_animal = state["active_animal"]

    hands_positions = list(_get(farm, "hands", []) or [])
    hires_today = int(_get(farm, "hires_today", 0) or 0)

    # Target hands scales with land owned (more tiles need daily watering)
    # plus one extra to dedicate to animal care once we're using animals.
    target_hands = _BASE_TARGET_HANDS + _HANDS_PER_EXTRA_QUADRANT * n_extra_land
    if active_animal is not None:
        target_hands += 1
    target_hands = min(_MAX_TARGET_HANDS, target_hands)

    market_orders = []

    # Sell everything currently in the shed, except a small wheat reserve
    # held back for animal feed (otherwise we'd sell the wheat out from
    # under the animal keeper every single turn).
    wheat_reserve = _TARGET_ANIMALS if active_animal is not None else 0
    for item, qty in shed.items():
        qty = int(qty or 0)
        if item == "WHEAT":
            qty = max(0, qty - wheat_reserve)
        if qty > 0:
            market_orders.append(["SELL", item, qty])

    # Hire up to target_hands extra hands per day -- early hires are cheap
    # (fib cost) and each one adds real watering/harvesting/animal capacity.
    # This is priority #1: hands are what actually turn land into money.
    if hour == 0 and len(hands_positions) < target_hands:
        needed = target_hands - len(hands_positions)
        for i in range(needed):
            fib_index = hires_today + i
            approx_cost = _fib(fib_index)
            if money >= approx_cost:
                market_orders.append(["HIRE"])
                money -= approx_cost
            else:
                break

    # Keep a small seed buffer for each active crop -- priority #2, this is
    # the working capital that actually generates revenue.
    for crop in active_crops:
        have = int(seeds.get(crop, 0) or 0)
        need = _SEED_BUFFER - have
        cost = CROPS[crop]["seed"]
        if need > 0 and money >= cost:
            afford = int(money // cost)
            buy_n = max(0, min(need, afford))
            if buy_n > 0:
                market_orders.append(["BUY_SEED", crop, buy_n])
                money -= buy_n * cost

    # Buy land with SURPLUS money only, at most one tier per day (gated to
    # hour == 0). V1's first cut greedily bought land every single turn as
    # soon as it was affordable -- that front-loaded all 3 quadrants
    # ($1000+$2000+$4000=$7000) within the first ~12 days, burning through
    # the entire starting bankroll and leaving ~$0 for seeds/hands for most
    # of the season (land itself earns nothing without seeds+hands working
    # it). Found by testing: land-buying alone tanked the score from V0's
    # ~16,500 to ~8,000-11,000 vs starter/random. Fixed by only spending
    # money left over after hires+seeds are funded, and capping to one
    # purchase/day so the previous tier gets a chance to start paying for
    # itself before we buy the next.
    if hour == 0 and n_extra_land < len(LAND_PRICES):
        cost = LAND_PRICES[n_extra_land]
        land_cushion = 300  # keep some cash on hand for the rest of the day
        if money >= cost + land_cushion:
            market_orders.append(["BUY_LAND"])
            money -= cost

    # Buy wheat to keep animals fed, if we're short of the reserve and it's
    # not already covered by wheat we're growing/harvesting.
    if active_animal is not None:
        have_wheat = int(shed.get("WHEAT", 0) or 0)
        need_wheat = wheat_reserve - have_wheat
        wheat_price = int(prices.get("WHEAT", CROPS["WHEAT"]["base_price"]) or CROPS["WHEAT"]["base_price"])
        if need_wheat > 0 and wheat_price > 0 and money >= wheat_price:
            afford = int(money // wheat_price)
            buy_n = max(0, min(need_wheat, afford))
            if buy_n > 0:
                market_orders.append(["BUY_PRODUCT", "WHEAT", buy_n])
                money -= buy_n * wheat_price

    # Buy animals up to the target count (counting ones already placed,
    # sitting in the shed unplaced, or carried in a unit's inventory).
    if active_animal is not None:
        placed = sum(
            1
            for row in tiles
            for tile in row
            if isinstance(tile, dict) and tile.get("animal") == active_animal
        )
        carried = sum(int(inv.get(active_animal, 0) or 0) for inv in inventories)
        have_total = placed + int(shed.get(active_animal, 0) or 0) + carried
        need_animals = _TARGET_ANIMALS - have_total
        cost = ANIMALS[active_animal]["cost"]
        if need_animals > 0 and money >= cost:
            afford = int(money // cost)
            buy_n = max(0, min(need_animals, afford))
            if buy_n > 0:
                market_orders.append(["BUY_ANIMAL", active_animal, buy_n])
                money -= buy_n * cost

    # Cap concurrently-growing crop tiles to what the crop-tending units can
    # realistically water every day (see _MAX_TILES_PER_UNIT). One unit is
    # reserved for animal care once we're using animals, so it doesn't count
    # toward crop-tending capacity.
    num_crop_units = 1 + len(hands_positions)
    dedicate_animal_unit = active_animal is not None and len(hands_positions) >= 1
    if dedicate_animal_unit:
        num_crop_units -= 1
    max_tiles = max(1, num_crop_units) * _MAX_TILES_PER_UNIT
    can_plant_more = _count_own_plants(tiles) < max_tiles

    claimed = set()

    # The last hired hand (if we have any) is dedicated to animal care once
    # we're raising animals; everyone else tends crops/weeds.
    animal_unit_index = None
    if dedicate_animal_unit:
        animal_unit_index = len(hands_positions) - 1  # last hand, 0-indexed within hands list

    farmer_pos = list(_get(farm, "farmer", [0, 0]))
    farmer_action, farmer_target = _decide_unit(farmer_pos, tiles, active_crops, seeds, claimed, can_plant_more, day)
    if farmer_target:
        claimed.add(farmer_target)
        can_plant_more = _count_own_plants(tiles) + 1 < max_tiles

    hands_actions = []
    for idx, hand_pos in enumerate(hands_positions):
        if animal_unit_index is not None and idx == animal_unit_index:
            inv = dict(inventories[idx + 1]) if (idx + 1) < len(inventories) else {}
            action, target = _decide_animal_unit(list(hand_pos), tiles, inv, shed, active_animal, board_size, claimed)
        else:
            action, target = _decide_unit(list(hand_pos), tiles, active_crops, seeds, claimed, can_plant_more, day)
        if target:
            claimed.add(target)
            can_plant_more = len(claimed) + _count_own_plants(tiles) < max_tiles
        hands_actions.append(action)

    return {
        "farmer": farmer_action,
        "hands": hands_actions,
        "market": market_orders[:10],
    }


def agent(obs, configuration=None):
    try:
        return _core_agent(obs, configuration)
    except Exception:
        try:
            player = int(_get(obs, "player", 0) or 0)
            farms = list(_get(obs, "farms", []) or [])
            hands = list(_get(farms[player], "hands", []) or []) if farms else []
        except Exception:
            hands = []
        return {"farmer": ["PASS"], "hands": [["PASS"] for _ in hands], "market": []}
