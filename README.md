# Stock Market Insights Dashboard

A production-ready Streamlit application for fetching, visualizing, and simulating investments in global stock markets (including US and Indian stocks).

## Features

- **Real-Time Data Extraction**: Leverages `yfinance` to fetch live data (supports `.NS` tickers for Indian stocks).
- **Interactive Visualizations**: Includes Plotly-based candlestick and line charts.
- **Technical Indicators**: Plots 50/200-Day SMA, RSI (14), and MACD.
- **Normalized Comparison**: Compare multiple stocks from a defined base value.
- **Historical Investment Simulator**: Calculate returns (ROI) based on a custom investment amount over the selected time block.

## Local Setup

1. **Clone/Download** the repository.
2. **Create a virtual environment** and activate it:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the Streamlit app**:
   ```bash
   streamlit run app.py
   ```

## Deployment Instructions

### 1. Streamlit Community Cloud (Recommended)

Streamlit Cloud is the easiest way to deploy this dashboard for free.

**Steps:**
1. Push this codebase (`app.py`, `utils.py`, `indicators.py`, `requirements.txt`) to a public or private GitHub repository.
2. Go to [share.streamlit.io](https://share.streamlit.io/) and log in with your GitHub account.
3. Click on **New app**.
4. Select the repository, branch, and specify `app.py` as the Main file path.
5. Click **Deploy!**
6. Streamlit Cloud will automatically detect your `requirements.txt` and install all necessary dependencies.

### 2. Docker Deployment

Deploying with Docker allows you to host the app on any cloud provider capable of running containers (AWS ECS, Google Cloud Run, DigitalOcean, Heroku, etc.).

**Steps:**
1. Ensure Docker is installed on your system.
2. Open your terminal in the directory containing the `Dockerfile`.
3. **Build the image**:
   ```bash
   docker build -t stock-dashboard .
   ```
4. **Run the container**:
   ```bash
   docker run -d -p 8501:8501 stock-dashboard
   ```
5. Navigate to `http://localhost:8501` in your browser.

## Project Structure

- `app.py`: Main dashboard application and UI layout.
- `utils.py`: Contains API calls for data extraction (`fetch_stock_data`, `fetch_stock_info`) with caching.
- `indicators.py`: Financial math formulas to append SMA, RSI, and MACD into the DataFrames.
- `requirements.txt`: Python package dependencies.
- `Dockerfile`: Container image configuration.
