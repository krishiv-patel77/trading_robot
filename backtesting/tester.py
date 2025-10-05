from backtesting import Backtest, Strategy
from backtesting.lib import crossover
import pandas as pd

import tulipy as tu

class EMACrossover(Strategy):

    fast_period = 10
    slow_period = 20
    rsi_period = 14
    rsi_upper_bound = 70
    rsi_lower_bound = 30

    def init(self):
        self.fast_ema = self.I(tu.ema, self.data.Close, self.fast_period)
        self.slow_ema = self.I(tu.ema, self.data.Close, self.slow_period)
        self.rsi = self.I(tu.rsi, self.data.Close, self.rsi_period)

    def next(self):
        
        # Logic if fast ema crosses above slow ema and the rsi is in oversold conditions
        if crossover(self.fast_ema, self.slow_ema) and crossover(self.rsi_lower_bound, self.rsi):
            # Buy logic
            pass

        # Logic if slow ema crosses above fast ema and rsi is in overbought conditions
        if crossover(self.slow_ema, self.fast_ema) and crossover(self.rsi, self.rsi_upper_bound):
            # Sell Logic
            pass


