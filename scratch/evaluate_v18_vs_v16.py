import sys
import os
import numpy as np
from kaggle_environments import make

sys.path.append(os.path.abspath("."))
import combined_agent  # This is our new V18
import main            # This is our old V16

def evaluate():
    seeds = 20
    v18_wins = 0
    v16_wins = 0
    ties = 0
    margins = []
    
    print("Evaluating V18 Agent vs V16 Agent...")
    for seed in range(seeds):
        # Match 1: V18 as P0, V16 as P1
        env = make("kaggriculture", configuration={"seed": seed}, debug=False)
        env.run([combined_agent.agent, main.agent])
        r0 = env.steps[-1][0].reward or 0
        r1 = env.steps[-1][1].reward or 0
        
        # Match 2: V16 as P0, V18 as P1
        env = make("kaggriculture", configuration={"seed": seed}, debug=False)
        env.run([main.agent, combined_agent.agent])
        r0_rev = env.steps[-1][0].reward or 0
        r1_rev = env.steps[-1][1].reward or 0
        
        v18_avg = (r0 + r1_rev) / 2.0
        v16_avg = (r1 + r0_rev) / 2.0
        margins.append(v18_avg - v16_avg)
        
        if v18_avg > v16_avg:
            v18_wins += 1
        elif v16_avg > v18_avg:
            v16_wins += 1
        else:
            ties += 1
            
        print(f"Seed {seed:02d}: V18 = {v18_avg:9.1f}, V16 = {v16_avg:9.1f}, Margin = {v18_avg - v16_avg:+7.1f}")
        
    print("\nSummary:")
    print(f"V18 wins: {v18_wins}")
    print(f"V16 wins: {v16_wins}")
    print(f"Ties: {ties}")
    print(f"Mean Margin: {np.mean(margins):+.1f}")
    print(f"V18 Win Rate: {v18_wins / (v18_wins + v16_wins + 1e-9) * 100:.1f}%")

if __name__ == "__main__":
    evaluate()
