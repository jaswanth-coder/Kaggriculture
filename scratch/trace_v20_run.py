import sys
import os
from kaggle_environments import make

sys.path.append(os.path.abspath("."))
import combined_agent

def trace_run():
    env = make("kaggriculture", configuration={"seed": 0}, debug=True)
    state = env.reset()
    
    print(f"Step | Player 0 Cash | Hands | Action Farmer | Action Market")
    print("-" * 75)
    
    for step in range(60):
        obs0 = env.state[0].observation
        obs1 = env.state[1].observation
        
        # Select expert and run V20
        expert0 = combined_agent._e279_selected_expert(obs0)
        combined_agent._ACTIONS = combined_agent._E279_HIGH_ACTIONS if expert0 == "high" else combined_agent._E279_LOW_ACTIONS
        
        action0 = combined_agent.agent(obs0)
        action1 = combined_agent.agent(obs1)
        
        farm = obs0.get("farms", [])[0]
        hands_count = len(farm.get("hands", []) or [])
        cash = farm.get("money", 0)
        
        print(f"{step:4d} | ${cash:12.1f} | {hands_count:5d} | {action0.get('farmer')} | {action0.get('market')}")
        
        env.step([action0, action1])

if __name__ == "__main__":
    trace_run()
