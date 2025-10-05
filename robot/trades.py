"""
Future Functionality:
1. Make an option for Trade class to have dynamic risk profiles and risk-to-reward ratios
2. Eventually add more OrderTypes as needed
"""

import uuid
import json

from datetime import datetime
from enum import Enum

from dataclasses import dataclass
from dataclasses import asdict

from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import Union
from typing import Any

from oandapyV20.exceptions import V20Error


# Define valid Order Statuses as an Enum Class
class OrderStatus (Enum):
    PENDING = "PENDING"
    FILLED = 'FILLED'
    CANCELLED = 'CANCELLED'
    REJECTED = 'REJECTED'
    PARTIALLY_FILLED = 'PARTIALLY_FILLED'


# Define valid Order Types as an Enum Class
class OrderType(Enum):
    MARKET = 'MARKET'
    LIMIT = 'LIMIT'
    MARKET_OCO = 'MARKET_OCO'
    LIMIT_OCO = 'LIMIT_OCO'

    REPLACEMENT = 'REPLACEMENT'


@dataclass
class OrderRecord:
    """This will be the dataclass to store the meta data about any single order. """

    # Data entry fields
    order_id: str
    instrument: str
    units: float
    order_type: OrderType
    status: OrderStatus
    created_at: datetime
    price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    time_in_force: str = 'GTC'
    order_data: Optional[Dict] = None
    response_data: Optional[Dict] = None
    filled_at: Optional[datetime] = None
    error_message: Optional[str] = None
    oanda_transaction_id: Optional[str] = None
    comment: Optional[str] = None

    # Replacement order tracking fields
    replacement_order_id: Optional[str] = None  # Points to the replacement order
    replaced_order_id: Optional[str] = None     # Points to the order being replaced (if take profit or stop loss then it will refer to the OCO order itself)
    replacement_reason: Optional[str] = None

    # Function for turning data into a dict for exporting as needed
    def to_dict(self) -> Dict:

        #converts the current instance of OrderRecord class into a dictionary with reference result
        result = asdict(self)

        #recall that our OrderRecord object has datetime objects which need to be converted to strings before turning into JSON
        if self.created_at:
            result['created_at'] = self.created_at.isoformat()
        if self.filled_at:
            result['filled_at'] = self.filled_at.isoformat()

        #we also need to convert our Enum class instances to their values to everything can be turned to JSON properly
        result['order_type'] = self.order_type.value
        result['status'] = self.status.value

        return result
    


