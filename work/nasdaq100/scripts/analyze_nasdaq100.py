#!/usr/bin/env python3
"""
NASDAQ 100 최근 6개월 고점 대비 폭락주(-50% 이상) 스크리닝 스크립트
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import yfinance as yf
from tabulate import tabulate
from tqdm import tqdm
import requests
from bs4 import BeautifulSoup

# 기본 나스닥 100 티커 리스트 (크롤링 실패 시 Fallback)
FALLBACK_NASDAQ100 = [
    "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "GOOG", "TSLA", "AVGO", "COST",
    "ASML", "AMD", "PEP", "NFLX", "LIN", "AZN", "ADBE", "CSCO", "TMUS", "QCOM",
    "TXN", "INTU", "AMGN", "ISRG", "CMCSA", "HON", "AMAT", "BKNG", "VRTX", "MU",
    "ADP", "PANW", "ADI", "LRCX", "GILD", "PDD", "MDLZ", "REGN", "INTC", "KLAC",
    "SNPS", "CDNS", "PYPL", "CRWD", "MAR", "CSX", "CTAS", "MELI", "NXPI", "ORLY",
    "PCAR", "FTNT", "WDAY", "ROP", "PAYX", "DXCM", "ADSK", "MNST", "CPRT", "ROST",
    "AEP", "KDP", "CHTR", "ODFL", "FAST", "MCHP", "IDXX", "KHC", "MRVL", "LULU",
    "EXC", "VRSK", "EA", "CTSH", "BIIB", "XEL", "ON", "GEHC", "TEAM", "CCEP",
    "CSGP", "ANSS", "DLTR", "FANG", "GFS", "TTD", "WBD", "MDB", "ILMN", "BMRN",
    "ZSCM", "MRNA", "WBA", "SIRI", "ARM", "SMCI", "DASH", "DDOG", "ZS", "APP"
]

def fetch_nasdaq100_tickers():
    """Wikipedia에서 최신 나스닥 100 티커 목록 크롤링"""
    url = "https://en.wikipedia.org/wiki/Nasdaq-100"
    headers = {"User-Agent": "Mozilla/5.0"}
    tickers = []
    try:
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, "html.parser")
            table = soup.find("table", {"id": "constituents"})
            if table:
                for row in table.find_all("tr")[1:]:
                    cols = row.find_all("td")
                    if len(cols) >= 2:
                        ticker = cols[1].text.strip().replace(".", "-")
                        tickers.append(ticker)
    except Exception as e:
        print(f"[Warning] Failed to fetch NASDAQ 100 tickers from Wikipedia ({e}). Using fallback list.")
    
    if not tickers:
        tickers = FALLBACK_NASDAQ100
    
    return sorted(list(set(tickers)))

def calculate_rsi(series, period=14):
    """14일 RSI 계산"""
    if len(series) < period + 1:
        return np.nan
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    
    rs = gain / (loss + 1e-9)
    rsi = 100 - (100 / (1 + rs))
    return rsi.iloc[-1]

def analyze_ticker(ticker, data):
    """개별 티커의 6개월 고점 대비 낙폭 및 보조지표 계산"""
    try:
        if data is None or data.empty or len(data) < 20:
            return None
        
        # 수정종가 및 수정고가
        closes = data['Close']
        highs = data['High']
        lows = data['Low']
        volumes = data['Volume']
        
        current_price = closes.iloc[-1]
        latest_date = closes.index[-1].strftime("%Y-%m-%d")
        
        high_6m = highs.max()
        high_date = highs.idxmax().strftime("%Y-%m-%d")
        
        low_6m = lows.min()
        low_date = lows.idxmin().strftime("%Y-%m-%d")
        
        # 낙폭 계산
        drop_rate = ((current_price - high_6m) / high_6m) * 100
        # 저점 대비 반등률
        rebound_rate = ((current_price - low_6m) / low_6m) * 100 if low_6m > 0 else 0
        
        # 기술 지표
        rsi_14 = calculate_rsi(closes, period=14)
        ma_20 = closes.rolling(window=20).mean().iloc[-1]
        ma_50 = closes.rolling(window=50).mean().iloc[-1] if len(closes) >= 50 else np.nan
        ma_disparity_20 = ((current_price - ma_20) / ma_20) * 100 if pd.notna(ma_20) else np.nan
        
        avg_volume_20 = volumes.iloc[-20:].mean() if len(volumes) >= 20 else volumes.mean()
        latest_volume = volumes.iloc[-1]
        volume_ratio = (latest_volume / avg_volume_20) * 100 if avg_volume_20 > 0 else 100
        
        return {
            "Ticker": ticker,
            "Latest Date": latest_date,
            "Current Price ($)": round(current_price, 2),
            "6M High ($)": round(high_6m, 2),
            "High Date": high_date,
            "Drop Rate (%)": round(drop_rate, 2),
            "6M Low ($)": round(low_6m, 2),
            "Low Date": low_date,
            "Rebound (%)": round(rebound_rate, 2),
            "RSI(14)": round(rsi_14, 1) if pd.notna(rsi_14) else "N/A",
            "MA20 Disparity (%)": round(ma_disparity_20, 2) if pd.notna(ma_disparity_20) else "N/A",
            "Vol Ratio (%)": round(volume_ratio, 1)
        }
    except Exception as e:
        return None

def get_ticker_info(ticker):
    """기업 세부 정보(이름, 섹터, 시총 등) 가져오기"""
    try:
        t = yf.Ticker(ticker)
        info = t.info
        name = info.get("shortName", ticker)
        sector = info.get("sector", "N/A")
        industry = info.get("industry", "N/A")
        mkt_cap = info.get("marketCap", 0)
        mkt_cap_b = f"${mkt_cap / 1e9:.2f}B" if mkt_cap else "N/A"
        return {"Name": name, "Sector": sector, "Industry": industry, "Market Cap": mkt_cap_b}
    except:
        return {"Name": ticker, "Sector": "N/A", "Industry": "N/A", "Market Cap": "N/A"}

def run_analysis(threshold=-50.0, output_dir=None):
    print("=" * 70)
    print(f"📊 [NASDAQ 100] 최근 6개월 고점 대비 {threshold}% 이하 폭락주 검색")
    print("=" * 70)
    
    tickers = fetch_nasdaq100_tickers()
    print(f"[*] 총 {len(tickers)}개 나스닥 100 종목 시세 데이터를 다운로드합니다...")
    
    # 6개월치 데이터 일괄 다운로드
    try:
        df_all = yf.download(
            tickers=tickers,
            period="6mo",
            interval="1d",
            auto_adjust=True,
            group_by='ticker',
            progress=True,
            threads=True
        )
    except Exception as e:
        print(f"[Error] yfinance download failed: {e}")
        return []
    
    results = []
    print("\n[*] 개별 종목 지표 분석 진행 중...")
    for ticker in tqdm(tickers, desc="Analyzing"):
        try:
            if len(tickers) == 1:
                sub_df = df_all
            else:
                if ticker in df_all.columns.levels[0]:
                    sub_df = df_all[ticker].dropna(subset=['Close'])
                else:
                    continue
            
            res = analyze_ticker(ticker, sub_df)
            if res is not None:
                results.append(res)
        except Exception:
            continue
    
    if not results:
        print("[!] 유효한 분석 데이터가 없습니다.")
        return []
    
    df_results = pd.DataFrame(results)
    
    # 정렬 (낙폭이 가장 큰 순서)
    df_results = df_results.sort_values(by="Drop Rate (%)", ascending=True).reset_index(drop=True)
    
    # 폭락 기준 필터링 (Drop Rate <= threshold)
    crashed_df = df_results[df_results["Drop Rate (%)"] <= threshold].copy()
    
    print("\n" + "=" * 70)
    print(f"🎯 6개월 최고가 대비 {threshold}% 이상 폭락한 종목 ({len(crashed_df)}개 발견)")
    print("=" * 70)
    
    if not crashed_df.empty:
        # 기업 정보 보강
        print("[*] 선별 종목의 섹터 및 시가총액 정보 조회 중...")
        names, sectors, mkt_caps = [], [], []
        for ticker in crashed_df["Ticker"]:
            info = get_ticker_info(ticker)
            names.append(info["Name"])
            sectors.append(info["Sector"])
            mkt_caps.append(info["Market Cap"])
            
        crashed_df.insert(1, "Company Name", names)
        crashed_df.insert(2, "Sector", sectors)
        crashed_df.insert(3, "Market Cap", mkt_caps)
        
        display_cols = ["Ticker", "Company Name", "Sector", "Current Price ($)", "6M High ($)", "High Date", "Drop Rate (%)", "Rebound (%)", "RSI(14)"]
        print(tabulate(crashed_df[display_cols], headers="keys", tablefmt="fancy_grid", showindex=False))
    else:
        print(f"ℹ️ 나스닥 100 종목 중 최근 6개월 고점 대비 {threshold}% 이상 하락한 종목이 없습니다.")
        print("\n[참고] 상위 낙폭 상위 5개 종목 현황:")
        top5 = df_results.head(5)[["Ticker", "Current Price ($)", "6M High ($)", "Drop Rate (%)", "High Date", "RSI(14)"]]
        print(tabulate(top5, headers="keys", tablefmt="grid", showindex=False))

    # 결과 리포트 저장
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 전체 분석 CSV 저장
        all_csv_path = os.path.join(output_dir, f"nasdaq100_all_{date_str}.csv")
        df_results.to_csv(all_csv_path, index=False, encoding="utf-8-sig")
        
        # 마크다운 리포트 생성
        md_path = os.path.join(output_dir, "drop_50pct_summary.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"# 🇺🇸 NASDAQ 100 폭락주 분석 보고서\n\n")
            f.write(f"- **분석 일시**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"- **분석 기준**: 최근 6개월 최고가 대비 **{threshold}% 이하** 하락 종목\n")
            f.write(f"- **분석 대상 종목 수**: 총 {len(df_results)}개\n")
            f.write(f"- **선별된 폭락 종목 수**: **{len(crashed_df)}개**\n\n")
            
            if not crashed_df.empty:
                f.write("## 📉 50% 이상 폭락 종목 목록\n\n")
                f.write(crashed_df.to_markdown(index=False))
                f.write("\n\n")
            else:
                f.write(f"> **안내**: 현재 나스닥 100 종목 중 6개월 최고가 대비 {threshold}% 이상 하락한 종목은 없습니다.\n\n")
                f.write("### 🔍 낙폭 상위 10개 종목 (현황 모니터링)\n\n")
                f.write(df_results.head(10).to_markdown(index=False))
                f.write("\n\n")
                
        print(f"\n[+] 분석 리포트 저장 완료: {md_path}")
        print(f"[+] 전체 원본 데이터 저장 완료: {all_csv_path}")
        
    return crashed_df

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NASDAQ 100 6-Month 50% Drop Screener")
    parser.add_argument("--threshold", type=float, default=-50.0, help="Drop threshold percentage (default: -50.0)")
    parser.add_argument("--outdir", type=str, default="work/nasdaq100/reports", help="Output report directory")
    args = parser.parse_args()
    
    run_analysis(threshold=args.threshold, output_dir=args.outdir)
