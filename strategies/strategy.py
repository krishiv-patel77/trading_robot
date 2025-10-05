from abc import ABC, abstractmethod

from typing import Dict
from typing import List
from typing import Any

from robot.trades import OrderType

class Strategy():
    
    def __init__ (self):

        # List of instrument the strategy will trade
        self.instruments: List = []

        # List of indicators required for the strategy
        self.indicators: List = []

        # Buy and sell thresholds for each Indicator
        self.indicator_signals: Dict = {}

        # format -> {"indicator_name": {"buy_threshold": float,
        #                               "sell_threshold": None,
        #                               "buy_operator": None,
        #                               "sell_operator": None}},   (Nested Dict)



        # Risk metrics for each instrument (key)
        self.instrument_risks: Dict = {}
        
        # format -> {"instrument_name": {"percent_risk_per_trade": float,
        #                               "order_type_to_place": OrderType},  (this is for instruments with wider or narrower spreads)

        #         "another_instrument": {"percent_risk_per_trade": float,
        #                               "order_type_to_place": OrderType},
        #         }


        # Risk metrics for the entire portfolio as a whole
        self.portfolio_risk: Dict = {'max_percent_total_daily_risk': None,
                                     'max_percent_total_risk': None}
        
    @abstractmethod
    def check_entry_signals(self):
        """ 
        Indicator signals should be a dictionary with each instrument as the key and the value is another dict where each key is 
        indicator name and value is buy or sell.

        Must return: {'instrument': buy | sell | None} for each instrument
        """
        pass



    """ Implement helper methods for the parent class. """

    def get_instruments(self):
        return self.instruments
    
    def get_required_indicators(self):
        return self.indicators
    
    def get_instrument_risk(self, instrument: str):
        return self.instrument_risks[instrument]
    
    def get_portfolio_risk(self):
        return self.portfolio_risk
    
    def add_new_instrument(self, instrument: str, percent_risk_per_trade: float, order_type_to_place: OrderType) -> None:
        """ Add a new instrument to trade with the strategy. """

        if instrument in self.instrument_risks:
            raise AttributeError("Instrument already exists within the Strategy.")
        
        self.instruments.append(instrument)

        self.instrument_risks[instrument] = {
            'percent_risk_per_trade': percent_risk_per_trade,
            'order_type_to_place': order_type_to_place
        }

    def override_current_instrument_risks(self, instrument: str, percent_risk_per_trade: float, order_type_to_place: OrderType) -> None:
        """ Used to set new risk parameters if the occasion arises. """

        self.instrument_risks[instrument] = {
            'percent_risk_per_trade': percent_risk_per_trade,
            'order_type_to_place': order_type_to_place
        }


    def add_indicator(self, indicator_name: str) -> None:
        """ Add a new indicator to the list of required indicators"""

        if indicator_name not in self.indicators:   
            self.indicators.append(indicator_name)


    def set_indicator_signals(self, indicator_name: str, buy_threshold: float, sell_threshold: float, buy_operator: Any, sell_operator: Any) -> None:
        """ Set the signals for a given indicator """

        if indicator_name not in self.indicators:
            self.add_indicator(indicator_name)   

        self.indicator_signals[indicator_name] = {
                'buy_threshold': buy_threshold,
                'sell_threshold': sell_threshold,
                'buy_operator': buy_operator,
                'sell_operator': sell_operator
            }

    def set_portfolio_risk(self, max_percent_total_daily_risk: float, max_percent_total_risk: float):
        
        self.portfolio_risk['max_percent_total_daily_risk'] = max_percent_total_daily_risk
        self.portfolio_risk['max_percent_total_risk'] = max_percent_total_risk


"""
Every strategy needs the following:
Done 1. Entry signals (func)
Done 2. Exit signals (func)
Done 3. Indicators and their respective thresholds (attributes)
Done 4. Instruments to trade (attributes)
Done 5. Risk metrics (attributes)
Done 6. Getters for the above attributes
"""