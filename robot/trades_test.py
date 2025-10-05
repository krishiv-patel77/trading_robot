import json

from typing import Dict
from typing import List
from typing import Union
from typing import Tuple
from typing import Any

from oandapyV20.exceptions import V20Error

class Trade():
    

    """
    The logic is that for every order created, we will generate an ID for it and append it to order_history with the id as the key.
    Current_order should be reset after every invocation and same applies for current_order_response. 

    For order history, the id key will have a nexted dict with 2 keys: order and response which hold their respective objects. 
    Thus all orders must be appended to self.order_history[id][order] and all responses to self.order_history[id][response]. 
    """

    #This is the trade client
    def __init__(self, percent_risk_per_trade: float, risk_to_reward: str):
        
        #Append all placed orders here
        self.order_history = {}
        self.current_order = {}
        self.percent_risk_per_trade = percent_risk_per_trade
        self.risk_to_reward = risk_to_reward

        self.current_order_response = {}


    def create_default_percent_oco_order(self, percentage_move_in_asset_price_for_sl: float, account_capital_at_risk: float, 
                                         ):
        pass

    def calculate_position_size(self):
        pass

    def calculate_tp_sl_prices(self):
        pass


    def generate_id(self):
        
        order_id = "{symbol}_{position}_{type}_{timestamp}"

        order_id = order_id.format(
            symbol=self.current_order['order']['instrument'],
            position= 'short' if self.current_order['order']['units'] < 0 else 'long',
            type=self.current_order['type'],
            timestamp=self.current_order['timestamp']
        )
    

    @property
    def current_order_response(self, order_response):

        #order_response will be a JSON object so you need to parse it and convert it
        return json(self.current_order_response)


    # I don't think setters return anything; might have to change
    @current_order_response.setter
    def order_response(self, order_response) -> None:
        
        self.current_order_response = json(order_response)

#_________________________________________________________________________________________________________________________________________
#_________________________________________________________________________________________________________________________________________
    
    
    def create_market_order(self, units:int, instrument:str, timeInForce:str):
        
        if timeInForce in ['GTC', 'GTD', 'GFD', 'FOK', 'IOC']:
            self.current_order = {
                    "order": {
                        "units": units,
                        "instrument": instrument,
                        "timeInForce": timeInForce,
                        "type": "MARKET",
                        "positionFill": "DEFAULT"
                        }
                    }
            
            return self.current_order
        else:
            raise V20Error
        

    def create_limit_order(self, units:int, instrument:str, price: float, timeInForce:str):
        
        if timeInForce in ['GTC', 'GTD', 'GFD', 'FOK', 'IOC']:
            self.current_order = {
                    "order": {
                        "price": price,
                        "units": units,
                        "instrument": instrument,
                        "timeInForce": timeInForce,
                        "type": "LIMIT",
                        "positionFill": "DEFAULT"
                        },
                    "type": 'LIMIT'
                    }
            
            return self.current_order['order']
        else:
            raise V20Error


    def create_limit_oco_order(self, units: int, instrument: str, type: str, price: float, 
                         tp_price: float, sl_price: float):
        
        self.current_order = {
                    "order": {
                        "price": price,
                        "stopLossOnFill": {
                        "timeInForce": "GTC",
                        "price": sl_price
                        },
                        "takeProfitOnFill": {
                        "price": tp_price
                        },
                        "timeInForce": "GTC",
                        "instrument": instrument,
                        "units": units,
                        "type": type,
                        "positionFill": "DEFAULT"
                    },
                    "type": "LIMIT_OCO"
        }

        return self.current_order['order']
    
    
    def create_market_oco_order(self, units: int, instrument: str, type: str, 
                         tp_price: float, sl_price: float):
        
        self.current_order = {
                    "order": {
                        "stopLossOnFill": {
                        "timeInForce": "GTC",
                        "price": sl_price
                        },
                        "takeProfitOnFill": {
                        "price": tp_price
                        },
                        "timeInForce": "GTC",
                        "instrument": instrument,
                        "units": units,
                        "type": "MARKET",
                        "positionFill": "DEFAULT"
                    },
                    'type': 'MARKET_OCO'
        }

        return self.current_order['order']


    def create_replacement_order(self, units: float, instrument: str, type: str, price: float = None):

        #create a replacement market order
        if price == None:
            
            self.current_order = {
                "order": {
                    "units" : units,
                    "instrument" : instrument,
                    "type" : "MARKET"
                },
                'type': 'REPLACEMENT'
            }

        else:
            #create a replacement order specifying the price

            self.current_order = {
                "order": {
                    "units" : units,
                    "instrument" : instrument,
                    "price" : price,
                    "type" : type
                },
                'type': 'REPLACEMENT'
            }

        return self.current_order['order']