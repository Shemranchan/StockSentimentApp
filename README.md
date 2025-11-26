# Stock Sentiment Analysis App

A Streamlit application that analyzes stock sentiment from news articles and predicts stock price movements using ARIMAX forecasting.

## Features

- **News Sentiment Analysis**: Fetches news articles for any stock ticker and classifies sentiment using LLM
- **Sentiment Aggregation**: Calculates 7-day rolling averages and percentage positive sentiment
- **Stock Data Integration**: Fetches historical stock prices using yfinance
- **Correlation Analysis**: Computes correlation between sentiment and stock price changes
- **ARIMAX Forecasting**: Predicts future stock price movements based on sentiment data
- **Interactive Visualizations**: Plotly charts showing sentiment trends and forecasts

## Requirements

- Python 3.8+
- Ollama with llama3.2:1b model installed

## Installation

1. Clone this repository:
```bash
git clone <your-repo-url>
cd StockSentimentAppFolder
```

2. Create a virtual environment:
```bash
python -m venv .venv
```

3. Activate the virtual environment:
   - Windows: `.venv\Scripts\Activate.ps1`
   - Linux/Mac: `source .venv/bin/activate`

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Make sure Ollama is running with the llama3.2:1b model:
```bash
ollama pull llama3.2:1b
```

## Usage

Run the Streamlit app:
```bash
streamlit run StockSentimentApp.py
```

Then open your browser to `http://localhost:8501`

## How It Works

1. Enter a stock ticker symbol (e.g., "AAPL", "SBUX", "MSFT")
2. The app fetches recent news articles for that ticker
3. Uses LLM to classify each news article as POSITIVE, NEGATIVE, or NEUTRAL
4. Aggregates sentiment by date and calculates rolling metrics
5. Fetches historical stock price data
6. Merges sentiment and price data
7. Calculates correlation between sentiment and price changes
8. Uses ARIMAX model to forecast future price movements
9. Displays interactive charts with sentiment trends and forecasts

## License

MIT

