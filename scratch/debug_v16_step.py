import sys
import os
from kaggle_environments import make

sys.path.append(os.path.abspath("."))

def run_debug():
    env = make("kaggriculture", configuration={"seed": 0}, debug=True)
    state = env.reset()
    
    # Run Step 0
    obs0 = env.state[0].observation
    obs1 = env.state[1].observation
    
    # Step 0 keys
    print("Player 0 step 0 keys:", sorted(obs0.keys()))
    print("Player 1 step 0 keys:", sorted(obs1.keys()))
    
    env.step([{"farmer": ["PASS"], "hands": [], "market": []}, {"farmer": ["PASS"], "hands": [], "market": []}])
    
    # Step 1
    obs0_1 = env.state[0].observation
    obs1_1 = env.state[1].observation
    
    print("\nPlayer 0 step 1 keys:", sorted(obs0_1.keys()))
    print("Player 1 step 1 keys:", sorted(obs1_1.keys()))
    
    print("\nPlayer 0 step 1 observation:")
    for k, v in sorted(obs0_1.items()):
        if k not in ("farms", "market"):
            print(f"  {k}: {v}")
            
    print("\nPlayer 1 step 1 observation:")
    for k, v in sorted(obs1_1.items()):
        if k not in ("farms", "market"):
            print(f"  {k}: {v}")

if __name__ == "__main__":
    run_debug()
