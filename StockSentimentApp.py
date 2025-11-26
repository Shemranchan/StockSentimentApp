import streamlit as st
import pandas as pd
import yfinance as yf
import numpy as np
import holidays
import plotly.graph_objects as go
from statsmodels.tsa.statespace.sarimax import SARIMAX
from langchain_community.llms import Ollama
from finvizfinance.quote import finvizfinance



llm = Ollama(model = "llama3.2:1b")

def get_future_dates(start_date,  num_days):
    us_holidays = holidays.US()
    current_date =pd.to_datetime(start_date).date()
    future_dates = []
    while len(future_dates) < num_days:
        current_date = current_date + pd.Timedelta(days=1)
        if current_date.weekday() < 5 and current_date not in us_holidays:
            future_dates.append(current_date)

    return future_dates

def fit_and_predict(combined_df, forecast_steps=3):
    # 1) Use only rows where both Pct_change and lagged_7day_pct_positive exist
    df = combined_df[["Pct_change", "lagged_7day_pct_positive"]].dropna()

    # 2) If we don't have enough history, skip forecasting
    if len(df) < 20:
        return None, None, None

    # 3) Define endog (Y) and exog (X)
    endog = df["Pct_change"]
    exog = df["lagged_7day_pct_positive"]

    # 4) Build and fit the SARIMAX (ARIMAX) model
    model = SARIMAX(
        endog,
        exog=exog,
        order=(1, 1, 1),
        enforce_stationarity=False,
        enforce_invertibility=False
    )
    fit = model.fit(disp=False)

    # 5) Build future dates starting from the last date in the series
    last_date = endog.index[-1]
    future_dates = get_future_dates(last_date, forecast_steps)

    # 6) Future exogenous values (reuse last observed exog value)
    last_exog_value = exog.iloc[-1]
    future_exog = np.array([last_exog_value] * forecast_steps).reshape(-1, 1)

    # 7) Forecast future Pct_change
    forecast_res = fit.get_forecast(steps=forecast_steps, exog=future_exog)
    forecast_mean = forecast_res.predicted_mean
    forecast_ci = forecast_res.conf_int()

    # 8) Return all three pieces so Streamlit can display them
    return forecast_mean, forecast_ci, future_dates


def classify_sentiment(title: str) -> str:
    prompt = (f"""classify the sentiment of the following news title, 
    return only the sentiment (POSITIVE, NEGATIVE, NEUTRAL), 
    no other text: {title}""")
    raw_response = llm.invoke(prompt)
    label = raw_response.strip().upper()

    if "POSITIVE" in label:
        return "POSITIVE"
    if "NEGATIVE" in label:
        return "NEGATIVE"
    if "NEUTRAL" in label:
        return "NEUTRAL"
    else:
        return "NEUTRAL"

    print(f"Sentiment: {label}")
    return label

def get_news_data(ticker):
    # Validate and normalize ticker
    ticker = ticker.strip().upper()
    
    try:
        stock = finvizfinance(ticker)
        news_df = stock.ticker_news()
        
        if news_df.empty:
            st.error(f"No news data found for ticker: {ticker}. Please check if the ticker symbol is correct.")
            return None
            
        #news_df["Title"] = news_df["Title"].astype(str).str.lower()
        news_df["Title"] = news_df["Title"].astype(str).str.lower()
        #classify the sentiment of the news title using LLM
        news_df["Sentiment"] = news_df["Title"].apply(classify_sentiment)
        #4. Normalize sentiment labels and drop NEUTRAL if you want
        news_df["Sentiment"] = news_df["Sentiment"].str.upper()
        news_df = news_df[news_df["Sentiment"] != "NEUTRAL"]
        # parse date and add dateonly
        news_df["Date"] = pd.to_datetime(news_df["Date"])
        news_df["DateOnly"] = news_df["Date"].dt.date
        
        return news_df
        
    except Exception as e:
        error_msg = str(e)
        if "404" in error_msg or "Not Found" in error_msg:
            st.error(f"Ticker '{ticker}' not found. Please check the ticker symbol (e.g., 'AAPL' not 'APPL', 'MSFT', 'GOOGL').")
        else:
            st.error(f"Error fetching news data for {ticker}: {error_msg}")
        return None

def process_sentiment_data(news_df):
    grouped = news_df.groupby(['DateOnly', 'Sentiment']).size().unstack(fill_value=0)
    grouped = grouped.reindex(columns = ["POSITIVE", "NEGATIVE"], fill_value=0)

    grouped['7day_avg_positive'] = grouped['POSITIVE'].rolling(window=7, min_periods=1).sum()
    grouped['7day_avg_negative'] = grouped['NEGATIVE'].rolling(window=7, min_periods=1).sum()
    # 3) 7-day percent positive (per day, not rolling)
    grouped['7day_pct_positive'] = grouped['POSITIVE'] / (grouped['POSITIVE'] + grouped['NEGATIVE'])

    # 4) Turn DateOnly back into a normal column
    result_df = grouped.reset_index()

    return result_df

def get_stock_data(ticker, start_date, end_date):
    stock_data = yf.download(ticker, start=start_date, end=end_date)

    if stock_data.empty:
        st.error(f"No data found for {ticker} between {start_date} and {end_date}")

    stock_data['Pct_change'] = stock_data['Close'].pct_change() * 100
    return stock_data

