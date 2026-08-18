"""Local test harness for rl_v0_agent.py, per the kaggriculture AGENTS.md
"Test Locally" instructions.

Usage:
    pip install -U kaggle-environments
    python3 test_rl_agent.py
"""
from kaggle_environments import make
import rl_v0_agent as rl_agent


def run_match(opponent, episode_steps=720, seat=0):
    env = make("kaggriculture", configuration={"episodeSteps": episode_steps}, debug=True)
    agents = [rl_agent.agent, opponent] if seat == 0 else [opponent, rl_agent.agent]
    env.run(agents)
    final = env.steps[-1]
    rewards = {i: s.reward for i, s in enumerate(final)}
    us = rewards[seat]
    them = rewards[1 - seat]
    return us, them


if __name__ == "__main__":
    for opponent in ("random", "starter"):
        for seat in (0, 1):
            us, them = run_match(opponent, seat=seat)
            print(f"vs {opponent:8s} (seat {seat}): us={us:>10.1f}  them={them:>10.1f}")
