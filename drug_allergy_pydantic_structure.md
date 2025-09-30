# FHIR 약물 알레르기 Pydantic 구조 문서 v2

## 📋 개요

이 문서는 FHIR 표준 기반 약물 알레르기 데이터 구조를 Pydantic 모델로 정의한 내용을 설명합니다.

## 🏗️ 데이터 구조

### 1. 통합 데이터 구조

```python
class IntegratedRecord:
    # Patient 정보 (Root Level)
    patient_id: str
    patient_name: str
    birth_date: str
    gender: str
    telecom_value: str
    address_text: str
    address_postal_code: str
    managing_organization_reference: str
    
    # AllergyIntolerance 정보 (Root Level)
    allergy_id: str
    category: str
    recorded_date: str
    identifier_system: str
    identifier_value: str
    meta_last_updated: str
    meta_source: str
    asserter_reference: str
    
    # Propensity 정보 (Grouped)
    propensity: PropensityInfo
    
    # Reactions 정보 (List)
    reactions: List[ReactionInfo]
```

### 2. Propensity 구조

```python
class PropensityInfo:
    clinical_status: str  # active, inactive, resolved
    manifestation: List[str]  # Format: "mdr#code#display"
    type: List[str]  # Allergy types
    severity: List[str]  # mild, moderate, severe
    confirmation: List[str]  # Confirmation methods
    causality: List[str]  # Causality assessments
    propensity_code: PropensityCode
    recommendation: str  # 권고사항
```

### 3. PropensityCode 구조

```python
class PropensityCode:
    known_reaction_risk: List[str]  # Format: "ATC#code#display"
    potentially_crossreactive_risk: List[str]  # Format: "ATC#code#display"
    no_known_reaction_risk: List[str]  # Format: "ATC#code#display"
```

### 4. Reaction 구조

```python
class ReactionInfo:
    reaction_number: int
    onset: str  # Date format: YYYY-MM-DD
    manifestations: List[str]  # Format: "mdr#code#display"
    substances: List[str]  # Format: "system#code#display"
    severity: str  # mild, moderate, severe
    causality: List[str]  # Causality codes
    description: str  # Detailed description
```

## 📊 데이터 형식

### 축약 형식 규칙

#### Manifestation
```
"mdr#10002218#아나필락시스"
```
- `mdr`: 코드 시스템 (MedDRA)
- `10002218`: 코드
- `아나필락시스`: 표시명

#### Propensity Code (ATC)
```
"ATC#J01XA01#vancomycin"
```
- `ATC`: 코드 시스템 (ATC Classification)
- `J01XA01`: ATC 코드
- `vancomycin`: 약물명

#### Substance
```
"kdcode#A29502491#CEFACLOR CAP 250mg"
```
- `kdcode`: 코드 시스템 (한국 약품 코드)
- `A29502491`: 약품 코드
- `CEFACLOR CAP 250mg`: 약품명

## 🔄 데이터 처리 흐름

```mermaid
graph TD
    A[FHIR Bundle] --> B{리소스 타입}
    B --> C[Patient]
    B --> D[AllergyIntolerance]
    C --> E[환자 정보 추출]
    D --> F[알레르기 정보 추출]
    E --> G[데이터 통합]
    F --> G
    G --> H[JSON 출력]
    G --> I[Excel 출력]
```

## 📝 필드 설명

### Patient 필드

| 필드명 | 설명 | 예시 |
|--------|------|------|
| patient_id | 환자 고유 식별자 | "10295" |
| patient_name | 환자 이름 | "홍길동" |
| birth_date | 생년월일 | "1990-01-01" |
| gender | 성별 | "male", "female" |
| telecom_value | 연락처 | "010-1234-5678" |
| address_text | 주소 | "서울시 강남구..." |
| address_postal_code | 우편번호 | "12345" |
| managing_organization_reference | 관리 기관 | "Organization/9842" |

### AllergyIntolerance 필드

| 필드명 | 설명 | 예시 |
|--------|------|------|
| allergy_id | 알레르기 기록 ID | "10131" |
| category | 카테고리 | "medication" |
| recorded_date | 기록 날짜 | "2024-04-23" |
| identifier_system | 식별자 시스템 | "urn:oid:33100128" |
| identifier_value | 식별자 값 | "CBNUH_ADRS_20240423_021" |
| meta_last_updated | 최종 업데이트 | "2024-05-07T11:40:49.884+09:00" |
| meta_source | 메타 소스 | "#s3e7PUAax7Qvtqq9" |
| asserter_reference | 기록자 참조 | "PractitionerRole/10036" |

### Propensity 필드

| 필드명 | 설명 | 예시 |
|--------|------|------|
| clinical_status | 임상 상태 | "active" |
| manifestation | 증상 | ["mdr#10037660#발열"] |
| type | 알레르기 유형 | ["Allergy to drug (finding)"] |
| severity | 중증도 | ["severe"] |
| confirmation | 확인 방법 | ["Confirmed by iv challenge"] |
| causality | 인과관계 | ["Certain"] |
| propensity_code | 위험 코드 | 상세 구조 참조 |
| recommendation | 권고사항 | "세파클러 과민반응..." |

### Reaction 필드

| 필드명 | 설명 | 예시 |
|--------|------|------|
| reaction_number | 반응 번호 | 1 |
| onset | 발생일 | "2023-03-10" |
| manifestations | 증상 목록 | ["mdr#10002218#아나필락시스"] |
| substances | 원인 물질 | ["kdcode#A29502491#CEFACLOR"] |
| severity | 중증도 | "severe" |
| causality | 인과관계 | ["certain"] |
| description | 상세 설명 | "약물 복용 후..." |

## 🔧 데이터 정제 규칙

### URL 접두사 제거
- `http://terminology.hl7.org/CodeSystem/` → 제거
- `http://hl7.org/fhir/ValueSet/` → 제거
- `http://snomed.info/sct##` → 제거
- `https://hins.or.kr/fhir/` → 제거
- `https://biz.kpis.or.kr/CodeSystem` → 제거

### 필드 제거
- `clinicalStatus.coding.system`
- `identifier.type.coding.system`
- `identifier.type.coding.code`
- `address.extension.url`

## 📊 출력 형식

### JSON 출력
- 중첩 구조 유지
- UTF-8 인코딩
- 들여쓰기 2칸

### Excel 출력
- **total 시트**: 전체 데이터
- **Known Reaction Risk**: 금기 약물
- **Potentially Crossreactive**: 주의 약물
- **No Known Reaction Risk**: 사용 가능 약물
- **Reaction N Manifestations**: 반응별 증상
- **Reaction N Substances**: 반응별 약물

## 🚀 사용 예시

```python
from fhir_data_processor_v2 import FHIRDataProcessor

# 처리기 초기화
processor = FHIRDataProcessor(clean_data=True)

# 통합 파일 로드
processor.load_bundle("combined_data.json", "both")

# 또는 개별 파일 로드
processor.load_patient_bundle("patients.json")
processor.load_allergy_bundle("allergies.json")

# 데이터 통합
integrated_data = processor.integrate_data()

# 결과 저장
processor.save_to_json(integrated_data, "output.json")
processor.save_to_excel(integrated_data, "output.xlsx")
```

## 📝 버전 히스토리

- **v2.0** (2024-09-30)
  - 통합 파일 지원 추가
  - Patient 정보 필드 확장
  - Propensity 구조 개선
  - 축약 형식 적용
  - 모든 reaction 추출 지원

- **v1.0** (2024-09-22)
  - 초기 버전
  - 기본 FHIR 데이터 처리