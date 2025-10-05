
from typing import List
from typing import Dict
from typing import Union
from typing import Tuple
from typing import Optional


# import oandapyV20.endpoints.positions as positions
# from oandapyV20.exceptions import V20Error

"""
This object manages the entire portfolio so that includes all positions, total margin for the account, certain risk metrics
for the portfolio as a whole along with making sure margin requirements are good and that we aren't putting up multiple positions
for any one given asset. 
"""

class Portfolio():

    def __init__ (self, account_number: Optional[str]):
        
        #positions will be a dictionary where every key is an instrument we have an open position for & its value is a list of positions
        self.positions = {}
        self.positions_count = 0
        self.market_value = 0.0
        self.profit_loss = 0.0

        self.account_number = account_number

    """
    Adds one position
    
    Note: the first line in the function resets all positions for a given asset so this means 
    it is impossible to add multiple positons for a single asset. This might be a bad thing because 
    if you have a position open for a given asset, you want to be able to get an error saying position already open,
    and that you cannot add another one but this function erases the current position so idk that needs to be fixed.
    """
    def add_position(self, symbol:str, asset_type: str, type: str, quantity: int = 0, purchase_price: float = 0.0, purchase_date = None) -> dict:
        
        self.positions[symbol] = {}
        self.positions[symbol]['symbol'] = symbol
        self.positions[symbol]['asset_type'] = asset_type
        self.positions[symbol]['type'] = type
        self.positions[symbol]['purchase_date'] = purchase_date
        self.positions[symbol]['quantity'] = quantity
        self.positions[symbol]['purchase_price'] = purchase_price

        return self.positions


    #Add a bunch of positions at once
    def add_positions(self, positions: List[dict]) -> dict:
        
        if isinstance(positions, list):
            
            for position in positions:
                self.add_position(
                    symbol = position['symbol'],
                    asset_type = position['asset_type'],
                    quantity = position.get("quantity", 0),          #We use .get to try to get a value and if that value doesn't exist, we have a default argument
                    purchase_price = position.get("purchase_price", 0.0),
                    purchase_date = position.get("purchase_date", None)
                )

            return self.positions
        
        else:
            raise TypeError("Must enter a list of dictionaries with ['symbol', 'asset_type', 'quantity', 'purchase_price', 'purchase_date=None'] as keys")


    #removes position
    def remove_position(self, symbol:str) -> Tuple[bool, str]:
        
        if symbol in self.positions:
            del self.positions[symbol]
            return (True, f"Symbol {symbol} was successfully removed.")
    

    #checks if a specified symbol is in the portfolio
    def in_portfolio(self, symbol:str) -> bool:

        if symbol in self.positions:
            return True
        else:
            return False


    def total_allocation(self):
        pass


    def risk_exposure(self):
        pass


    #need to finish the Trade class first to determine if trade is long or short and then determine profitablility
    def is_profitable(self, symbol: str, current_price: float) -> bool:
        pass


        



    # @property
    # def get_all_positions(self):
    #     req = positions.PositionList(accountID=self.account_number)
    #     self.client.request(req)
    #     return req.response

    # @property
    # def get_open_positions(self):
    #     req = positions.OpenPositions(accountID=self.account_number)
    #     self.client.request(req)
    #     return req.response
    

    # def get_asset_position_details(self, instrument):
    #     req = positions.PositionDetails(self.account_number, instrument)
    #     self.client.request(req)
    #     return req.response


    # def close_position(self, instrument):
    #     pass