#this module is for operators like add or subtract but they are functions which is useful down the line
import operator

import pandas as pd
import numpy as np

from typing import Dict
from typing import List
from typing import Union
from typing import Tuple
from typing import Any

from robot.stock_frame import StockFrame


class Indicators():

    def __init__(self, price_data_frame: StockFrame) -> None:
        
        self._stock_frame: StockFrame = price_data_frame

        #We have the groups now set up so we just get those groups from there into here
        self._price_groups = self._stock_frame.symbol_groups
        self._current_indicators = {}
        self._indicator_signals = {}
        self._frame = self._stock_frame.frame

        self.all_indicators: Dict = {
            'sma': self.sma,
            'ema': self.ema,
            'rsi_wilders': self.rsi_wilders_calc,
            'change_in_price': self.change_in_price,
            'atr': self.atr
        }


    """
    So for each indicator that we have, ofcourse we want to set some signals on how to buy and how to sell upon what conditions.
    For each signal, there are 2 parts so there is a numeric thershold & there is a operator (like less than, less than or equal to
    greater than, greather than or equal to, equal to, etc). The operator is going to be the condition upon which we give a signal
    on the case that our numeric threshold is met. Thus we have buy and sell floats which are the numeric thresholds and we have our 
    conditions which are denoted as Any type. 
    """
    def set_indicator_signals(self, indicator: str, buy_threshold: float, sell_threshold: float, buy_condition: Any,
                             sell_condition: Any) -> None:
        
        #The idea here is that we want signals to be dynamic so if there is no signal, we want to add a template here:
        if indicator not in self._indicator_signals:
            #set a blank template for now
            self._indicator_signals[indicator] = {}


        #If there is a signal, we want to override it here:
        self._indicator_signals[indicator]['buy_threshold'] = buy_threshold
        self._indicator_signals[indicator]['sell_threshold'] = sell_threshold
        self._indicator_signals[indicator]['buy_operator'] = buy_condition
        self._indicator_signals[indicator]['sell_operator'] = sell_condition


    # Get either all indicator signls or the signals for a specified indicator if it is in self._indicator_signals dict
    def get_indicator_signals(self, indicator:str = None) -> Dict:
        
        if indicator and indicator in self._indicator_signals:
            return self._indicator_signals[indicator]
        else:
            return self._indicator_signals
        

    def check_signals(self) -> Union[pd.DataFrame, None]:
        """ Based on the defined Indicator Signals, go through the indicators in use and check signals defined. """

        # get a dataframe of signals from the check_signals method in the stock_frame
        signals_df = self._stock_frame._check_signals(indicators=self._indicator_signals)
        

    @property
    def price_data_frame(self) -> pd.DataFrame:
        
        return self._frame

    @price_data_frame.setter
    def price_data_frame(self, price_data_frame: pd.DataFrame) -> None:

        self._frame = price_data_frame


    def change_in_price(self) -> pd.DataFrame:
        
        #This will create a dict with each arg passed into the function as the keys and their respective values as the values
        locals_data = locals()

        #we are doing this for the refresh method so we don't want self as an arg when we are running all the funcs again in refresh()
        del locals_data['self']

        #set a column name for calculating this indicator within the stockframe dataframe
        column_name = "change_in_price"

        #now we need to add this indicator along with its func reference and its args to the current indicators dict for refresh method
        self._current_indicators[column_name] = {}
        self._current_indicators[column_name]['args'] = locals_data
        self._current_indicators[column_name]['func'] = self.change_in_price


        """
        now we need to calculate this indicator and append to the dataframe
        recall that self._frame refers to the raw stockframe which has not been grouped yet and price_groups 
        refers to the same stockframe but it has been grouped already

        we use the close column and transform it according to the lambda func and set those values equal to the change_in_price column
        """

        self._frame[column_name] = self._price_groups['close'].transform(
            lambda x: x.diff()
        )


    def rsi_wilders_calc(self, period: int) -> pd.DataFrame:
        
        locals_data = locals()
        del locals_data['self']

        column_name = "rsi_wilders"

        self._current_indicators[column_name] = {}
        self._current_indicators[column_name]['args'] = locals_data
        self._current_indicators[column_name]['func'] = self.rsi_wilders_calc

        #change in price is needed for rsi calculation
        if 'change_in_price' not in self._frame.columns:
            self.change_in_price()

        #define the gains
        self._frame['gains'] = self._price_groups['change_in_price'].transform(
            #np.where(condition, if, then) so if a condition is true then append the if arg and if it is false then do the then arg
            lambda current: np.where(current >= 0, current, 0)
        )
        
        #define the losss
        self._frame['losses'] = self._price_groups['change_in_price'].transform(
            lambda current: np.where(current < 0, current.abs(), 0)
        )

        #Now we need to calculate the exponential moving averages for the gains and the losses to determine relative strength
        self._frame['ewma_gains'] = self._price_groups['gains'].transform(
            lambda current: current.ewm(alpha=1/period, adjust=False).mean()
        )

        self._frame['ewma_losses'] = self._price_groups['losses'].transform(
            lambda current: current.ewm(alpha=1/period, adjust=False).mean()
        )

        relative_strength = self._frame['ewma_gains']/self._frame['ewma_losses']

        relative_strength_index = 100.0 - (100.0/(1.0 + relative_strength))

        #add the indicator to the frame 
        self._frame[column_name] = np.where(relative_strength == 0, 100, relative_strength_index)

        #drop the useless columns, axis=1 tells pandas to look at columns as axis=0 would be dropping rows
        #inplace=False would return a new copied frame with the modifications but wouldn't modify the original thus we do inplace=True to modify the original
        self._frame.drop(labels=['ewma_gains', 'ewma_losses', 'gains', 'losses'], axis=1, inplace=True)

        return self._frame


    def ema(self, period:int):
        locals_data = locals()
        del locals_data['self']

        column_name = "ema"

        self._current_indicators[column_name] = {}
        self._current_indicators[column_name]['args'] = locals_data
        self._current_indicators[column_name]['func'] = self.ema

        self._frame[column_name] = self._price_groups['close'].transform(
            lambda current: current.ewm(span=period).mean()
        )

        return self._frame


    def sma(self, period:int): 

        locals_data = locals()
        del locals_data['self']

        column_name = "sma"

        self._current_indicators[column_name] = {}
        self._current_indicators[column_name]['args'] = locals_data
        self._current_indicators[column_name]['func'] = self.sma

        self._frame[column_name] = self._price_groups['close'].transform(
            lambda current: current.rolling(window=period).mean()
        )

        return self._frame
    

    # Function for updating all indicators everytime a new row is added into the stockframe
    def refresh(self):
        
        # First update the groups with the new stockframe that gets created everytime new data is fetched
        self._price_groups = self._stock_frame.symbol_groups

        #Loop through and update all indicators
        for indicator in self._current_indicators:

            args = self._current_indicators[indicator]['args']
            func = self._current_indicators[indicator]['func']

            #This calls the function and **unpacks the args dict into key=value arguments spaced by commas
            func(**args)


    def atr(self):
        pass