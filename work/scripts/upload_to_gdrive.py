#!/usr/bin/env python3
"""
Google Drive API 직접 업로더
구글 드라이브(Web)의 'AI분석 > 주식투자 > YYYY-MM-DD' 경로에 리포트 및 데이터를 업로드합니다.
"""

import os
import sys
import glob
from datetime import datetime
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google.oauth2 import service_account

# Google Drive 전체 파일 접근 권한 스코프
SCOPES = ['https://www.googleapis.com/auth/drive']

def get_drive_service(credentials_path="credentials.json", token_path="token.json", service_account_path="service_account.json"):
    """
    Google Drive API 서비스 객체 인증 및 생성
    1. service_account.json 이 있으면 서비스 계정으로 인증
    2. credentials.json 이 있으면 OAuth 2.0 사용자 인증 (최초 1회 브라우저 로그인)
    """
    creds = None
    
    # 1. 서비스 계정 파일 확인
    if os.path.exists(service_account_path):
        print(f"[*] 서비스 계정 키({service_account_path})를 사용하여 인증합니다...")
        creds = service_account.Credentials.from_service_account_file(
            service_account_path, scopes=SCOPES
        )
        return build('drive', 'v3', credentials=creds)
    
    # 2. OAuth 토큰 캐시 확인
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        
    # 3. 유효하지 않거나 토큰이 없으면 새로 인증
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("[*] 기존 Google OAuth 토큰을 갱신합니다...")
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_path):
                print("=" * 80)
                print("⚠️ [Google Drive API 인증 안내]")
                print("Google Drive API로 직접 업로드하려면 Google Cloud의 인증 키 파일이 필요합니다.")
                print(f"1. Google Cloud Console(https://console.cloud.google.com/)에서 'Google Drive API'를 사용 설정하세요.")
                print(f"2. OAuth 클라이언트 ID(데스크톱 앱)를 생성하고 JSON을 다운로드하여 프로젝트 루트에 '{credentials_path}' 로 저장하세요.")
                print(f"   (또는 Service Account 키를 '{service_account_path}' 로 저장하세요.)")
                print("=" * 80)
                return None
                
            print(f"[*] '{credentials_path}' 파일을 사용하여 브라우저 인증을 시작합니다...")
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
            
        # 토큰 저장
        with open(token_path, 'w', encoding='utf-8') as token_file:
            token_file.write(creds.to_json())
            print(f"[+] 새 토큰이 '{token_path}'에 저장되었습니다.")
            
    return build('drive', 'v3', credentials=creds)

def get_or_create_folder(service, folder_name, parent_id=None):
    """지정된 부모 폴더 아래에 특정 이름의 폴더를 검색하거나 없으면 새로 생성"""
    query = f"name = '{folder_name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    if parent_id:
        query += f" and '{parent_id}' in parents"
    else:
        query += " and 'root' in parents"
        
    results = service.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
    files = results.get('files', [])
    
    if files:
        # 기존 폴더 반환
        return files[0]['id']
    else:
        # 새 폴더 생성
        file_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        if parent_id:
            file_metadata['parents'] = [parent_id]
            
        folder = service.files().create(body=file_metadata, fields='id').execute()
        print(f"[+] Google Drive 폴더 생성: '{folder_name}' (ID: {folder.get('id')})")
        return folder.get('id')

def upload_file_to_folder(service, file_path, folder_id, custom_filename=None):
    """로컬 파일을 구글 드라이브 폴더에 업로드 (기존 동일 파일 있으면 업데이트)"""
    file_name = custom_filename if custom_filename else os.path.basename(file_path)
    
    # 기존 파일 검색
    query = f"name = '{file_name}' and '{folder_id}' in parents and trashed = false"
    results = service.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
    files = results.get('files', [])
    
    mime_type = 'text/markdown' if file_name.endswith('.md') else 'text/csv' if file_name.endswith('.csv') else 'application/octet-stream'
    media = MediaFileUpload(file_path, mimetype=mime_type, resumable=True)
    
    if files:
        # 기존 파일 덮어쓰기 (Update)
        file_id = files[0]['id']
        updated_file = service.files().update(
            fileId=file_id,
            media_body=media,
            fields='id, name, webViewLink'
        ).execute()
        print(f"  [🔄 갱신 완료] {file_name}")
        return updated_file
    else:
        # 새 파일 업로드 (Create)
        file_metadata = {
            'name': file_name,
            'parents': [folder_id]
        }
        uploaded_file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id, name, webViewLink'
        ).execute()
        print(f"  [📤 업로드 완료] {file_name}")
        return uploaded_file

def upload_all_analysis_reports(service=None, date_str=None):
    """
    통합 리포트 및 나스닥/코스피 리포트, CSV 데이터를 Google Drive에 일괄 업로드
    구조: AI분석 > 주식투자 > YYYY-MM-DD
    """
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    date_compact = date_str.replace("-", "")
    
    if service is None:
        service = get_drive_service()
        if service is None:
            return False
            
    print("\n" + "=" * 70)
    print(f"☁️ [Google Drive API] 'AI분석 > 주식투자 > {date_str}' 업로드 시작")
    print("=" * 70)
    
    # 1. 폴더 계층 구조 확인 및 생성
    ai_folder_id = get_or_create_folder(service, "AI분석")
    stock_folder_id = get_or_create_folder(service, "주식투자", parent_id=ai_folder_id)
    date_folder_id = get_or_create_folder(service, date_str, parent_id=stock_folder_id)
    
    # 2. 업로드할 대상 파일 목록 준비
    upload_targets = []
    
    # 메인 통합 리포트
    main_report = "work/reports/market_comparison_summary.md"
    if os.path.exists(main_report):
        upload_targets.append((main_report, f"market_comparison_summary_{date_compact}.md"))
        
    # 나스닥 100 리포트 & CSV
    nasdaq_md = "work/nasdaq100/reports/drop_50pct_summary.md"
    if os.path.exists(nasdaq_md):
        upload_targets.append((nasdaq_md, f"nasdaq100_drop_50pct_{date_compact}.md"))
    for csv_file in glob.glob("work/nasdaq100/reports/*.csv"):
        upload_targets.append((csv_file, os.path.basename(csv_file)))
        
    # 코스피 200 리포트 & CSV
    kospi_md = "work/kospi200/reports/drop_50pct_summary.md"
    if os.path.exists(kospi_md):
        upload_targets.append((kospi_md, f"kospi200_drop_50pct_{date_compact}.md"))
    for csv_file in glob.glob("work/kospi200/reports/*.csv"):
        upload_targets.append((csv_file, os.path.basename(csv_file)))
        
    print(f"\n[*] 총 {len(upload_targets)}개 파일을 Google Drive로 업로드합니다...")
    uploaded_links = []
    for local_path, remote_name in upload_targets:
        res = upload_file_to_folder(service, local_path, date_folder_id, custom_filename=remote_name)
        if res and 'webViewLink' in res:
            uploaded_links.append((remote_name, res.get('webViewLink')))
            
    print("\n" + "=" * 70)
    print("🎉 Google Drive 웹 업로드가 성공적으로 완료되었습니다!")
    print(f"📁 대상 폴더: AI분석 > 주식투자 > {date_str}")
    print("=" * 70)
    return True

if __name__ == "__main__":
    upload_all_analysis_reports()