def combine_data(result_df, stock_data):
    # Convert stock_data to have DateOnly column
    prices = stock_data.copy()
    
    # Handle MultiIndex columns from yfinance (flatten if needed)
    if isinstance(prices.columns, pd.MultiIndex):
        prices.columns = prices.columns.droplevel(1)
    
    # Convert index to DateOnly column
    prices = prices.reset_index()
    # The index name might be 'Date' or unnamed, handle both
    date_col = prices.columns[0]  # First column after reset_index is the date
    prices["DateOnly"] = pd.to_datetime(prices[date_col]).dt.date
    prices = prices[["DateOnly", "Pct_change"]]
    
    # Merge on DateOnly column instead of using index join
    combined_df = pd.merge(result_df, prices, on="DateOnly", how="inner")
    combined_df = combined_df.set_index("DateOnly")
    
    combined_df["lagged_7day_pct_positive"] = combined_df["7day_pct_positive"].shift(1)

    return combined_df

def calculate_correlation(combined_df):
    cpy = combined_df[["7day_pct_positive", "Pct_change"]].copy()
    cpy = cpy.dropna()
    if len(cpy) < 2:
        return float("nan")
    corr_matrix = cpy.corr()
    correlation_value = corr_matrix.iloc[0, 1]
    return correlation_value

def create_plot(combined_df, forecast_mean, forecast_ci, future_dates, ticker):
    """
    Plot:
      - standardized 7-day % positive sentiment (left axis)
      - daily % change in stock price (right axis)
      - ARIMAX forecast of % change + confidence band (right axis)
    """

    # Standardize sentiment for plotting (z-score)
    sentiment = combined_df["7day_pct_positive"]
    sentiment_std = (sentiment - sentiment.mean()) / sentiment.std()

    fig = go.Figure()

    # 1) Sentiment over time (left axis)
    fig.add_trace(
        go.Scatter(
            x=combined_df.index,
            y=sentiment_std,
            name="Standardized 7-day % positive",
            mode="lines",
            yaxis="y1",
        )
    )

    # 2) Actual daily % change over time (right axis)
    fig.add_trace(
        go.Scatter(
            x=combined_df.index,
            y=combined_df["Pct_change"],
            name="Daily % change",
            mode="lines",
            yaxis="y2",
        )
    )

    # If we have a forecast, plot it
    if forecast_mean is not None and forecast_ci is not None and future_dates is not None:
        # 3) Forecasted % change (line)
        fig.add_trace(
            go.Scatter(
                x=future_dates,
                y=forecast_mean.values,
                name="Forecast % change",
                mode="lines",
                yaxis="y2",
            )
        )

        # 4) Forecast confidence interval (filled area)
        lower = forecast_ci.iloc[:, 0].values
        upper = forecast_ci.iloc[:, 1].values

        fig.add_trace(
            go.Scatter(
                x=list(future_dates) + list(future_dates[::-1]),
                y=list(lower) + list(upper[::-1]),
                fill="toself",
                fillcolor="rgba(255,0,0,0.2)",
                line=dict(color="rgba(255,255,255,0)"),
                hoverinfo="skip",
                showlegend=False,
                yaxis="y2",
            )
        )

    fig.update_layout(
        title=f"Sentiment vs {ticker} Returns with ARIMAX Forecast",
        xaxis=dict(title="Date"),
        yaxis=dict(
            title="Standardized 7-day % positive",
            side="left",
        ),
        yaxis2=dict(
            title="Daily % change",
            overlaying="y",
            side="right",
        ),
        template="plotly_dark",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    st.plotly_chart(fig, use_container_width=True)


st.sidebar.title("Stock Sentiment Analysis")
ticker = st.sidebar.text_input("Enter Stock Ticker: ", value="")
run_button = st.sidebar.button("Analyze Now")

if run_button:

    if not ticker.strip():
       st.error("Please enter a stock ticker")
    else:
        ticker = ticker.strip().upper()
        st.write(f"Analyzing sentiment for {ticker}")
        news_df = get_news_data(ticker)
        
        if news_df is None or news_df.empty:
            st.stop()  # Stop execution if no data was retrieved
        
        st.write(news_df[["DateOnly", "Title", "Sentiment"]].head(20))

        result_df = process_sentiment_data(news_df)
        st.write("Daily sentiment summary (day-level):")
        st.write(result_df[["DateOnly", "7day_avg_positive", "7day_avg_negative", "7day_pct_positive"]].head(20))

        start_date = result_df["DateOnly"].min().strftime("%Y-%m-%d")
        end_date = result_df["DateOnly"].max().strftime("%Y-%m-%d")

        stock_data = get_stock_data(ticker, start_date, end_date)
        st.write("Stock data:")
        st.write(stock_data[["Close", "Pct_change"]].head(20))

        combined_df = combine_data(result_df, stock_data)
        st.write("Combined data:")
        combined_df_display   = combined_df.reset_index()
        st.write(combined_df_display[["DateOnly", "7day_pct_positive", "lagged_7day_pct_positive", "Pct_change"]].head(20))

        correlation_value = calculate_correlation(combined_df)
        st.write("Correlation between sentiment and % change in stock price:", correlation_value)

        # --- ARIMAX + PLOTLY PART (fixed indentation, no duplicates) ---
        forecast_mean, forecast_ci, future_dates = fit_and_predict(combined_df)

        if forecast_mean is None:
            st.write("Not enough data to fit ARIMAX model.")
            # still show historical plot
            create_plot(combined_df, None, None, None, ticker)
        else:
            forecast_df = pd.DataFrame({
                "Date": future_dates,
                "Forecast_Pct_change": forecast_mean.values,
                "Lower_CI": forecast_ci.iloc[:, 0].values,
                "Upper_CI": forecast_ci.iloc[:, 1].values,
            })
            st.write("ARIMAX Forecast (next days):")
            st.write(forecast_df)

            # Full plot with forecast
            create_plot(combined_df, forecast_mean, forecast_ci, future_dates, ticker)
