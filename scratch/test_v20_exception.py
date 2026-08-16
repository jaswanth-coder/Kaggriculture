import sys
import os
import traceback
from kaggle_environments import make

sys.path.append(os.path.abspath("."))
import combined_agent

def test_full_game():
    env = make("kaggriculture", configuration={"seed": 0}, debug=True)
    state = env.reset()
    
    for step in range(720):
        obs0 = env.state[0].observation
        obs1 = env.state[1].observation
        
        # We manually call the logic for Player 0
        try:
            # Replicate outer selector
            expert0 = combined_agent._e279_selected_expert(obs0)
            combined_agent._ACTIONS = combined_agent._E279_HIGH_ACTIONS if expert0 == "high" else combined_agent._E279_LOW_ACTIONS
            
            if step == 168:
                print(f"Step 168: Selected Expert = {expert0}")
                print(f"Shops in state: {combined_agent._E279_STATE[0]['shops']}")
            
            # Inner logic:
            s0 = min(max(0, combined_agent._step(obs0)), len(combined_agent._ACTIONS) - 1)
            if s0 < combined_agent._JITTER_DELAY:
                farm = combined_agent._farm(obs0, combined_agent._seat(obs0))
                action0 = {
                    "farmer": ["PASS"],
                    "hands": [["PASS"] for _ in (farm.get("hands", []) or [])],
                    "market": []
                }
                action0 = combined_agent._align_hands(action0, obs0)
            else:
                action0 = combined_agent._weed_repair_action(obs0, combined_agent._copy_action(combined_agent._ACTIONS[s0 - combined_agent._JITTER_DELAY]), s0)
                action0 = combined_agent._v17_feed_guard(obs0, action0, s0)
                action0 = combined_agent._v17_room_evac(obs0, action0, s0)
                action0 = combined_agent._repay_shift(obs0, action0, s0)
                action0 = combined_agent._preempt_shift(obs0, action0, s0)
                action0 = combined_agent._v17_r5_counter(obs0, action0, s0)
                action0 = combined_agent._v17_md_counter(obs0, action0, s0)
                action0 = combined_agent._v17_room_guard(obs0, action0, s0)
                action0 = combined_agent._terminal_liquidation(obs0, action0, s0)
                action0 = combined_agent._align_hands(action0, obs0)
        except Exception as e:
            print(f"FAILED AT STEP {step} for Player 0!")
            traceback.print_exc()
            break
            
        # Replicate outer selector for Player 1
        expert1 = combined_agent._e279_selected_expert(obs1)
        combined_agent._ACTIONS = combined_agent._E279_HIGH_ACTIONS if expert1 == "high" else combined_agent._E279_LOW_ACTIONS
        action1 = combined_agent.agent(obs1)  # Using original agent call (catches exception)
        
        env.step([action0, action1])
        
    print("Final rewards:", env.steps[-1][0].reward, env.steps[-1][1].reward)

if __name__ == "__main__":
    test_full_game()
