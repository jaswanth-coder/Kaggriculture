import json
import sys
from pathlib import Path

def analyze_replay(replay_path):
    path = Path(replay_path)
    if not path.exists():
        print(f"Error: File {replay_path} not found.")
        return
        
    with open(path, "r", encoding="utf-8") as f:
        replay = json.load(f)
        
    info = replay.get("info", {})
    teams = info.get("TeamNames", ["Player 0", "Player 1"])
    rewards = replay.get("rewards", [0.0, 0.0])
    steps = replay.get("steps", [])
    
    print("=" * 60)
    print(f"REPLAY ANALYSIS: {path.name}")
    print("=" * 60)
    print(f"Player 0: {teams[0]} - Score: {rewards[0]}")
    print(f"Player 1: {teams[1]} - Score: {rewards[1]}")
    print(f"Winner: {teams[0] if rewards[0] > rewards[1] else (teams[1] if rewards[1] > rewards[0] else 'Tie')}")
    print(f"Total Steps: {len(steps)}")
    
    # We want to identify who is the opponent
    # Let's say Player 0 is our agent and Player 1 is the opponent, or vice-versa
    # Let's analyze both players' mature farms (at step 715)
    for p_idx in (0, 1):
        team_name = teams[p_idx]
        final_state = steps[715][p_idx].get("observation", {}).get("farms", [])[p_idx]
        
        # Count animals and crops
        tiles = final_state.get("tiles", [])
        counts = {"COW": 0, "SHEEP": 0, "GOOSE": 0, "WHEAT": 0, "CARROT": 0, "TOMATO": 0, "STRAWBERRY": 0, "MELON": 0}
        for row in tiles:
            for tile in row:
                if isinstance(tile, dict):
                    crop = tile.get("crop")
                    animal = tile.get("animal")
                    if crop in counts:
                        counts[crop] += 1
                    if animal in counts:
                        counts[animal] += 1
                        
        hands = final_state.get("hands", [])
        unlocked = final_state.get("unlocked_quadrants", [])
        money = final_state.get("money", 0)
        
        print("\n" + "-" * 40)
        print(f"Farm Snapshot for: {team_name} (Player {p_idx})")
        print(f"  Cash: ${money:.1f}")
        print(f"  Hired Hands: {len(hands)}")
        print(f"  Unlocked Quadrants: {unlocked}")
        print(f"  Livestock: Cows: {counts['COW']}, Sheep: {counts['SHEEP']}, Geese: {counts['GOOSE']}")
        print(f"  Crops: Strawberries: {counts['STRAWBERRY']}, Melons: {counts['MELON']}, Wheat: {counts['WHEAT']}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 analyze_opponent.py <path_to_replay_json>")
        # Default to our sample replay
        analyze_replay("scratch/episode-92979756-replay.json")
    else:
        analyze_replay(sys.argv[1])
