import requests
import pandas as pd
import yfinance as yf
import streamlit as st
import datetime
from textblob import TextBlob
import numpy as np

@st.cache_data(ttl=300) # Cache for 5 minutes instead of st.cache
def fetch_stock_data(ticker, period="1Y"):
    """
    Fetches historical stock data from Yahoo Finance.
    Handles caching to improve performance and avoid unnecessary API calls.
    """
    try:
        stock = yf.Ticker(ticker)
        # yfinance period format map
        period_map = {
            "1D": "1d",
            "1W": "5d", # 1W doesn't always cleanly return 7 days of daily bars gracefully, 5d or 1wk is supported
            "1M": "1mo",
            "6M": "6mo",
            "1Y": "1y"
        }
        yf_period = period_map.get(period, "1y")
        
        # for 1D we often want minute data to actually see a line/chart, but requirements say 1D, 1W... 
        # let's map interval appropriately:
        interval = "1m" if period == "1D" else "1d"
            
        df = stock.history(period=yf_period, interval=interval)
        if df.empty:
            return None
            
        # Ensure timezone-naive dates for streamlit compatibility
        if 'Datetime' in df.columns or isinstance(df.index, pd.DatetimeIndex):
            df.index = df.index.tz_localize(None)
            
        return df
    except Exception as e:
        st.error(f"Error fetching data for {ticker}: {e}")
        return None

@st.cache_data(ttl=3600)
def fetch_stock_info(ticker):
    """Fetches high-level company info"""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        return {
            'shortName': info.get('shortName', ticker),
            'sector': info.get('sector', 'N/A'),
            'currentPrice': info.get('currentPrice', 0.0),
            'currency': info.get('currency', 'INR'),
            'marketCap': info.get('marketCap', 0),
            'trailingPE': info.get('trailingPE', 'N/A'),
            'dividendYield': info.get('dividendYield'),
            'fiftyTwoWeekHigh': info.get('fiftyTwoWeekHigh', 'N/A'),
            'fiftyTwoWeekLow': info.get('fiftyTwoWeekLow', 'N/A')
        }
    except:
        return {'shortName': ticker, 'sector': 'N/A', 'currentPrice': 0.0, 'currency': 'INR'}

@st.cache_data(ttl=86400)
def load_all_indian_tickers():
    """Loads the local list of all NSE stock tickers."""
    try:
        df = pd.read_csv("indian_tickers.csv")
        # create dict {Ticker: Name}
        return dict(zip(df['Ticker'], df['Name']))
    except Exception as e:
        return {"RELIANCE.NS": "Reliance Industries Limited"}

@st.cache_data(ttl=3600)
def fetch_search_results(query):
    """Searches Yahoo Finance for matching stock tickers based on a query string."""
    if not query: return {}
    try:
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={query}&quotesCount=10&newsCount=0"
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, headers=headers).json()
        quotes = res.get('quotes', [])
        
        # Build dictionary {symbol: shortname} prioritizing actual stock quotes (exclude crypto/mutual funds if needed, but we'll take all for now)
        results = {}
        for q in quotes:
            symbol = q.get('symbol')
            name = q.get('shortname', q.get('longname', symbol))
            # Filter for only Indian Stocks
            if symbol and name and (symbol.endswith('.NS') or symbol.endswith('.BO')):
                results[symbol] = name
        return results
    except Exception as e:
        return {}

@st.cache_data(ttl=3600)
def fetch_financials(ticker):
    """Fetches income statement, balance sheet, and cash flow"""
    try:
        stock = yf.Ticker(ticker)
        return {
            'Income Statement': stock.financials,
            'Balance Sheet': stock.balance_sheet,
            'Cash Flow': stock.cashflow
        }
    except:
        return None

@st.cache_data(ttl=1800)
def fetch_news_sentiment(ticker):
    """Fetches latest news and calculates sentiment via TextBlob"""
    try:
        stock = yf.Ticker(ticker)
        news = stock.news
        results = []
        for article in news:
            # yfinance returns nested 'content'
            content = article.get("content", article)
            
            title = content.get("title", "")
            summary = content.get("summary", "")
            
            # Extract Publisher
            provider = content.get("provider", {})
            publisher = provider.get("displayName", "Unknown") if isinstance(provider, dict) else str(provider)
            
            # Extract Link
            url_obj = content.get("clickThroughUrl", {}) or content.get("canonicalUrl", {})
            link = url_obj.get("url", "") if isinstance(url_obj, dict) else ""
            
            # Combine title and summary for richer NLP processing
            text_to_analyze = f"{title}. {summary}"
            blob = TextBlob(text_to_analyze)
            polarity = blob.sentiment.polarity
            
            # Slightly lower threshold since financial texts are generally objective
            if polarity > 0.05:
                sentiment_label = "🟢 Bullish"
            elif polarity < -0.05:
                sentiment_label = "🔴 Bearish"
            else:
                sentiment_label = "⚪ Neutral"
                
            results.append({
                "title": title or "No Title Available",
                "publisher": publisher,
                "link": link,
                "polarity": polarity,
                "sentiment": sentiment_label
            })
        return results
    except Exception as e:
        return []

def run_monte_carlo_simulation(df, days_to_simulate=30, num_simulations=100):
    """
    Runs a Monte Carlo simulation for future stock price prediction.
    Calculates historical daily returns to find mean (drift) and standard deviation (volatility).
    """
    if df is None or len(df) < 2:
        return None
        
    # Calculate daily returns
    returns = df['Close'].pct_change().dropna()
    
    # Calculate parameters
    mu = returns.mean()
    vol = returns.std()
    
    # Get last closing price
    last_price = df['Close'].iloc[-1]
    
    # Generate random variables from standard normal distribution for all paths at once
    z = np.random.normal(size=(days_to_simulate, num_simulations))
    
    # Calculate daily returns for all points
    # Using Geometric Brownian Motion model: S_t = S_{t-1} * exp((mu - 0.5 * vol**2) + vol * Z)
    daily_returns = np.exp((mu - (vol ** 2) / 2) + vol * z)
    
    # Vectorized path calculation using cumulative product
    compounded_returns = np.cumprod(daily_returns, axis=0)
    
    # Multiply the compounded returns by the initial price
    simulations = last_price * compounded_returns
        
    return simulations
