import pandas as pd
import numpy as np

def add_sma(df, windows=[50, 200]):
    """Adds Simple Moving Averages to the DataFrame"""
    for window in windows:
        if len(df) >= window:
            df[f'SMA_{window}'] = df['Close'].rolling(window=window).mean()
        else:
            df[f'SMA_{window}'] = np.nan
    return df

def add_rsi(df, window=14):
    """Calculates and adds Relative Strength Index (RSI)"""
    if len(df) < window:
        df['RSI'] = np.nan
        return df
        
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
    
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df

def add_macd(df, fast=12, slow=26, signal=9):
    """Calculates MACD and Signal Line"""
    if len(df) < slow:
        df['MACD'] = np.nan
        df['MACD_Signal'] = np.nan
        return df
        
    ema_fast = df['Close'].ewm(span=fast, adjust=False).mean()
    ema_slow = df['Close'].ewm(span=slow, adjust=False).mean()
    
    df['MACD'] = ema_fast - ema_slow
    df['MACD_Signal'] = df['MACD'].ewm(span=signal, adjust=False).mean()
    return df

def add_bollinger_bands(df, window=20, num_std_dev=2):
    """Calculates Bollinger Bands (Upper, Lower, and 20-day SMA)."""
    if len(df) < window:
        df['BB_Mid'] = np.nan
        df['BB_Upper'] = np.nan
        df['BB_Lower'] = np.nan
        return df
        
    df['BB_Mid'] = df['Close'].rolling(window=window).mean()
    df['BB_Std'] = df['Close'].rolling(window=window).std()
    df['BB_Upper'] = df['BB_Mid'] + (df['BB_Std'] * num_std_dev)
    df['BB_Lower'] = df['BB_Mid'] - (df['BB_Std'] * num_std_dev)
    # Drop the temporary standard deviation column to keep the dataframe clean
    df.drop(columns=['BB_Std'], inplace=True)
    return df

def apply_all_indicators(df):
    """Applies all technical indicators to the DataFrame"""
    df = df.copy()
    df = add_sma(df)
    df = add_rsi(df)
    df = add_macd(df)
    df = add_bollinger_bands(df)
    return df
