import pandas as pd
import numpy as np

from typing import List
from typing import Dict
from typing import Union
from typing import Tuple
from typing import Optional

from pandas.core.groupby import DataFrameGroupBy
from pandas.core.window import RollingGroupby



"""
This object will manage, clean and wrangle all the data coming into the bot from the API. It will add it to a dataframe
called the stock_frame which is an object that will manage all assets along with making sure indicators are given proper rolling
windows and updated prices. It will be responsible for updating the dataframe as well with the most recent prices. This management 
is done here because it could get complicated to do it elsewhere as there are a lot of pandas operations involved and you want to 
make sure the dataframe doesn't get messed up so we have a separate object that deals with it. 

The goal behind this is giving us an easy framework for storing data, grouping data, and getting it ready for doing a lot of operations on it. 
"""


#underscores in front indicate private variables that should not be accessed outside this class as their functionality exists for the current instance
class StockFrame():

    def __init__(self, data: List[dict]) -> None:

        self._data = data
        self._frame: pd.DataFrame = self.create_frame()
        self._symbol_groups: DataFrameGroupBy = None
        self._symbol_rolling_groups: RollingGroupby = None


    #Returns the stock_frame
    @property
    def frame(self) -> pd.DataFrame:
        return self._frame
    

    @property
    def symbol_groups(self) -> DataFrameGroupBy:

        """
        Returns the data from the dataframe but it is grouped by the symbols as the key. Think of this as splitting this big dataframe
        which has all the price data for a bunch of assets and making internal mini-tables that are grouped based on the symbols. So now
        after after this we have little mini tables inside a bigger stockframe into which prices are going and being updated. 
        """

        #create symbol groups by the symbol as key, and the ...
        self._symbol_groups = self._frame.groupby(by="symbol", as_index=False, sort=True)

        return self._symbol_groups


    def symbol_rolling_groups(self, size: int) -> RollingGroupby:

        """
        This function adds a rolling window to each of the symbol groups above for calculating indicators. Again, this rolling window
        is just saying okay for each of the mini-tables based on the symbols that I have, I want you to look at (size) amount of current
        rows and perform some operation on them (this will be done in indicators object)

        We must first check if there are symbol groups and if not create them and then proceed to create rolling windows
        for each of those symbol groups based on the window size specified by the user. 
        """

        if not self._symbol_groups:
            self.symbol_groups
        
        #Now that we have confirmed that the symbol groups exist, we add a rolling window to each of them using size
        self._symbol_rolling_groups = self._symbol_groups.rolling(size)

        #rolling windows have been created and added for each group so now we just have to return the symbol groups with their windows
        return self._symbol_rolling_groups


    def create_frame(self) -> pd.DataFrame:

        """
        Note that the data being fed into the stockframe is from the grab historical prices method from the robot which
        recall interacts with the API itself. Thus, we need to organize those historical prices properly in that method and then
        pass that data into the stockframe to have a standardized method for passing nd retrieving data. 
        """

        #Make the dataframe using the data passed in when StockFrame object was initialized
        df = pd.DataFrame(data=self._data)

        """
        Now given our current dataframe, we want to do a few operations with it namely to parse the datetime column because we might 
        get dataframe from different timeframes and thus it is good to be able to parse the datetime section to have properly formatted
        timestamps. Second we want to make sure it has a multi index making it easier to grab data from the frame.
        """

        df = self._parse_datetime_column(dataframe=df)
        df = self._set_multi_index(dataframe=df)

        return df

    
    def _parse_datetime_column(self, dataframe: pd.DataFrame) -> pd.DataFrame:

        #convert the datetime column in the dataframe from unix to datetime objects because originally we put timestamps
        dataframe['datetime'] = pd.to_datetime(dataframe['datetime'], utc=True)

        return dataframe
    
    """
    The assumption here is that we are going to have multiple assets within the dataframe and thus we need to set a
    multi-index via which we can extract data more easily depending on both the asset and the time.
    """
    def _set_multi_index(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        
        dataframe = dataframe.set_index(keys=['symbol', 'datetime'])

        return dataframe
    
    # Need to update this method because how I am sending data back to this is different now
    def add_rows(self, data: dict) -> None:

        column_names = ['open', 'high', 'low', 'close', 'volume']

        #loop through all symbols in the dict; rmr these are the keys
        for instrument in data:

            #get the proper timestamp for the incoming data
            # time_stamp = pd.to_datetime(data[symbol]['candles'][0]['time'], unit='ms', origin='unix')

            row_id = (instrument, instrument['datetime'])

            row_values = [
                data[instrument]['open'],
                data[instrument]['high'],
                data[instrument]['low'],
                data[instrument]['close'],
                data[instrument]['volume']
            ]

            new_row = pd.Series(data=row_values)

            #Add the row
            self.frame.loc[row_id, column_names] = new_row.values
            self.frame.sort_index(inplace=True)

    
    def do_indicators_exist(self, column_names: List[str]) -> bool: 
        pass



    