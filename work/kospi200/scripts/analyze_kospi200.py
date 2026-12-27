#!/usr/bin/env python3
"""
KOSPI 200 최근 6개월 고점 대비 폭락주(-50% 이상) 스크리닝 스크립트
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import FinanceDataReader as fdr
from tabulate import tabulate
from tqdm import tqdm
import requests
from bs4 import BeautifulSoup

def fetch_kospi200_tickers():
    """KOSPI 200 종목 코드 및 종목명 수집 (네이버 금융 / FDR 활용)"""
    tickers = []
    
    # 1. pykrx 시도
    try:
        from pykrx import stock
        today_str = datetime.now().strftime("%Y%m%d")
        # 1028: 코스피 200 지수 코드
        pdf = stock.get_index_portfolio_deposit_file("1028")
        if len(pdf) > 0:
            for code in pdf:
                name = stock.get_market_ticker_name(code)
                tickers.append({"Code": code, "Name": name})
            if len(tickers) >= 150:
                return pd.DataFrame(tickers)
    except Exception as e:
        print(f"[Info] pykrx fetch fallback ({e})")
    
    # 2. 네이버 금융 KOSPI 200 크롤링 (페이지 1~20)
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        naver_tickers = []
        for page in range(1, 22):
            url = f"https://finance.naver.com/sise/entryJongmok.naver?&page={page}"
            res = requests.get(url, headers=headers, timeout=5)
            if res.status_code != 200:
                continue
            soup = BeautifulSoup(res.text, "html.parser")
            table = soup.find("table", {"class": "type_1"})
            if not table:
                continue
            for a in table.find_all("a", href=True):
                href = a['href']
                if "code=" in href:
                    code = href.split("code=")[-1]
                    name = a.text.strip()
                    if code and name and len(code) == 6:
                        naver_tickers.append({"Code": code, "Name": name})
        if len(naver_tickers) >= 100:
            df_n = pd.DataFrame(naver_tickers).drop_duplicates(subset=["Code"]).reset_index(drop=True)
            return df_n
    except Exception as e:
        print(f"[Info] Naver finance fetch fallback ({e})")
        
    # 3. FDR StockListing KOSPI 상위 200개 Fallback
    try:
        df_kospi = fdr.StockListing('KOSPI')
        df_top200 = df_kospi.sort_values(by="Marcap", ascending=False).head(200)[["Code", "Name"]]
        return df_top200.reset_index(drop=True)
    except Exception as e:
        print(f"[Error] FDR KOSPI fetch failed: {e}")
        return pd.DataFrame()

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

def analyze_stock(code, name, start_date):
    """개별 코스피 종목의 6개월 고점 대비 낙폭 및 지표 계산"""
    try:
        df = fdr.DataReader(code, start_date)
        if df is None or df.empty or len(df) < 20:
            return None
        
        closes = df['Close']
        highs = df['High']
        lows = df['Low']
        volumes = df['Volume']
        
        current_price = int(closes.iloc[-1])
        latest_date = closes.index[-1].strftime("%Y-%m-%d")
        
        high_6m = int(highs.max())
        high_date = highs.idxmax().strftime("%Y-%m-%d")
        
        low_6m = int(lows.min())
        low_date = lows.idxmin().strftime("%Y-%m-%d")
        
        drop_rate = ((current_price - high_6m) / high_6m) * 100
        rebound_rate = ((current_price - low_6m) / low_6m) * 100 if low_6m > 0 else 0
        
        rsi_14 = calculate_rsi(closes, period=14)
        ma_20 = closes.rolling(window=20).mean().iloc[-1]
        ma_disparity_20 = ((current_price - ma_20) / ma_20) * 100 if pd.notna(ma_20) else np.nan
        
        avg_vol_20 = volumes.iloc[-20:].mean() if len(volumes) >= 20 else volumes.mean()
        latest_vol = volumes.iloc[-1]
        vol_ratio = (latest_vol / avg_vol_20) * 100 if avg_vol_20 > 0 else 100
        
        return {
            "Code": code,
            "Name": name,
            "Latest Date": latest_date,
            "Current Price (KRW)": current_price,
            "6M High (KRW)": high_6m,
            "High Date": high_date,
            "Drop Rate (%)": round(drop_rate, 2),
            "6M Low (KRW)": low_6m,
            "Low Date": low_date,
            "Rebound (%)": round(rebound_rate, 2),
            "RSI(14)": round(rsi_14, 1) if pd.notna(rsi_14) else "N/A",
            "MA20 Disparity (%)": round(ma_disparity_20, 2) if pd.notna(ma_disparity_20) else "N/A",
            "Vol Ratio (%)": round(vol_ratio, 1)
        }
    except Exception:
        return None

def run_analysis(threshold=-50.0, output_dir=None):
    print("=" * 70)
    print(f"📊 [KOSPI 200] 최근 6개월 고점 대비 {threshold}% 이하 폭락주 검색")
    print("=" * 70)
    
    df_tickers = fetch_kospi200_tickers()
    if df_tickers.empty:
        print("[Error] 코스피 200 종목 목록을 가져오지 못했습니다.")
        return []
    
    print(f"[*] 총 {len(df_tickers)}개 코스피 200 종목 시세 수집 및 분석 시작...")
    
    # 6개월 전 날짜 계산
    start_date = (datetime.now() - timedelta(days=190)).strftime("%Y-%m-%d")
    
    results = []
    for _, row in tqdm(df_tickers.iterrows(), total=len(df_tickers), desc="Analyzing"):
        code = str(row['Code']).zfill(6)
        name = row['Name']
        res = analyze_stock(code, name, start_date)
        if res is not None:
            results.append(res)
            
    if not results:
        print("[!] 유효한 분석 데이터가 없습니다.")
        return []
    
    df_results = pd.DataFrame(results)
    df_results = df_results.sort_values(by="Drop Rate (%)", ascending=True).reset_index(drop=True)
    
    crashed_df = df_results[df_results["Drop Rate (%)"] <= threshold].copy()
    
    print("\n" + "=" * 70)
    print(f"🎯 6개월 최고가 대비 {threshold}% 이상 폭락한 종목 ({len(crashed_df)}개 발견)")
    print("=" * 70)
    
    if not crashed_df.empty:
        display_cols = ["Code", "Name", "Current Price (KRW)", "6M High (KRW)", "High Date", "Drop Rate (%)", "Rebound (%)", "RSI(14)"]
        print(tabulate(crashed_df[display_cols], headers="keys", tablefmt="fancy_grid", showindex=False))
    else:
        print(f"ℹ️ 코스피 200 종목 중 최근 6개월 고점 대비 {threshold}% 이상 하락한 종목이 없습니다.")
        print("\n[참고] 낙폭 상위 5개 종목 현황:")
        top5 = df_results.head(5)[["Code", "Name", "Current Price (KRW)", "6M High (KRW)", "Drop Rate (%)", "High Date", "RSI(14)"]]
        print(tabulate(top5, headers="keys", tablefmt="grid", showindex=False))
        
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        all_csv_path = os.path.join(output_dir, f"kospi200_all_{date_str}.csv")
        df_results.to_csv(all_csv_path, index=False, encoding="utf-8-sig")
        
        md_path = os.path.join(output_dir, "drop_50pct_summary.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"# 🇰🇷 KOSPI 200 폭락주 분석 보고서\n\n")
            f.write(f"- **분석 일시**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"- **분석 기준**: 최근 6개월 최고가 대비 **{threshold}% 이하** 하락 종목\n")
            f.write(f"- **분석 대상 종목 수**: 총 {len(df_results)}개\n")
            f.write(f"- **선별된 폭락 종목 수**: **{len(crashed_df)}개**\n\n")
            
            if not crashed_df.empty:
                f.write("## 📉 50% 이상 폭락 종목 목록\n\n")
                f.write(crashed_df.to_markdown(index=False))
                f.write("\n\n")
            else:
                f.write(f"> **안내**: 현재 코스피 200 종목 중 6개월 최고가 대비 {threshold}% 이상 하락한 종목은 없습니다.\n\n")
                f.write("### 🔍 낙폭 상위 10개 종목 (현황 모니터링)\n\n")
                f.write(df_results.head(10).to_markdown(index=False))
                f.write("\n\n")
                
        print(f"\n[+] 분석 리포트 저장 완료: {md_path}")
        print(f"[+] 전체 원본 데이터 저장 완료: {all_csv_path}")
        
    return crashed_df

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="KOSPI 200 6-Month 50% Drop Screener")
    parser.add_argument("--threshold", type=float, default=-50.0, help="Drop threshold percentage (default: -50.0)")
    parser.add_argument("--outdir", type=str, default="work/kospi200/reports", help="Output report directory")
    args = parser.parse_args()
    
    run_analysis(threshold=args.threshold, output_dir=args.outdir)
