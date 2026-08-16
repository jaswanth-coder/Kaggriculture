import sys
import os
import numpy as np
from kaggle_environments import make

sys.path.append(os.path.abspath("."))
import c95_agent
import combined_agent

def evaluate():
    seeds = 20
    c95_wins = 0
    v16_wins = 0
    ties = 0
    margins = []
    
    print("Evaluating C95 Agent vs Combined V16 Agent...")
    for seed in range(seeds):
        # Match 1: C95 as P0, V16 as P1
        env = make("kaggriculture", configuration={"seed": seed}, debug=False)
        env.run([c95_agent.kaggle_submission_agent, combined_agent.agent])
        r0 = env.steps[-1][0].reward or 0
        r1 = env.steps[-1][1].reward or 0
        
        # Match 2: V16 as P0, C95 as P1
        env = make("kaggriculture", configuration={"seed": seed}, debug=False)
        env.run([combined_agent.agent, c95_agent.kaggle_submission_agent])
        r0_rev = env.steps[-1][0].reward or 0
        r1_rev = env.steps[-1][1].reward or 0
        
        c95_avg = (r0 + r1_rev) / 2.0
        v16_avg = (r1 + r0_rev) / 2.0
        margins.append(c95_avg - v16_avg)
        
        if c95_avg > v16_avg:
            c95_wins += 1
        elif v16_avg > c95_avg:
            v16_wins += 1
        else:
            ties += 1
            
        print(f"Seed {seed:02d}: C95 = {c95_avg:9.1f}, V16 = {v16_avg:9.1f}, Margin = {c95_avg - v16_avg:+7.1f}")
        
    print("\nSummary:")
    print(f"C95 wins: {c95_wins}")
    print(f"V16 wins: {v16_wins}")
    print(f"Ties: {ties}")
    print(f"Mean Margin: {np.mean(margins):+.1f}")
    print(f"C95 Win Rate: {c95_wins / (c95_wins + v16_wins + 1e-9) * 100:.1f}%")

if __name__ == "__main__":
    evaluate()
