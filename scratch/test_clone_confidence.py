import sys
import os
from kaggle_environments import make

sys.path.append(os.path.abspath("."))
import combined_agent  # V19

def run_test():
    env = make("kaggriculture", configuration={"seed": 0}, debug=True)
    state = env.reset()
    for step in range(130):
        obs0 = env.state[0].observation
        obs1 = env.state[1].observation
        
        action0 = combined_agent.agent(obs0)
        action1 = combined_agent.agent(obs1)
        
        env.step([action0, action1])
        
        if step in (4, 24, 48, 72, 96, 120):
            print(f"Step {step:03d}: _CLONE_CONFIDENCE = {combined_agent._CLONE_CONFIDENCE}")

if __name__ == "__main__":
    run_test()
