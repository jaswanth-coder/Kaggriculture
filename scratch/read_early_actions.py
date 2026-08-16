import sys
import os

sys.path.append(os.path.abspath("."))
import combined_agent

def check_early_actions():
    actions = combined_agent._E279_LOW_ACTIONS
    print("Farmer actions for the first 24 steps:")
    for step in range(24):
        print(f"Step {step:02d}: {actions[step].get('farmer')}")

if __name__ == "__main__":
    check_early_actions()
