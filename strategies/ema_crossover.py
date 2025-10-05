import operator

from typing import Dict
from typing import List

from strategies.strategy import Strategy
from robot.trades import OrderType
from robot.stock_frame import StockFrame


class EMACrossover(Strategy):

    def __init__(self):

        # Initialize the parent strategy class 
        super().__init__()

        # Configure this strategy
        self.add_new_instrument(instrument="EUR_USD",
                                percent_risk_per_trade=2,
                                order_type_to_place=OrderType.MARKET_OCO)
        

        # Add Indicators for the Strategy
        self.add_indicator("ema_10")
        self.add_indicator('rsi_wilders')

        self.set_indicator_signals("rsi_wilders", 
                                 buy_threshold=30, sell_threshold=70,
                                 buy_operator=operator.lt, sell_operator=operator.gt)
        
        self.set_portfolio_risk(max_percent_total_daily_risk=4,
                                max_percent_total_risk=4)
        
        self.check_configuration()
    
    # Something to keep in mind with this is that for indicators without defined thresholds, simply send back the indicator data. 
    def check_entry_signals(self, indicator_signals: Dict, stockframe: StockFrame):
        pass

    
    def check_configuration(self):
        """ Ensures that the strategy does not execute with missing components. """

        if len(super().indicators) == 0 or len(super().instruments) == 0 or len(super().portfolio_risk) == 0:
            raise AttributeError("Make sure atleast one indicator and one instrument along with portfolio risk is initialized.")
            


