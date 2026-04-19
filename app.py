import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from utils import fetch_stock_data, fetch_stock_info, fetch_financials, fetch_news_sentiment, run_monte_carlo_simulation, fetch_search_results, load_all_indian_tickers
from indicators import apply_all_indicators
import time
import numpy as np
import concurrent.futures

# Page Configuration
st.set_page_config(
    page_title="Stock Market Insights Dashboard",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Stock Market Insights Dashboard")

# --- Sidebar Configuration ---
st.sidebar.header("Dashboard Controls")

# Preload all stocks into the search bar (selectbox)
suggestions = load_all_indian_tickers()
ticker_keys = list(suggestions.keys())

# Single search bar (selectbox) for stock
try:
    default_index = ticker_keys.index("RELIANCE.NS")
except ValueError:
    default_index = 0

primary_ticker = st.sidebar.selectbox(
    "🔍 Search and Select a Stock", 
    ticker_keys, 
    index=default_index,
    format_func=lambda x: f"{x} - {suggestions.get(x, x)}"
)

# Comparison list feature disabled because user only wants single select
compare_list = []

# Time period selection
period_options = ["1D", "1W", "1M", "6M", "1Y"]
selected_period = st.sidebar.selectbox("Time Period", period_options, index=4)

# Chart type
chart_type = st.sidebar.radio("Chart Type", ["Candlestick", "Line"])

# Auto-refresh toggle
auto_refresh = st.sidebar.checkbox("Auto-refresh (Live Data)")

# --- Main App ---
# Fetch primary data
with st.spinner("Fetching data..."):
    with concurrent.futures.ThreadPoolExecutor() as executor:
        f_df = executor.submit(fetch_stock_data, primary_ticker, selected_period)
        f_info = executor.submit(fetch_stock_info, primary_ticker)
        f_fin = executor.submit(fetch_financials, primary_ticker)
        f_news = executor.submit(fetch_news_sentiment, primary_ticker)
        
        df_primary = f_df.result()
        info_primary = f_info.result()
        financials_primary = f_fin.result()
        news_primary = f_news.result()

if df_primary is None or df_primary.empty:
    st.error(f"Could not fetch data for {primary_ticker}. Please check the ticker symbol.")
else:
    # Apply technical indicators
    df_primary = apply_all_indicators(df_primary)
    
    # Download data button in sidebar
    csv_data = df_primary.to_csv().encode('utf-8')
    st.sidebar.download_button(
        label="📥 Download Data as CSV",
        data=csv_data,
        file_name=f"{primary_ticker}_historical_data.csv",
        mime="text/csv",
    )
    
    # Dashboard Header
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Ticker", info_primary['shortName'])
    
    # Calculate daily change
    if len(df_primary) >= 2:
        current_price = df_primary['Close'].iloc[-1]
        prev_price = df_primary['Close'].iloc[-2]
        change = current_price - prev_price
        pct_change = (change / prev_price) * 100
        col2.metric("Current Price", f"{current_price:,.2f} {info_primary['currency']}", f"{change:,.2f} ({pct_change:,.2f}%)")
    else:
        col2.metric("Current Price", "N/A")

    if 'SMA_50' in df_primary.columns and not df_primary['SMA_50'].isna().all():
        col3.metric("50-Day SMA", f"{df_primary['SMA_50'].iloc[-1]:,.2f}")
    
    if 'RSI' in df_primary.columns and not df_primary['RSI'].isna().all():
        col4.metric("RSI (14)", f"{df_primary['RSI'].iloc[-1]:.2f}")

    # Tabs for features
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["Technical Analysis", "Comparison", "Investment Simulator", "Fundamentals & Financials", "News & Sentiment", "Future Prediction"])

    # Tab 1: Technical Analysis
    with tab1:
        st.subheader(f"{primary_ticker} Price Chart & Indicators")
        
        # Build Plotly Figure
        fig = go.Figure()

        if chart_type == "Candlestick":
            fig.add_trace(go.Candlestick(
                x=df_primary.index,
                open=df_primary['Open'],
                high=df_primary['High'],
                low=df_primary['Low'],
                close=df_primary['Close'],
                name="Price"
            ))
        else:
            fig.add_trace(go.Scatter(
                x=df_primary.index, y=df_primary['Close'],
                mode='lines', name="Close Price", line=dict(color='blue')
            ))

        # Add SMAs
        if 'SMA_50' in df_primary.columns and not df_primary['SMA_50'].isna().all():
            fig.add_trace(go.Scatter(x=df_primary.index, y=df_primary['SMA_50'], mode='lines', name='50 SMA', line=dict(color='orange')))
        if 'SMA_200' in df_primary.columns and not df_primary['SMA_200'].isna().all():
            fig.add_trace(go.Scatter(x=df_primary.index, y=df_primary['SMA_200'], mode='lines', name='200 SMA', line=dict(color='green')))

        # Add Bollinger Bands
        if 'BB_Upper' in df_primary.columns and not df_primary['BB_Upper'].isna().all():
            fig.add_trace(go.Scatter(x=df_primary.index, y=df_primary['BB_Upper'], mode='lines', name='BB Upper', line=dict(color='rgba(173, 216, 230, 0.5)', dash='dash')))
            fig.add_trace(go.Scatter(x=df_primary.index, y=df_primary['BB_Lower'], mode='lines', name='BB Lower', fill='tonexty', fillcolor='rgba(173, 216, 230, 0.2)', line=dict(color='rgba(173, 216, 230, 0.5)', dash='dash')))
            fig.add_trace(go.Scatter(x=df_primary.index, y=df_primary['BB_Mid'], mode='lines', name='BB Mid', line=dict(color='rgba(173, 216, 230, 0.8)')))

        fig.update_layout(height=500, margin=dict(l=0, r=0, t=30, b=0), xaxis_rangeslider_visible=False)
        st.plotly_chart(fig, use_container_width=True)

        # Plot RSI and MACD below
        col_rsi, col_macd = st.columns(2)
        with col_rsi:
            st.write("Relative Strength Index (RSI)")
            if 'RSI' in df_primary.columns:
                fig_rsi = go.Figure()
                fig_rsi.add_trace(go.Scatter(x=df_primary.index, y=df_primary['RSI'], name="RSI", line=dict(color='purple')))
                fig_rsi.add_hline(y=70, line_dash="dash", line_color="red")
                fig_rsi.add_hline(y=30, line_dash="dash", line_color="green")
                fig_rsi.update_layout(height=250, margin=dict(l=0, r=0, t=10, b=0))
                st.plotly_chart(fig_rsi, use_container_width=True)
                
        with col_macd:
            st.write("MACD")
            if 'MACD' in df_primary.columns:
                fig_macd = go.Figure()
                fig_macd.add_trace(go.Scatter(x=df_primary.index, y=df_primary['MACD'], name="MACD"))
                fig_macd.add_trace(go.Scatter(x=df_primary.index, y=df_primary['MACD_Signal'], name="Signal"))
                fig_macd.update_layout(height=250, margin=dict(l=0, r=0, t=10, b=0))
                st.plotly_chart(fig_macd, use_container_width=True)

    # Tab 2: Comparison
    with tab2:
        st.subheader("Normalized Stock Comparison")
        if compare_list:
            fig_comp = go.Figure()
            # Normalize primary
            norm_primary = (df_primary['Close'] / df_primary['Close'].iloc[0]) * 100
            fig_comp.add_trace(go.Scatter(x=df_primary.index, y=norm_primary, name=primary_ticker))
            
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future_to_t = {executor.submit(fetch_stock_data, t, selected_period): t for t in compare_list}
                for future in concurrent.futures.as_completed(future_to_t):
                    t = future_to_t[future]
                    df_c = future.result()
                    if df_c is not None and not df_c.empty:
                        norm_c = (df_c['Close'] / df_c['Close'].iloc[0]) * 100
                        fig_comp.add_trace(go.Scatter(x=df_c.index, y=norm_c, name=t))
                    
            fig_comp.update_layout(
                yaxis_title="Normalized Price (Base 100)",
                height=500
            )
            st.plotly_chart(fig_comp, use_container_width=True)
        else:
            st.info("Please enter tickers in the sidebar to compare.")

    # Tab 3: Simulator
    with tab3:
        st.subheader("Historical Investment Simulator")
        st.markdown(f"**How much would you have if you invested in {primary_ticker}?**")
        invest_col1, invest_col2 = st.columns(2)
        
        with invest_col1:
            initial_investment = st.number_input("Initial Investment Amount", min_value=10.0, value=1000.0, step=100.0)
            
        with invest_col2:
            st.info(f"Using the selected time period: {selected_period}")
            
        if len(df_primary) > 0:
            start_price = df_primary['Close'].iloc[0]
            end_price = df_primary['Close'].iloc[-1]
            shares_bought = initial_investment / start_price
            final_value = shares_bought * end_price
            roi = ((final_value - initial_investment) / initial_investment) * 100
            
            st.markdown("### Results")
            res_col1, res_col2, res_col3 = st.columns(3)
            res_col1.metric("Final Value", f"₹{final_value:,.2f}", f"{roi:,.2f}%")
            res_col2.metric("Start Price", f"₹{start_price:,.2f}")
            res_col3.metric("Ending Price", f"₹{end_price:,.2f}")

    # Tab 4: Fundamentals & Financials
    with tab4:
        st.subheader("Company Fundamentals")
        f_col1, f_col2, f_col3, f_col4 = st.columns(4)
        
        market_cap = info_primary.get('marketCap', 0)
        mc_formatted = f"₹{market_cap / 1e7:,.2f} Cr" if market_cap else "N/A"
        
        div_yield = info_primary.get('dividendYield')
        dy_formatted = f"{div_yield * 100:.2f}%" if div_yield else "N/A"
        
        f_col1.metric("Market Cap", mc_formatted)
        f_col2.metric("P/E Ratio (TTM)", info_primary.get('trailingPE', 'N/A'))
        f_col3.metric("Dividend Yield", dy_formatted)
        f_col4.metric("52W High / Low", f"₹{info_primary.get('fiftyTwoWeekHigh', 'N/A')} / ₹{info_primary.get('fiftyTwoWeekLow', 'N/A')}")
        
        st.write("---")
        st.subheader("Financial Statements")
        if financials_primary:
            def display_financial_statement(df):
                if df is not None and not df.empty:
                    formatted_df = df.copy()
                    # Format column dates to just YYYY-MM-DD
                    formatted_df.columns = [col.strftime('%Y-%m-%d') if hasattr(col, 'strftime') else str(col) for col in formatted_df.columns]
                    # Apply commas to numbers without decimals
                    st.dataframe(formatted_df.style.format("{:,.0f}", na_rep="-"), use_container_width=True)
                else:
                    st.info("Data not available.")

            fin_tab1, fin_tab2, fin_tab3 = st.tabs(["Income Statement", "Balance Sheet", "Cash Flow"])
            with fin_tab1:
                display_financial_statement(financials_primary.get('Income Statement'))
            with fin_tab2:
                display_financial_statement(financials_primary.get('Balance Sheet'))
            with fin_tab3:
                display_financial_statement(financials_primary.get('Cash Flow'))
        else:
            st.info("Financial statements are not available for this ticker.")

    # Tab 5: News & Sentiment
    with tab5:
        st.subheader(f"Latest News & Sentiment for {primary_ticker}")
        if news_primary:
            avg_polarity = sum(a['polarity'] for a in news_primary) / len(news_primary)
            if avg_polarity > 0.05:
                overall_label = "🟢 Overall Bullish"
            elif avg_polarity < -0.05:
                overall_label = "🔴 Overall Bearish"
            else:
                overall_label = "⚪ Overall Neutral"
            
            st.metric("Aggregate Market Sentiment", overall_label, f"{avg_polarity:.2f} Polarity Score")
            st.write("---")
            
            for article in news_primary:
                with st.container():
                    st.markdown(f"**[{article['title']}]({article['link']})**")
                    st.caption(f"Publisher: {article['publisher']}")
                    if article['polarity'] > 0.1:
                        st.success(f"{article['sentiment']} (Score: {article['polarity']:.2f})")
                    elif article['polarity'] < -0.1:
                        st.error(f"{article['sentiment']} (Score: {article['polarity']:.2f})")
                    else:
                        st.info(f"{article['sentiment']} (Score: {article['polarity']:.2f})")
                    st.write("---")
        else:
            st.info("No recent news available for this ticker.")

    # Tab 6: Future Prediction (Monte Carlo)
    with tab6:
        st.subheader(f"Monte Carlo Price Simulation ({primary_ticker})")
        st.write("Simulating 100 possible price paths for the next 30 trading days based on historical volatility and drift.")
        
        simulations = run_monte_carlo_simulation(df_primary)
        if simulations is not None:
            fig_mc = go.Figure()
            for i in range(simulations.shape[1]):
                fig_mc.add_trace(go.Scatter(y=simulations[:, i], mode='lines', line=dict(color='rgba(135, 206, 235, 0.1)'), showlegend=False))
                
            fig_mc.update_layout(
                title="100 Simulated Price Paths (Next 30 Days)",
                xaxis_title="Days",
                yaxis_title="Predicted Price",
                height=500,
                showlegend=False
            )
            st.plotly_chart(fig_mc, use_container_width=True)
            
            # Simple stats
            final_prices = simulations[-1, :]
            mean_price = np.mean(final_prices)
            median_price = np.median(final_prices)
            perc_5 = np.percentile(final_prices, 5)
            perc_95 = np.percentile(final_prices, 95)
            
            mc_col1, mc_col2, mc_col3 = st.columns(3)
            currency = info_primary.get('currency', 'INR')
            mc_col1.metric("Predicted Mean Price", f"{mean_price:,.2f} {currency}")
            mc_col2.metric("Predicted Median Price", f"{median_price:,.2f} {currency}")
            mc_col3.metric("90% Confidence Interval", f"{perc_5:,.2f} - {perc_95:,.2f} {currency}")
            
        else:
            st.warning("Not enough historical data to run the simulation.")

# Auto-refresh Logic
if auto_refresh:
    st.toast("Auto-refresh enabled (updating every 60 seconds)")
    time.sleep(60)
    st.rerun()
