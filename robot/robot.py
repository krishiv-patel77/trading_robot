import pandas as pd
import time as true_time
import pprint
import re
import signal
import sys

from datetime import datetime
from datetime import timezone
from datetime import time
from datetime import timedelta

from typing import List
from typing import Dict
from typing import Union
from typing import Optional

from oandapyV20 import API

from robot.stock_frame import StockFrame
from robot.trades import Trade, OrderType
from robot.portfolio import Portfolio
from robot.indicator import Indicators

from strategies.strategy import Strategy

import oandapyV20
import oandapyV20.endpoints.orders as Orders_EDPT
import oandapyV20.endpoints.instruments as Instruments_EDPT
import oandapyV20.endpoints.accounts as Accounts_EDPT
import oandapyV20.endpoints.positions as Positions_EDPT
import oandapyV20.endpoints.pricing as Pricing_EDPT
import oandapyV20.endpoints.trades as Trades_EDPT
from oandapyV20.exceptions import V20Error


"""
The Robot Class will be dealing with all main functionality. This includes tampering with the above 
objects. The methods for accessing the properties of the above objects will be contained in their respective
classes, however, tampering with them for the overall strategy will be executed within Robot.
"""

class Robot():

    def __init__(self, 
                 ACCESS_TOKEN: str, account_id: str, timeframe: str, percent_risk_per_trade: float, 
                 risk_to_reward: str, strategy: Strategy, default_oco_order_type: Optional[OrderType] = OrderType.MARKET, paper_trading: bool = True) -> None:
        
        """
        Initializes a new robot which can be applied on the given account with the given access token. 
        
        Also starts a new streaming session which establishes a realtime data feed for the instruments provided
        which can be accessed using the Intruments Class. 

        Initializes an asset object which will deal with establishing a live data feed and updating prices. 

        Paper trading can be an option as well
        """

        # Settings:
        self.token = ACCESS_TOKEN
        self.account_id = account_id
        self.paper = paper_trading
        self.valid_timeframes = [
            'S5',   # 5 second candlesticks, minute alignment
            'S10',  # 10 second candlesticks, minute alignment
            'S15',  # 15 second candlesticks, minute alignment
            'S30',  # 30 second candlesticks, minute alignment
            'M1',   # 1 minute candlesticks, minute alignment
            'M2',   # 2 minute candlesticks, hour alignment
            'M4',   # 4 minute candlesticks, hour alignment
            'M5',   # 5 minute candlesticks, hour alignment
            'M10',  # 10 minute candlesticks, hour alignment
            'M15',  # 15 minute candlesticks, hour alignment
            'M30',  # 30 minute candlesticks, hour alignment
            'H1',   # 1 hour candlesticks, hour alignment
            'H2',   # 2 hour candlesticks, day alignment
            'H3',   # 3 hour candlesticks, day alignment
            'H4',   # 4 hour candlesticks, day alignment
            'H6',   # 6 hour candlesticks, day alignment
            'H8',   # 8 hour candlesticks, day alignment
            'H12',  # 12 hour candlesticks, day alignment
            'D',    # 1 day candlesticks, day alignment
            'W',    # 1 week candlesticks, aligned to start of week
            'M'     # 1 month candlesticks, aligned to first day of the month
        ]


        # Risk Metrics for Trade Client
        self.percent_risk_per_trade = percent_risk_per_trade
        self.risk_to_reward = risk_to_reward
        self.default_oco_order_type = default_oco_order_type


        # Set timeframe for historical prices and event loop sleep time
        if timeframe in self.valid_timeframes:
            self.timeframe = timeframe
        else:
            raise ValueError(f"Enter a valid timeframe -> {self.valid_timeframes}")
        

        # REST & Streaming API Base URLS:
        if self.paper == True:
            self.rest_base = "https://api-fxpractice.oanda.com"
            self.streaming_base = "https://stream-fxpractice.oanda.com"
        else:
            self.rest_base = "https://api-fxtrade.oanda.com"
            self.streaming_base = "https://stream-fxtrade.oanda.com"


        #instantiate objects
        self.client: API = self._create_session()
        self.historical_prices: dict = {}

        # Establish variables for other nodes for instantiation later
        self.TradeClient = None 
        self.StockFrame = None 
        self.Indicators = None
        self.Portfolio = None

        # Parameter for running the robot
        self.running = False

        # Strategy Parameter
        self.Strategy = strategy
        self.instruments = self.Strategy.instruments



    def _create_session(self) -> API:
        if self.paper == True:
            envr = "practice"
        else:
            envr = "live"

        client = API(access_token=self.token, environment=envr)
        return client


    @property
    def current_market_session(self) -> List:
        """Need to define session and hours logic + holiday logic as well. Return a list where the first element is the current time and the rest are the active sessions. """

        #         | Session      | Open Time (UTC) | Close Time (UTC) | Notes                       |
        # | ------------ | --------------- | ---------------- | --------------------------- |
        # | **Tokyo**    | 00:00           | 09:00            | Asian session               |
        # | **London**   | 07:00           | 16:00            | Overlaps Tokyo & NY         |
        # | **New York** | 13:00           | 22:00            | Overlaps London             |
        # | **Sydney**   | 21:00           | 06:00 (next day) | Technically spans two dates |

        sessions = {
                    "Tokyo":   (time(0, 0),  time(9, 0)),
                    "London":  (time(7, 0),  time(16, 0)),
                    "New York":(time(13, 0), time(22, 0)),
                    "Sydney":  (time(21, 0), time(6, 0)),
                    }
        
        right_now = datetime.now(timezone.utc)
        current_time = right_now.time()
        weekday = right_now.weekday()  # Monday=0, Sunday=6


        active_sessions = [right_now.strftime("%Y-%m-%d %H:%M:%S UTC")]


        # Market closed from Friday 22:00 UTC to Sunday 22:00 UTC
        if (weekday == 5 and current_time >= time(22, 0)) or (weekday == 6 and current_time < time(22, 0)):
            active_sessions.append("Market Closed")
            return active_sessions

        for session, (start, end) in sessions.items():
            if start < end:  # Same day
                if start <= current_time < end:
                    active_sessions.append(session)

            else:  # Overnight session 
                if current_time >= start or current_time < end:
                    active_sessions.append(session)

        return active_sessions
    

    def _create_indicator_object(self) -> Indicators:
        
        Indicator_Client = Indicators(self.StockFrame)

        # Initialize the indicators based on strategy requirements
        requested_indicators = self.Strategy.request_indicators()

        for indicator in requested_indicators:

            # Get the key value for the requested indicator
            func = Indicator_Client.all_indicators[indicator]

            # Call the function (key value) which should initialize it and put it in current_indicators 
            func()

            # Get the signals for the given indicator
            signals = self.Strategy.get_signal_parameters_for_indicator(indicator)

            # Set those signals within the indicator class
            Indicator_Client.set_indicator_signals(signals['indicator'], signals['buy_threshold'], signals['sell_threshold'],
                                                 signals['buy_operator'], signals['sell_threshold'])

        return Indicator_Client


    def _create_stock_frame(self) -> StockFrame:
        """ Initialize the StockFrame with the Instruments Passed In. """
        
        data = self.grab_historical_prices(self.instruments)
        stockframe = StockFrame(data)
        return stockframe


    def _create_trade_client(self) -> Trade:
        """ Initialize the Trade Client with Risk Metrics. """
        
        trade_client = Trade(self.percent_risk_per_trade, self.risk_to_reward, self.default_oco_order_type)
        return trade_client


    def _create_portfolio(self) -> Portfolio:
        """ Initialize the Portfolio """

        portfolio = Portfolio()
        return portfolio


    def grab_historical_prices(self, instruments: List[str]) -> List[Dict]:
        
        """
        Grab historical prices for all instruments to populate the StockFrame
        """

        data: List[Dict] = []

        # Adjust count based on timeframe
        count_mapping = {
            'S5': 1000,   # ~1.4 hours
            'S10': 1000,  # ~2.8 hours  
            'S15': 1000,  # ~4.2 hours
            'S30': 1000,  # ~8.3 hours
            'M1': 500,    # ~8.3 hours
            'M5': 400,    # ~33 hours
            'M15': 350,   # ~87 hours
            'M30': 300,   # ~6.25 days
            'H1': 250,    # ~10.4 days
            'H4': 200,    # ~33 days
            'D': 200,     # ~6.7 months
            'W': 150,     # ~2.9 years
            'M': 100      # ~8.3 years
        }

        for instrument in instruments:

            params = {"count": count_mapping.get(self.timeframe, 300),  # Default to 300
                      "granularity": self.timeframe}
            
            r = Instruments_EDPT.InstrumentCandles(instrument=instrument, params=params)

            self.client.request(r)

            for candle in r.response['candles']:
                
                obj_to_append = {
                    'symbol': instrument,
                    'datetime': candle['time'], 
                    'open': float(candle['mid']['o']),    # Convert to float
                    'high': float(candle['mid']['h']),    # Convert to float
                    'low': float(candle['mid']['l']),     # Convert to float
                    'close': float(candle['mid']['c']),   # Convert to float
                    'volume': candle['volume']  # Volume should already be numeric
                }

                data.append(obj_to_append)

        return data


    def start(self, start_utc_time: datetime):

        self._wait_until_start_time(start_utc_time)

        # Establish Connection to Other Nodes of Program
        self.TradeClient = self._create_trade_client()
        self.StockFrame = self._create_stock_frame()
        self.Indicators = self._create_indicator_object()
        self.Portfolio = self._create_portfolio()

        # Set the time delta for waiting for each candlestick
        delta = self._set_timedelta()

        if self.paper == True:
            mode = "PAPER_TRADING (demo)"
        else:
            mode = "LIVE TRADING"

        print("-------------------------------------------------")
        print("Starting Bot...")
        print(f"REST Endpoint:         {self.rest_base}")
        print(f"Streaming Endpoint:    {self.streaming_base}")
        print(f"Mode:                  {mode}")
        print(f"Instruments:            {self.instruments}")
        print(f"Stream Started:        {datetime.today()}")
        #Add indicator settings + risk controls + account snapshot
        print("-------------------------------------------------")

        self.running = True

        # Set a counter to increment by delta for each iteration of the loop
        delta_counter = delta


        # Execute the main loop
        try:
            # Assume we want to trade NY Session Open so at 9:30 AM
            while True:

                self._wait_for_next_candle(start_utc_time, delta_counter)

                # Fetch most recent candlestick data
                current_candles = self.fetch_most_recent_candlesticks()

                # Add data to stock frame
                self.StockFrame.add_rows(data=current_candles)

                # refresh indicators
                self.Indicators.refresh()

                # check signals within the Indicator class (should return a signal for each instrument that the strategy trades or None if no signals)
                signals = self.Indicators.check_signals()

                # pass in signals to Strategy and check if entry conditions have been met (Logic for entry conditions because multiple indicators must be taken into account)
                entry_signals = self.Strategy.check_entry_conditions(signals)

                # handle logic for buy or sell signals
                for signal in entry_signals:

                    if signal['action'] is not None:

                        # Now you need the strategy class to define what kind of order to make and based on that you will have to use self.TradeClient to fetch order_data
                        # Then call the place order method within the robot class
                        # Then add tracking and printing to the console mechanism which will ensure everything is proper
                        # Then add error handling logic as well later on
                        pass

                    # handle logic for no signals
                    else:
                        continue

                delta_counter += delta
                        
        except KeyboardInterrupt:
            print("Keyboard Interrupt Detected. Stopping Bot...")
            self.stop()


    def stop(self):
        self.running = False
        print("Robot Stopped")


    def _wait_until_start_time(self, start_utc_datetime: datetime):
        """ Waits until the start datetime to start the robot. Must check 3 cases: 1. start_datetime is less than right now, greater than right now or equal to right now. """

        # start a loop to run until we reach target time
        while True:

            # get the current UTC time
            right_now = datetime.now(timezone.utc)

            # Catch invalid start_datetime
            if start_utc_datetime.date() < right_now.date():
                
                raise ValueError('Cannot start in the past. Please Enter a Future Date or Today.')
            

            # when we reach the target time, exit the loop 
            if start_utc_datetime.date() == right_now.date() and start_utc_datetime.time() == right_now.time():
                print(f"Target time reached! Starting loop at {right_now.strftime('%Y-%m-%d %H:%M:%S UTC')}")
                break

            # if start time has passed today, wait until tomorrow
            if start_utc_datetime.time() < right_now.time():
                start_utc_datetime += timedelta(days=1)

            # Calculate seconds until target time
            wait_seconds = (start_utc_datetime - right_now).total_seconds()
            print(f"Waiting {wait_seconds:.0f} seconds until {start_utc_datetime.strftime('%Y-%m-%d %H:%M:%S UTC')}...")

            # Sleep in chunks to allow for interruption
            sleep_chunk = min(60, wait_seconds)  # Sleep max 60 seconds at a time
            print(f"Sleeping for {sleep_chunk} seconds...")
            true_time.sleep(sleep_chunk)


    def fetch_most_recent_candlesticks (self) -> Dict:   # Return a Dict that can be passed into add_rows method in StockFrame
        """ Fetches the most recent candlestick for all instruments when it is completed and returns the data back. """

        data: Dict = {}

        params = {"count": 1,
                  "granularity": self.timeframe}

        for instrument in self.instruments:
            
            # Make the request object
            r = Instruments_EDPT.InstrumentsCandles(instrument=instrument, params=params)

            # Send the request
            self.client.request(r)

            for candle in r.response['candles']:
                
                obj_to_append = {
                    'symbol': instrument,
                    'datetime': candle['time'], 
                    'open': float(candle['mid']['o']),    # Convert to float
                    'high': float(candle['mid']['h']),    # Convert to float
                    'low': float(candle['mid']['l']),     # Convert to float
                    'close': float(candle['mid']['c']),   # Convert to float
                    'volume': candle['volume']  # Volume should already be numeric
                }

            data[instrument] = obj_to_append

            true_time.sleep(1)

        return data



    
    def _parse_timeframe(self):
        """ Parses the timeframe and turns it into the window [S, M, H, D] and the interval which is a digit. """

        if self.timeframe in ['D', 'W', 'M']:
            return self.timeframe, 1
        
        # Use a regex to create 2 groups, one which detects the frame as any letter in the set [SMHD] and the next which detects all digits following the frame. 
        match = re.match(r'([SMH])(\d+)', self.timeframe)

        if match:
            frame, interval = match.groups()
            return frame, int(interval)
        

    def _set_timedelta(self):
        """ Set the time delta for when we need to fetch the candles by parsing the timeframe parameter. """

        frame, interval = self._parse_timeframe()

        if frame == 'D':
            return timedelta(days=1)
        
        if frame == 'W':
            return timedelta(days=7)
        
        if self.timeframe == 'M':
            return timedelta(days=30)
        
        if frame == 'S':
            return timedelta(seconds=interval)
        
        if frame == 'H':
            return timedelta(hours=interval)
        
        if frame == 'M':
            return timedelta(minutes=interval)


    def _wait_for_next_candle(self, start_time: datetime, delta: timedelta) -> None:
        """ Waits until it is time for fetch the next candle. """

        next_candle_time = start_time + delta

        # start a loop to run until we reach target time
        while True:

            # get the current UTC time
            right_now = datetime.now(timezone.utc)
            
            # when we reach the target time, exit the loop 
            if next_candle_time.time() == right_now.time():
                break

            # Calculate seconds until target time
            wait_seconds = (next_candle_time - right_now).total_seconds()
            print(f"Waiting {wait_seconds:.0f} seconds until next candle at {next_candle_time.strftime('%H:%M:%S UTC')}...")

            # Sleep in chunks to allow for interruption
            sleep_chunk = min(60, wait_seconds)  # Sleep max 60 seconds at a time
            true_time.sleep(sleep_chunk)

            








"""
Things to add:
1. Error handling
### Done ### 2. Run method for the overall event loop
### Done ### 3. Okay so I need to get the required indicators from the strategy class and initialize those indicators when I initialize my Indicator object
### Done ### 4. Need to implement fetch most recent candlestick method
### Done ### 5. Need to fix the add_rows method within the stockframe
6. Need to implement a check_signals method within the Indicator class (first need to make a dummy strategy, prolly SMA crossover)
7. Need to add unit testing for this 
"""


