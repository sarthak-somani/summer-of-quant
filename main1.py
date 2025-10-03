import pandas as pd
import numpy as np
#import pandas_ta as ta
from backtester import BackTester


def process_data(data):
    """
    Process the input data and return a dataframe with all the necessary indicators and data for making signalss.

    Parameters:
    data (pandas.DataFrame): The input data to be processed.

    Returns:
    pandas.DataFrame: The processed dataframe with all the necessary indicators and data.
    """
    # Moving Average parameters
    short_window = 20
    long_window = 50
    data['SMA_short'] = data['close'].rolling(window=short_window).mean()
    data['SMA_long'] = data['close'].rolling(window=long_window).mean()
    
    # RSI parameters
    rsi_window = 14
    
    # Calculate price change
    delta = data['close'].diff()
    
    # Separate gains and losses
    gain = (delta.where(delta > 0, 0)).rolling(window=rsi_window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=rsi_window).mean()
    
    # Calculate Relative Strength (RS) and RSI
    rs = gain / loss
    data['RSI'] = 100 - (100 / (1 + rs))
    
    return data


def strat(data):
    """
    Create a strategy based on indicators or other factors.

    Parameters:
    - data: DataFrame
        The input data containing the necessary columns for strategy creation.

    Returns:
    - DataFrame
        The modified input data with an additional 'signals' column representing the strategy signals.
    """
    data['signals'] = 0
    position = 0
    
    # RSI threshold
    rsi_threshold = 50
    
    # A buy signal occurs on an upward SMA cross AND RSI is above the threshold
    buy_signals = np.where(
        (data['SMA_short'] > data['SMA_long']) & 
        (data['SMA_short'].shift(1) <= data['SMA_long'].shift(1)) &
        (data['RSI'] > rsi_threshold), 
        1, 0)
    
    # A sell signal occurs on a downward SMA cross AND RSI is below the threshold
    sell_signals = np.where(
        (data['SMA_short'] < data['SMA_long']) & 
        (data['SMA_short'].shift(1) >= data['SMA_long'].shift(1)) &
        (data['RSI'] < rsi_threshold),
        -1, 0)

    combined_signals = buy_signals + sell_signals

    for i in range(len(data)):
        if combined_signals[i] == 1:
            if position == -1:
                data.at[i, 'signals'] = 2 
                position = 1
            elif position == 0:
                data.at[i, 'signals'] = 1
                position = 1
        
        elif combined_signals[i] == -1:
            if position == 1:
                data.at[i, 'signals'] = -2
                position = -1
            elif position == 0:
                data.at[i, 'signals'] = -1
                position = -1
                
    return data

def main():
    data = pd.read_csv("BTC_2019_2023_1d.csv")
    processed_data = process_data(data) # process the data
    result_data = strat(processed_data) # Apply the strategy
    csv_file_path = "final_data.csv" 
    result_data.to_csv(csv_file_path, index=False)

    bt = BackTester("BTC", signal_data_path="final_data.csv", master_file_path="final_data.csv", compound_flag=1)
    bt.get_trades(1000)

    # print trades and their PnL
    for trade in bt.trades: 
        print(trade)
        print(trade.pnl())

    # Print results
    stats = bt.get_statistics()
    for key, val in stats.items():
        print(key, ":", val)


    #Check for lookahead bias
    print("Checking for lookahead bias...")
    lookahead_bias = False
    for i in range(len(result_data)):
        if result_data.loc[i, 'signals'] != 0:  # If there's a signal
            temp_data = data.iloc[:i+1].copy()  # Take data only up to that point
            temp_data = process_data(temp_data) # process the data
            temp_data = strat(temp_data) # Re-run strategy
            if temp_data.loc[i, 'signals'] != result_data.loc[i, 'signals']:
                print(f"Lookahead bias detected at index {i}")
                lookahead_bias = True

    if not lookahead_bias:
        print("No lookahead bias detected.")

    # Generate the PnL graph
    bt.make_trade_graph()
    bt.make_pnl_graph()
    
if __name__ == "__main__":
    main()