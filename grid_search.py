import itertools
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture.kaggriculture import CROPS, ANIMALS, PRODUCTS, MARKET_PARAMS, market_price, starter_agent
from search import make_agent

# Grid search of hands config
# Let's test different hand targets
# Since day 0 starts with 1 quadrant and we buy 1 land immediately (if local_money >= 1050), we will have 2 quadrants on day 0.
# So target_hands for 1 quadrant might only be used briefly or if we don't buy land.
# Let's search over combinations of target_hands for [2, 3, 4] quadrants:
# For simplicity, let's search over these configs:
configs = [
    {1: 2, 2: 5, 3: 8, 4: 10},
    {1: 3, 2: 6, 3: 9, 4: 12},
    {1: 4, 2: 7, 3: 10, 4: 13},
    {1: 4, 2: 8, 3: 12, 4: 16},
    {1: 5, 2: 9, 3: 13, 4: 18},
    {1: 3, 2: 7, 3: 11, 4: 15},
]

env = make("kaggriculture", debug=True)

for i, cfg in enumerate(configs):
    agent = make_agent(use_predictive=False, hands_config=cfg)
    # Run 3 games to get a more stable average reward
    rewards = []
    for _ in range(3):
        env.run([agent, starter_agent])
        rewards.append(env.steps[-1][0].reward)
    avg_reward = sum(rewards) / len(rewards)
    print(f"Config {i} {cfg}: Avg Reward = {avg_reward} (details: {rewards})")
