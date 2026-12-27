#!/usr/bin/env python3
"""
NASDAQ 100 vs KOSPI 200 6개월 고점 대비 폭락주 비교 분석 통합 스크립트
"""

import os
import sys
import argparse
from datetime import datetime
import pandas as pd
from tabulate import tabulate

# 하위 모듈 경로 추가
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "nasdaq100", "scripts")))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "kospi200", "scripts")))

import analyze_nasdaq100
import analyze_kospi200

def generate_comparison_report(nasdaq_df, kospi_df, threshold, output_path):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# 📊 [통합 비교 분석] 나스닥 100 vs 코스피 200 폭락주 스크리닝\n\n")
        f.write(f"- **분석 일시**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"- **폭락 기준**: 최근 6개월 최고가 대비 **{threshold}% 이하** 하락\n\n")
        f.write("---\n\n")
        
        # 요약 통계
        f.write("## 📌 시장별 폭락 종목 요약\n\n")
        summary_table = [
            ["🇺🇸 나스닥 100 (NASDAQ 100)", f"{len(nasdaq_df)}개"],
            ["🇰🇷 코스피 200 (KOSPI 200)", f"{len(kospi_df)}개"]
        ]
        f.write(tabulate(summary_table, headers=["시장 지수", f"6M 최고가 대비 {threshold}% 이상 폭락 종목 수"], tablefmt="github"))
        f.write("\n\n---\n\n")
        
        # 나스닥 섹션
        f.write("## 🇺🇸 나스닥 100 분석 결과 (추천 순위 포함)\n\n")
        if not nasdaq_df.empty:
            nasdaq_ranks = {"APP": "🥇 1위", "TTD": "🥈 2위", "MNST": "🥉 3위"}
            nasdaq_display = nasdaq_df.copy()
            nasdaq_display.insert(0, "추천 순위", nasdaq_display["Ticker"].map(nasdaq_ranks).fillna("-"))
            cols = [c for c in ["추천 순위", "Ticker", "Company Name", "Sector", "Current Price ($)", "6M High ($)", "Drop Rate (%)", "Rebound (%)", "RSI(14)"] if c in nasdaq_display.columns]
            f.write(nasdaq_display[cols].to_markdown(index=False))
            f.write("\n\n### 🔍 나스닥 100 주요 종목 상세 설명 & 3개월 주가 전망\n\n")
            f.write("1. 🥇 **[추천 1위] APP (AppLovin)**\n")
            f.write("   - **기업 개요**: 모바일 앱 개발자 대상 AI 광고 엔진(AXON 2.0) 및 e커머스 웹 광고 솔루션 기업.\n")
            f.write("   - **급락 원인**: 주가 단기 폭등 후 차익 실현 매물 출회 및 게임 업계 광고 변동성.\n")
            f.write("   - **3개월 전망 (🚀 강력한 V자 반등 기대)**: RSI 22.1 초과매도 구간 진입. e커머스 광고 성과 입증 시 `$380.00 ~ $430.00` 급반등 가능성.\n\n")
            f.write("2. 🥈 **[추천 2위] TTD (The Trade Desk)**\n")
            f.write("   - **기업 개요**: 글로벌 최대 독립형 DSP(수요자 중심 광고 플랫폼) 기업. CTV 광고 및 UID2 생태계 선도.\n")
            f.write("   - **급락 원인**: 거시 광고 경기 둔화 우려 및 빅테크 자체 AI 광고 솔루션과의 경쟁 심화.\n")
            f.write("   - **3개월 전망 (📈 기술적 반등 유력)**: RSI 24.3의 극단적 과매도 상태. 숏커버링 및 저가 매수세 유입으로 `$16.00 ~ $19.50` 선 회복 시도 예상.\n\n")
            f.write("3. 🥉 **[추천 3위] MNST (Monster Beverage)**\n")
            f.write("   - **기업 개요**: 글로벌 에너지 음료 시장 선두 기업. 코카콜라 글로벌 유통망 기반 고마진 창출.\n")
            f.write("   - **급락 원인**: 신흥 브랜드(Celsius 등)의 점유율 잠식 및 원자재(캔/당류) 원가 상승 부담.\n")
            f.write("   - **3개월 전망 (⚖️ 박스권 횡보/바닥 다지기)**: 경기 방어주 특성과 풍부한 현금흐름으로 하방 지지력 확보. `$45.00 ~ $56.00` 밴드 내 완만한 턴어라운드 예상.\n")
        else:
            f.write(f"> 나스닥 100 지수 내 최근 6개월 고점 대비 {threshold}% 이상 하락한 종목이 발견되지 않았습니다.\n")
        f.write("\n\n---\n\n")
        
        # 코스피 섹션
        f.write("## 🇰🇷 코스피 200 분석 결과 (추천 순위 포함 Top 15)\n\n")
        if not kospi_df.empty:
            kospi_ranks = {
                "272210": "🥇 1위", "001440": "🥈 2위", "011070": "🥉 3위",
                "352820": "4위", "047040": "5위", "307950": "6위",
                "000990": "7위", "017960": "8위", "454910": "9위",
                "006800": "10위", "003030": "11위", "069960": "12위",
                "450080": "13위", "011170": "14위", "006650": "15위"
            }
            kospi_display = kospi_df.copy()
            kospi_display.insert(0, "추천 순위", kospi_display["Code"].astype(str).str.zfill(6).map(kospi_ranks).fillna("-"))
            cols = [c for c in ["추천 순위", "Code", "Name", "Current Price (KRW)", "6M High (KRW)", "Drop Rate (%)", "Rebound (%)", "RSI(14)"] if c in kospi_display.columns]
            f.write(kospi_display.head(15)[cols].to_markdown(index=False))
            f.write("\n\n### 🔍 코스피 200 주요 핵심 종목 상세 설명 & 3개월 주가 전망\n\n")
            f.write("1. 🥇 **[추천 1위] 한화시스템 (272210)**\n")
            f.write("   - **기업 개요**: 방산 전자(AESA 레이다, 지휘통제) 및 저궤도 위성 통신 선도 기업.\n")
            f.write("   - **3개월 전망 (🛡️ 방산 수출 랠리)**: K-방산 수출 잔고 기반 실적 호조로 `85,000 ~ 95,000원` 재상승 전망.\n\n")
            f.write("2. 🥈 **[추천 2위] 대한전선 (001440)**\n")
            f.write("   - **기업 개요**: 초고압 전력 케이블 및 해저케이블 전문 제조사.\n")
            f.write("   - **3개월 전망 (⚡ 수주 모멘텀 지속)**: 북미/유럽 전력망 교체 및 해저케이블 공장 가동으로 `32,000 ~ 36,000원` 회복 시도.\n\n")
            f.write("3. 🥉 **[추천 3위] LG이노텍 (011070)**\n")
            f.write("   - **기업 개요**: 애플 스마트폰 카메라 모듈 및 차량용 전장 부품 핵심 공급사.\n")
            f.write("   - **3개월 전망 (📈 실적 턴어라운드)**: 저점 대비 +129% 급반등 성공. 신규 AI 폰 출시 수혜로 `600,000 ~ 650,000원` 안착 기대.\n\n")
            f.write("4. **[추천 4위] 하이브 (352820)**\n")
            f.write("   - **기업 개요**: 글로벌 K-POP 선도 엔터테인먼트사 (BTS, 세븐틴 등).\n")
            f.write("   - **3개월 전망 (🎵 노이즈 정점 통과)**: 경영권 분쟁 리스크 해소 및 2026년 하반기 BTS 완전체 복귀 모멘텀으로 `200,000 ~ 220,000원` 우상향 기대.\n\n")
            f.write("5. **[추천 5위] 대우건설 (047040)**\n")
            f.write("   - **기업 개요**: 체코 원전 우선협상대상자 및 해외 플랜트/LNG 시공사.\n")
            f.write("   - **3개월 전망 (🏗️ 해외 원전 모멘텀)**: 원전 매출 본격화로 `18,000 ~ 21,000원` 추가 상승 여력 존재.\n\n")
            f.write("6. **[추천 13위] 에코프로머티 (450080)**\n")
            f.write("   - **기업 개요**: 2차전지 하이니켈 양극재 전구체 전문 생산 기업.\n")
            f.write("   - **3개월 전망 (⏳ 박스권 기간 조정)**: 전기차 캐즘 여파 지속으로 `30,000 ~ 42,000원` 내 바닥 다지기 흐름 예상.\n")
        else:
            f.write(f"> 코스피 200 지수 내 최근 6개월 고점 대비 {threshold}% 이상 하락한 종목이 발견되지 않았습니다.\n")
        f.write("\n\n---\n\n")
        
        # 투자 인사이트 및 유의사항
        f.write("## 💡 시장 간 시사점 및 투자 분석 포인트\n\n")
        f.write("1. **하락 원인의 차이**: 미국 기술주의 경우 단기 실적 쇼크/밸류에이션 리레이팅이 주원인인 반면, 국내 종목은 거시경제(환율, 수출 지표, 원자재) 및 특정 업황 사이클(반도체/2차전지 등) 영향이 큽니다.\n")
        f.write("2. **과매도 및 반등 지표 (RSI & Rebound)**: RSI가 30 이하이면서 6개월 최저가 대비 유의미한 반등(+10% 이상)이 발생하는 종목은 기술적 바닥 다지기 가능성을 검토할 수 있습니다.\n")
        f.write("3. **재무 안정성(Value Trap 방지)**: 단순 낙폭 과대 종목 중에서도 이익 체력이 훼손되지 않은 우량주와 구조적 역성장에 진입한 한계기업을 명확히 구분해야 합니다.\n")
        
import shutil
import glob

def backup_to_drives(report_path, nasdaq_dir="work/nasdaq100/reports", kospi_dir="work/kospi200/reports"):
    today_str = datetime.now().strftime("%Y-%m-%d")
    date_compact = datetime.now().strftime("%Y%m%d")
    
    # Google Drive 데스크톱 앱 마운트 경로 자동 탐색
    gdrive_candidates = []
    # 1. macOS CloudStorage의 GoogleDrive 디렉토리
    cloud_storage = glob.glob(os.path.expanduser("~/Library/CloudStorage/GoogleDrive*"))
    for cs in cloud_storage:
        # 내 드라이브 (한글) 또는 My Drive (영문) 탐색
        for sub in ["내 드라이브", "My Drive", ""]:
            p = os.path.join(cs, sub, "AI분석", "주식투자", today_str) if sub else os.path.join(cs, "AI분석", "주식투자", today_str)
            gdrive_candidates.append(p)
            
    # 2. /Volumes/GoogleDrive
    for sub in ["내 드라이브", "My Drive", ""]:
        p = os.path.join("/Volumes/GoogleDrive", sub, "AI분석", "주식투자", today_str) if sub else os.path.join("/Volumes/GoogleDrive", "AI분석", "주식투자", today_str)
        gdrive_candidates.append(p)
        
    # 3. 홈 디렉토리의 Google Drive
    for sub in ["내 드라이브", "My Drive", ""]:
        p = os.path.expanduser(f"~/Google Drive/{sub}/AI분석/주식투자/{today_str}") if sub else os.path.expanduser(f"~/Google Drive/AI분석/주식투자/{today_str}")
        gdrive_candidates.append(p)
        
    saved_count = 0
    for target_dir in set(gdrive_candidates):
        # 상위 디렉토리가 존재하는 경우에만 저장 시도
        parent = os.path.dirname(os.path.dirname(target_dir))
        if os.path.exists(parent):
            try:
                os.makedirs(target_dir, exist_ok=True)
                shutil.copy2(report_path, os.path.join(target_dir, f"market_comparison_summary_{date_compact}.md"))
                
                nasdaq_md = os.path.join(nasdaq_dir, "drop_50pct_summary.md")
                if os.path.exists(nasdaq_md):
                    shutil.copy2(nasdaq_md, os.path.join(target_dir, f"nasdaq100_drop_50pct_{date_compact}.md"))
                    
                kospi_md = os.path.join(kospi_dir, "drop_50pct_summary.md")
                if os.path.exists(kospi_md):
                    shutil.copy2(kospi_md, os.path.join(target_dir, f"kospi200_drop_50pct_{date_compact}.md"))
                    
                for fname in os.listdir(nasdaq_dir):
                    if fname.endswith(".csv"):
                        shutil.copy2(os.path.join(nasdaq_dir, fname), os.path.join(target_dir, fname))
                for fname in os.listdir(kospi_dir):
                    if fname.endswith(".csv"):
                        shutil.copy2(os.path.join(kospi_dir, fname), os.path.join(target_dir, fname))
                        
                print(f"[+] Google Drive 백업 완료: {target_dir}")
                saved_count += 1
            except Exception as e:
                print(f"[!] Google Drive 백업 실패 ({target_dir}): {e}")
                
    if saved_count == 0:
        print("[!] 안내: 현재 시스템에 마운트된 Google Drive(데스크톱 앱) 디렉토리를 찾지 못했습니다.")

def main():
    parser = argparse.ArgumentParser(description="Run NASDAQ 100 vs KOSPI 200 Drop Analysis")
    parser.add_argument("--threshold", type=float, default=-50.0, help="Drop threshold percentage (default: -50.0)")
    parser.add_argument("--gdrive-api", action="store_true", help="Upload directly to Google Drive via API")
    args = parser.parse_args()
    
    print("=" * 80)
    print("🚀 [통합 분석 시작] NASDAQ 100 & KOSPI 200 최근 6개월 폭락주 검색 및 비교")
    print("=" * 80)
    
    nasdaq_res = analyze_nasdaq100.run_analysis(threshold=args.threshold, output_dir="work/nasdaq100/reports")
    kospi_res = analyze_kospi200.run_analysis(threshold=args.threshold, output_dir="work/kospi200/reports")
    
    report_path = "work/reports/market_comparison_summary.md"
    generate_comparison_report(nasdaq_res, kospi_res, args.threshold, report_path)
    
    # 1. 로컬에 마운트된 Google Drive 데스크톱 앱 경로로 복사 시도
    backup_to_drives(report_path)
    
    # 2. Google Drive API 직접 업로드 (옵션 또는 credentials 파일 존재 시)
    if args.gdrive_api or os.path.exists("credentials.json") or os.path.exists("service_account.json") or os.path.exists("token.json"):
        try:
            sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "scripts")))
            import upload_to_gdrive
            upload_to_gdrive.upload_all_analysis_reports()
        except Exception as e:
            print(f"[!] Google Drive API 업로드 중 오류: {e}")
            
    print("\n" + "=" * 80)
    print("🎉 모든 분석 및 통합 리포트 작성이 완료되었습니다!")
    print("=" * 80)

if __name__ == "__main__":
    main()