class Trade():
    """ Class for Tracking, Placing, Removing, and Replacing Orders. Intended to be used as a Client."""

    def __init__(self, percent_risk_per_trade: float, risk_to_reward: str, default_oco_order_type: OrderType = "MARKET") -> None:
        
        self.percent_risk_per_trade = percent_risk_per_trade
        self.risk_to_reward = risk_to_reward
        self.default_oco_order_type = default_oco_order_type

        #Check to make sure OCO Order is of a Valid Type
        if default_oco_order_type not in (OrderType.MARKET, OrderType.LIMIT):
            raise V20Error(f"Invalid OrderType for Default OCO Order. Valid Entries: ['LIMIT','MARKET']")


        # Define Order Management Variables -> Of Type key(str) & value(OrderRecord)
        # Order History stores all OrderRecord Objects
        # Active Orders stores all currently active orders that are pending filled or still open positions
        self.order_history: Dict[str, OrderRecord] = {}
        self.active_orders: Dict[str, OrderRecord] = {}
        self.current_order_id = None

        # Define Valid Time in Force Options

        self.valid_time_in_force = ['GTC', 'GTD', 'GFD', 'FOK', 'IOC']


    def generate_order_id(self, instrument:str, units:float, order_type: OrderType) -> str:
        """ Generates a unique identifier which will serve as the key for the order history dict. """
        
        position = 'short' if units < 0 else 'long'
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Generate a random unique id using uuid library
        unique_id = str(uuid.uuid4())

        # Limit the id length to first 8 digits
        unique_id = unique_id[:8]

        order_id = f"{instrument}_{position}_{order_type.value}_{timestamp}_{unique_id}"
        return order_id
    

    def _create_order_record(self, instrument: str, units: float, order_type: OrderType, 
                           price: Optional[float] = None, stop_loss: Optional[float] = None,
                           take_profit: Optional[float] = None, time_in_force: str = "GTC") -> OrderRecord:
        
        """ Creates an instance of the OrderRecord class for the current Order. Used in all Order creation functions. """
        
        order_id = self.generate_order_id(instrument, units, order_type)

        record = OrderRecord(
            order_id=order_id,
            instrument=instrument,
            units=units,
            order_type=order_type,
            status=OrderStatus.PENDING,
            created_at=datetime.now(),
            price=price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            time_in_force=time_in_force
        )
        
        return record
    

    def _validate_time_in_force(self, timeInForce:str) -> None:

        """ Utility Function to Validate that the User passed in a proper TimeInForce Parameter. """

        if timeInForce not in self.valid_time_in_force:
            raise V20Error(f"Invalid TimeInForce: {timeInForce}. Must be one of the following: {self.valid_time_in_force}")
        

    def create_market_order(self, instrument: str, units: float, timeInForce: Optional[str] = 'GTC') -> Dict:

        """ Creates a Market Order & adds to order history. Sends order_data back in valid format to make a request to Oanda API. """

        if timeInForce is not 'GTC':
            self._validate_time_in_force(timeInForce)
        
        # Create a record of the order
        record = self._create_order_record(instrument, units, OrderType.MARKET, time_in_force=timeInForce)

        # Create order data matching the OANDA API format:
        order_data = {
            "order": {
                "units": str(units),
                "instrument": instrument,
                "timeInForce": timeInForce,
                "type": "MARKET",
                "positionFill": "DEFAULT"
            }
        }

        # Add order_data to the record
        record.order_data = order_data

        # Track the Order (need to implement this)
        self._track_order(record)

        # Return order_data
        return order_data



    def create_limit_order(self, instrument: str, units: float, price: float, timeInForce: Optional[str] = 'GTC') -> Dict:
        """ Creates a Limit Order & adds to order history. Sends order_data back in valid format to make a request to Oanda API. """

        if timeInForce is not 'GTC':
            self._validate_time_in_force(timeInForce)
        
        # Create a record of the order
        record = self._create_order_record(instrument, units, OrderType.LIMIT, price=price, time_in_force=timeInForce)

        # Create order data matching the OANDA API format:
        order_data = {
            "order": {
                "units": str(units),
                "instrument": instrument,
                "price": str(price),
                "timeInForce": timeInForce,
                "type": "LIMIT",
                "positionFill": "DEFAULT"
            }
        }

        # Add order_data to the record
        record.order_data = order_data

        # Track the Order (need to implement this)
        self._track_order(record)

        # Return order_data
        return order_data
    

    def create_market_oco_order(self, instrument: str, units: float, tp_price: float, sl_price: float, timeInForce: Optional[str] = 'GTC') -> Dict:
        """ Creates a Market OCO Order & adds to order history. Sends order_data back in valid format to make a request to Oanda API. """
        
        if timeInForce is not 'GTC':
            self._validate_time_in_force(timeInForce)
        
        # Create a record of the order
        record = self._create_order_record(
            instrument, units, OrderType.MARKET_OCO, 
            stop_loss=sl_price, take_profit=tp_price, time_in_force=timeInForce)
        
        # Create Order Data
        order_data = {
                    "order": {
                        "stopLossOnFill": {
                        "timeInForce": timeInForce,           # Could have a different time in force for stop loss if you need to
                        "price": sl_price
                        },
                        "takeProfitOnFill": {
                        "price": tp_price
                        },
                        "timeInForce": timeInForce,
                        "instrument": instrument,
                        "units": str(units),
                        "type": "MARKET",
                        "positionFill": "DEFAULT"
                        }
                    }
        
        # Add order_data to the record
        record.order_data = order_data

        # Track the Order (need to implement this)
        self._track_order(record)

        # Return order_data
        return order_data


    def create_limit_oco_order(self, instrument: str, units: float, price:float, tp_price: float, sl_price: float, timeInForce: Optional[str] = 'GTC') -> Dict:
        """ Creates a Limit OCO Order & adds to order history. Sends order_data back in valid format to make a request to Oanda API. """
        
        self._validate_time_in_force(timeInForce)
        
        # Create order record
        record = self._create_order_record(
            instrument, units, OrderType.LIMIT_OCO, 
            price=price, stop_loss=sl_price, take_profit=tp_price, time_in_force=timeInForce)
        
        # Create order data
        order_data = {
                    "order": {
                        "price": price,
                        "stopLossOnFill": {
                        "timeInForce": timeInForce,           # Could have a different time in force for stop loss if you need to
                        "price": sl_price
                        },
                        "takeProfitOnFill": {
                        "price": tp_price
                        },
                        "timeInForce": timeInForce,
                        "instrument": instrument,
                        "units": str(units),
                        "type": "LIMIT",
                        "positionFill": "DEFAULT"
                        }
                    }

        # Add order_data to the record
        record.order_data = order_data

        # Track the Order (need to implement this)
        self._track_order(record)

        # Return order_data
        return order_data



    def create_default_oco_order(self, account_size: float, instrument: str, side: str, price: float, sl_pips: float, pip_value: Optional[float] = 0.0001,
                                 limit_price: Optional[float] = None, calc_levels_with_limit_price: Optional[bool] = False, timeInForce: Optional[str] = 'GTC'):
        
        """ 
        Will generate stop loss and take profit prices based on risk measurements and default order type passed in. 

        Gives the Ability to:
        1. Place a market oco order if its default
        2. Place a limit oco order if its default & given option to calculate risk-based tp and sl levels using either limit price or current price (price)
        """

        if timeInForce is not 'GTC':
            self._validate_time_in_force(timeInForce)
    

        # Handle Logic for a Market Default OCO Order
        if self.default_oco_order_type == 'MARKET':

            # Calculate Position Size
            units = self.calculate_position_size(account_size, side, sl_pips, pip_value)

            # Calculate and Recieve the Take Profit and Stop Loss Prices Based on Risk Measures
            tp_price, sl_price = self.generate_risk_based_oco_levels(side, price, sl_pips)


            # Create the Order Record
            record = self._create_order_record(instrument, units, OrderType.MARKET_OCO, 
            price=price, stop_loss=sl_price, take_profit=tp_price, time_in_force=timeInForce,
            comment="Risk-Based MARKET OCO, Levels Calculated Based on Market Price")
            
            
            # Create the Order_Data Object to be submitted to Oanda API
            order_data = {
                    "order": {
                        "stopLossOnFill": {
                        "timeInForce": timeInForce,
                        "price": sl_price
                        },
                        "takeProfitOnFill": {
                        "price": tp_price
                        },
                        "timeInForce": timeInForce,
                        "instrument": instrument,
                        "units": str(units),
                        "type": "MARKET",
                        "positionFill": "DEFAULT"
                        }
                    }
            
            record.order_data = order_data

            self._track_order()

            return order_data

        #Handle logic for a LIMIT Default OCO order where Stop Loss and Take Profit Levels are calculated from the limit price
        elif self.default_oco_order_type == "LIMIT" and calc_levels_with_limit_price:

            # Calculate Position Size
            units = self.calculate_position_size(account_size, side, sl_pips, pip_value)

            # Calculate and Recieve the Take Profit and Stop Loss Prices Based on Risk Measures
            tp_price, sl_price = self.generate_risk_based_oco_levels(side, price, sl_pips)


            # Create the Order Record
            record = self._create_order_record(instrument, units, OrderType.MARKET_OCO, 
            price=price, stop_loss=sl_price, take_profit=tp_price, time_in_force=timeInForce,
            comment="Risk-Based LIMIT OCO, Levels Calculated Based on Limit Price")


            # Create the Order_Data Object to be submitted to Oanda API
            order_data = {
                    "order": {
                        "price": price,
                        "stopLossOnFill": {
                        "timeInForce": timeInForce,
                        "price": sl_price
                        },
                        "takeProfitOnFill": {
                        "price": tp_price
                        },
                        "timeInForce": timeInForce,
                        "instrument": instrument,
                        "units": str(units),
                        "type": "LIMIT",
                        "positionFill": "DEFAULT"
                        }
                    }
            
            record.order_data = order_data

            self._track_order()

            return order_data

        elif self.default_oco_order_type == "LIMIT" and calc_levels_with_limit_price == False:

            # Calculate Position Size
            units = self.calculate_position_size(account_size, side, sl_pips, pip_value)

            # Calculate and Recieve the Take Profit and Stop Loss Prices Based on Risk Measures
            tp_price, sl_price = self.generate_risk_based_oco_levels(side, price, sl_pips)


            # Create the Order Record
            record = self._create_order_record(instrument, units, OrderType.LIMIT_OCO, 
            price=price, stop_loss=sl_price, take_profit=tp_price, time_in_force=timeInForce,
            comment="Risk-Based LIMIT OCO, Levels Calculated Based on Market Price")


            # Create the Order_Data Object to be submitted to Oanda API
            order_data = {
                    "order": {
                        "price": price,
                        "stopLossOnFill": {
                        "timeInForce": timeInForce,
                        "price": sl_price
                        },
                        "takeProfitOnFill": {
                        "price": tp_price
                        },
                        "timeInForce": timeInForce,
                        "instrument": instrument,
                        "units": str(units),
                        "type": "LIMIT",
                        "positionFill": "DEFAULT"
                        }
                    }
            
            record.order_data = order_data

            self._track_order()

            return order_data


    def calculate_position_size(self, account_size: float, side: str, sl_pips:float, pip_value) -> Tuple[float, float]:
        
        risk_amount = account_size * (self.percent_risk_per_trade/100)

        position_size = int(risk_amount/(sl_pips * pip_value))

        if side == "short":
            position_size *= -1

        return position_size
    

    def generate_risk_based_oco_levels(self, side: str, price: float, sl_pips: float):

        risk_to_reward = int(self.risk_to_reward.split(":")[1])
        
        if side == "long":
            sl_price = price - sl_pips
            tp_price = price + (sl_pips * risk_to_reward)
        
        if side == "short":
            sl_price = price + sl_pips
            tp_price = price - (sl_pips * risk_to_reward)


        return tp_price, sl_price


    def _track_order(self, record: OrderRecord) -> None:
        """ Add Placed Order to All Tracking Objects. Set current_order_id to the most recently placed order. This method should be called within all order placement methods. """

        self.order_history[record.order_id] = record
        self.active_orders[record.order_id] = record
        self.current_order_id = record.order_id

    """
    Need to experiment and then add the following functionality as follows:
    1. Need a way to add the response data from a request onto the OrderRecord and also need a way to deal with failed orders, pending orders, and all other types as well
    2. Need a way to make replacement orders efficiently
    3. Add other functionality as you go and keep testing
    """

    def create_replacement_order(self):
        pass

    def handle_response(self):
        pass

    def add_response_to_record(self):
        pass





    


