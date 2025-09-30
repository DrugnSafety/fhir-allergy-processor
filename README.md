# FHIR 데이터 처리 시스템 v2

HL7 FHIR 표준 기반 Patient 및 AllergyIntolerance 리소스 데이터를 추출, 정제, 통합하는 Python 시스템입니다.

## 📋 주요 기능

- **FHIR 리소스 처리**: Patient 및 AllergyIntolerance 리소스 추출
- **데이터 통합**: 환자 정보와 알레르기 정보 자동 매칭
- **다양한 입력 지원**: 
  - Patient와 AllergyIntolerance 개별 파일
  - 통합 파일 (하나의 파일에 모든 리소스 포함)
- **데이터 정제**: URL 접두사 제거 및 불필요한 필드 정리
- **다중 출력 형식**: JSON 및 Excel (다중 시트)
- **GUI 지원**: Streamlit 웹 인터페이스
- **버전 관리**: 리소스 버전 히스토리 추적
- **오류 처리**: 상세한 오류 로그 및 보고서

## 🚀 빠른 시작

### 1. 가상환경 설정

```bash
# 가상환경 생성
python3 -m venv .venv

# 가상환경 활성화
source .venv/bin/activate  # macOS/Linux
# 또는
.venv\Scripts\activate  # Windows

# 의존성 설치
pip install -r requirements.txt
```

### 2. 사용 방법

#### 방법 1: Streamlit GUI (추천)

```bash
streamlit run streamlit_gui.py
```
- 브라우저에서 `http://localhost:8501` 접속
- 파일 업로드 후 "데이터 처리 시작" 클릭

#### 방법 2: 명령줄 인터페이스

```bash
# 통합 파일 처리 (Patient + AllergyIntolerance가 하나의 파일에)
python fhir_data_processor_v2.py --combined input/통합데이터.json --output-prefix "통합처리"

# 개별 파일 처리
python fhir_data_processor_v2.py \
    --patient input/충북대_약물환자수_20240503.json \
    --allergy input/충북대_통합조정_20240523.json \
    --output-prefix "개별처리"

# AllergyIntolerance만 처리
python fhir_data_processor_v2.py \
    --allergy input/충북대_통합조정_20240523.json \
    --output-prefix "알레르기만"
```

## 📁 프로젝트 구조

```
약알정공_pydantic_parser/
│
├── input/                          # 입력 FHIR 번들 파일
│   ├── 충북대_약물환자수_20240503.json
│   └── 충북대_통합조정_20240523.json
│
├── output/                         # 처리된 데이터 출력
│   ├── *_integrated_data_*.json   # 통합 JSON 데이터
│   ├── *_integrated_data_*.xlsx   # Excel 파일 (다중 시트)
│   └── *_version_history_*.json   # 버전 히스토리
│
├── result/                         # 실행 보고서 및 로그
│   ├── *_실행_결과_보고서_*.md
│   └── *_error_log_*.json
│
├── fhir_data_processor_v2.py      # 메인 처리 엔진
├── fhir_pydantic_models.py        # FHIR Pydantic 모델
├── error_handler.py               # 오류 처리 모듈
├── streamlit_gui.py               # Streamlit GUI
└── README.md                      # 프로젝트 문서
```

## 📊 출력 데이터 구조

### JSON 구조

```json
{
  "patient_id": "10295",
  "patient_name": "홍길동",
  "birth_date": "1990-01-01",
  "gender": "male",
  "telecom_value": "010-1234-5678",
  "address_text": "서울시 강남구...",
  "address_postal_code": "12345",
  "managing_organization_reference": "Organization/9842",
  "allergy_id": "10131",
  "category": "medication",
  "recorded_date": "2024-04-23",
  "propensity": {
    "clinical_status": "active",
    "manifestation": ["mdr#10037660#발열"],
    "type": ["Allergy to drug (finding)"],
    "severity": ["severe"],
    "confirmation": ["Confirmed by iv challenge"],
    "causality": ["Certain"],
    "propensity_code": {
      "known_reaction_risk": ["ATC#J01XA01#vancomycin"],
      "potentially_crossreactive_risk": [],
      "no_known_reaction_risk": ["ATC#J01CA04#amoxicillin"]
    },
    "recommendation": "세파클러 과민반응..."
  },
  "reactions": [
    {
      "reaction_number": 1,
      "onset": "2023-03-10",
      "manifestations": ["mdr#10002218#아나필락시스"],
      "substances": ["kdcode#A29502491#CEFACLOR CAP 250mg"],
      "severity": "severe",
      "causality": ["certain"],
      "description": "..."
    }
  ]
}
```

### Excel 시트 구조

- **total**: 모든 데이터 통합 시트
- **Known Reaction Risk**: 금기 약물 목록
- **Potentially Crossreactive**: 주의 약물 목록
- **No Known Reaction Risk**: 사용 가능 약물 목록
- **Reaction 1~N Manifestations**: 반응별 증상
- **Reaction 1~N Substances**: 반응별 약물

## ⚙️ 명령줄 옵션

| 옵션 | 설명 |
|------|------|
| `--patient` | Patient 리소스 파일 경로 |
| `--allergy` | AllergyIntolerance 리소스 파일 경로 |
| `--combined` | 통합 파일 경로 (Patient + AllergyIntolerance) |
| `--output-prefix` | 출력 파일명 접두사 (기본: "processed") |
| `--no-clean` | 데이터 정제 비활성화 |

## 🔧 데이터 정제 규칙

### 제거되는 필드
- `resource.address.extension.url`
- `resource.clinicalStatus.coding.system`
- `resource.identifier.type.coding.system`
- `resource.identifier.type.coding.code`

### URL 접두사 제거
- `http://terminology.hl7.org/CodeSystem/`
- `http://hl7.org/fhir/ValueSet/adverse-event-causality-assess##`
- `http://snomed.info/sct##`
- `https://hins.or.kr/fhir/Allergy-MyHealthWay/ValueSet/`
- `https://biz.kpis.or.kr/CodeSystem`

## 📝 주요 변경사항 (v2)

1. **통합 파일 지원**: 하나의 파일에 Patient와 AllergyIntolerance가 모두 있는 경우 처리 가능
2. **데이터 구조 개선**:
   - Patient 정보 확장 (주소, 연락처, 관리기관 등)
   - Propensity 필드 그룹화 및 재구성
   - Reaction 데이터 완전 추출
3. **축약 형식**: 
   - manifestation: `mdr#code#display`
   - propensity_code: `ATC#code#display`
4. **Excel 출력 개선**: 다중 시트로 데이터 분리

## 🛠️ 요구사항

- Python 3.8+
- pandas
- pydantic
- streamlit
- xlsxwriter
- openpyxl

## 📞 문의

프로젝트 관련 문의사항이 있으시면 이슈를 등록해주세요.

## 📄 라이선스

이 프로젝트는 연구 목적으로 개발되었습니다.