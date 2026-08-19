import sys
sys.path.insert(0, 'scratch')
import v16_base
from kaggle_environments import make

for seed in range(10):
    env = make('kaggriculture', configuration={'seed': seed})
    # Run only 300 steps (day 12 hr 12)
    env.run([v16_base.agent, v16_base.agent])
    obs = env.steps[300][0].observation
    prices = obs.market.prices
    print(f"Seed {seed} | Tomato price: {prices.get('TOMATO')} | Carrot price: {prices.get('CARROT')} | Egg price: {prices.get('EGG')}")
