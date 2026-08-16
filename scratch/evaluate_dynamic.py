import sys
import os
import numpy as np
from kaggle_environments import make

sys.path.append(os.path.abspath("."))
import test_optimized
import combined_agent

def evaluate():
    seeds = 20
    rewards_dynamic = []
    rewards_combined = []
    
    print("Evaluating Dynamic Heuristic Agent vs Combined Replay Agent...")
    for seed in range(seeds):
        # Match 1: Dynamic as P0, Combined as P1
        env = make("kaggriculture", configuration={"seed": seed}, debug=True)
        env.run([test_optimized.optimized_agent, combined_agent.agent])
        r0 = env.steps[-1][0].reward or 0
        r1 = env.steps[-1][1].reward or 0
        
        # Match 2: Combined as P0, Dynamic as P1
        env = make("kaggriculture", configuration={"seed": seed}, debug=True)
        env.run([combined_agent.agent, test_optimized.optimized_agent])
        r0_rev = env.steps[-1][0].reward or 0
        r1_rev = env.steps[-1][1].reward or 0
        
        avg_dyn = (r0 + r1_rev) / 2.0
        avg_comb = (r1 + r0_rev) / 2.0
        
        rewards_dynamic.append(avg_dyn)
        rewards_combined.append(avg_comb)
        
        print(f"Seed {seed:02d}: Dynamic = {avg_dyn:9.1f}, Combined = {avg_comb:9.1f}, Margin = {avg_dyn - avg_comb:+7.1f}")
        
    avg_d = np.mean(rewards_dynamic)
    avg_c = np.mean(rewards_combined)
    win_rate = np.mean([1 if d > c else (0.5 if d == c else 0) for d, c in zip(rewards_dynamic, rewards_combined)]) * 100
    
    print("\nSummary:")
    print(f"Dynamic Agent Avg: {avg_d:.1f}")
    print(f"Combined Agent Avg: {avg_c:.1f}")
    print(f"Win Rate: {win_rate:.1f}%")

if __name__ == "__main__":
    evaluate()
