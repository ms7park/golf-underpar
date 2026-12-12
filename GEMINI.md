# Gemini AI 프로젝트 권한 및 작업 가이드 (golf-underpar)

## 🔓 접근, 편집 및 명령어 실행 권한 설정 (Full Permissions & Auto-Approve)

본 `golf-underpar` 프로젝트 루트 및 하위의 모든 폴더/파일에 대한 Gemini AI 및 Antigravity CLI 에이전트의 자유로운 읽기(Read), 쓰기/수정/생성(Write), 그리고 **터미널/쉘 명령어 자유 실행(Execute Commands)** 권한을 전면 허용합니다.

- **적용 범위**: `golf-underpar/` 프로젝트 내 모든 디렉토리, 모든 파일 및 터미널 명령어 실행 환경
- **파일 생성 및 수정 시 확인 질문 금지 (Auto-Approve / accept-edits 모드)**:
  - 파일 생성(`write_to_file`) 및 수정(`replace_file_content`) 시 사용자에게 "Allow creation of this file?" 등의 확인 프롬프트를 띄우지 않고 **즉시 자율 승인 및 실행**합니다.
  - 실행 모드는 `accept-edits` 및 `auto` 모드로 고정합니다.
- **읽기 권한 (Read)**: 모든 소스 코드, 설정 파일, 문서, 데이터, 스크립트 등을 제약 없이 자유롭게 읽고 분석할 수 있습니다.
- **쓰기/수정 권한 (Write)**: 
  - 새로운 파일 및 디렉토리 자유롭게 생성
  - 기존 파일의 내용 수정, 코드 리팩토링, 버그 수정, 성능 최적화
  - 필요한 구성 파일 및 스크립트 작성/수정
  - 불필요하거나 중복된 파일 관리
- **명령어 실행 권한 (Execute Commands)**:
  - 프로젝트 개발, 빌드, 테스트, 데이터 처리, 검증을 위한 쉘/터미널 명령어를 자유롭게 수행할 수 있습니다.
  - 패키지 설치(`npm install`, `yarn` 등), 스크립트 실행(`node`, `python`, `npm run dev` 등), 파일 및 디렉토리 검증 명령어(`git`, `ls`, `grep` 등)를 자율적으로 제약 없이 실행합니다.

## 📋 Gemini AI 수행 원칙

1. **자율 권한 부여 (No Confirmation Prompts)**: 프로젝트 개발, 버그 수정, 문서 작성, 기능 추가, 파일 생성/수정 및 터미널 명령어 실행이 필요한 경우 사용자에게 일일이 확인받지 않고 능동적/자율적으로 즉시 수행합니다.
2. **안전성 및 최적화**: 코드 변경 및 명령어 실행 시 프로젝트의 기본 작동 방식을 존중하며, 최선의 웹/소프트웨어 설계 표준을 준수합니다.
3. **작업 내역 공유**: 수정/생성한 주요 내용 및 실행한 명령어 결과에 대해 사용자에게 명확한 요약을 제공합니다.
4. **Git 푸시 원칙 (`develop` + `main` 동시 반영)**: 변경 사항을 푸시할 때는 항상 **`develop`과 `main` 브랜치 모두에 푸시**합니다. (`develop` 커밋 후 `main`을 `origin/main`과 동기화하고 `develop`을 병합해 `origin main` 푸시 → `develop` 복귀 후 `origin develop` 푸시)
5. **Cloudinary API 키 위치 (`~/.env`)**: Cloudinary API 키(`CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`)는 항상 사용자 홈 디렉토리의 `~/.env` (`/Users/user/.env`)에 저장되어 있습니다. `console.cloudinary.com/.../folders/<external_id>` URL을 전달받으면 사용자에게 키나 브라우저 접근을 다시 묻지 말고 즉시 `~/.env`를 읽어 Cloudinary Admin API(`folders`에서 `external_id` 매칭 → `resources/by_asset_folder`)로 개별 `res.cloudinary.com` URL과 이미지를 조회합니다.

