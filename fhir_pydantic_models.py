"""
FHIR Patient 및 AllergyIntolerance 리소스를 위한 완전한 Pydantic 모델
HL7 FHIR R4 표준 준수
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, date
from enum import Enum


# ================== 공통 모델 ==================

class Coding(BaseModel):
    """FHIR Coding 데이터 타입"""
    system: Optional[str] = Field(None, description="코드 시스템 URI")
    code: Optional[str] = Field(None, description="코드 값")
    display: Optional[str] = Field(None, description="코드 표시명")
    version: Optional[str] = Field(None, description="코드 시스템 버전")
    userSelected: Optional[bool] = Field(None, description="사용자 선택 여부")


class CodeableConcept(BaseModel):
    """FHIR CodeableConcept 데이터 타입"""
    coding: Optional[List[Coding]] = Field(None, description="코딩 목록")
    text: Optional[str] = Field(None, description="텍스트 표현")


class Reference(BaseModel):
    """FHIR Reference 데이터 타입"""
    reference: Optional[str] = Field(None, description="참조 URL")
    type: Optional[str] = Field(None, description="참조 타입")
    identifier: Optional[Dict[str, Any]] = Field(None, description="식별자")
    display: Optional[str] = Field(None, description="표시 텍스트")


class Identifier(BaseModel):
    """FHIR Identifier 데이터 타입"""
    use: Optional[str] = Field(None, description="사용 목적")
    type: Optional[CodeableConcept] = Field(None, description="식별자 타입")
    system: Optional[str] = Field(None, description="식별자 시스템")
    value: Optional[str] = Field(None, description="식별자 값")
    period: Optional[Dict[str, Any]] = Field(None, description="유효 기간")
    assigner: Optional[Reference] = Field(None, description="할당 기관")


class Meta(BaseModel):
    """FHIR Meta 데이터"""
    versionId: Optional[str] = Field(None, description="버전 ID")
    lastUpdated: Optional[str] = Field(None, description="최종 업데이트 시각")
    source: Optional[str] = Field(None, description="소스")
    profile: Optional[List[str]] = Field(None, description="프로파일 URL 목록")
    security: Optional[List[Coding]] = Field(None, description="보안 레이블")
    tag: Optional[List[Coding]] = Field(None, description="태그")


class Annotation(BaseModel):
    """FHIR Annotation 데이터 타입"""
    authorReference: Optional[Reference] = Field(None, description="작성자 참조")
    authorString: Optional[str] = Field(None, description="작성자 문자열")
    time: Optional[str] = Field(None, description="작성 시간")
    text: str = Field(..., description="주석 텍스트")


# ================== Patient 리소스 모델 ==================

class ContactPoint(BaseModel):
    """연락처 정보"""
    system: Optional[str] = Field(None, description="연락 시스템 (phone, fax, email 등)")
    value: Optional[str] = Field(None, description="연락처 값")
    use: Optional[str] = Field(None, description="사용 목적 (home, work, temp 등)")
    rank: Optional[int] = Field(None, description="우선순위")
    period: Optional[Dict[str, Any]] = Field(None, description="유효 기간")


class HumanName(BaseModel):
    """사람 이름"""
    use: Optional[str] = Field(None, description="이름 사용 목적")
    text: Optional[str] = Field(None, description="전체 이름 텍스트")
    family: Optional[str] = Field(None, description="성")
    given: Optional[List[str]] = Field(None, description="이름 목록")
    prefix: Optional[List[str]] = Field(None, description="이름 접두사")
    suffix: Optional[List[str]] = Field(None, description="이름 접미사")
    period: Optional[Dict[str, Any]] = Field(None, description="유효 기간")


class AddressExtension(BaseModel):
    """주소 확장 정보"""
    url: str = Field(..., description="확장 URL")
    extension: Optional[List[Dict[str, Any]]] = Field(None, description="중첩된 확장")


class Address(BaseModel):
    """주소 정보"""
    use: Optional[str] = Field(None, description="주소 사용 목적")
    type: Optional[str] = Field(None, description="주소 타입")
    text: Optional[str] = Field(None, description="전체 주소 텍스트")
    line: Optional[List[str]] = Field(None, description="주소 라인")
    city: Optional[str] = Field(None, description="도시")
    district: Optional[str] = Field(None, description="구/군")
    state: Optional[str] = Field(None, description="시/도")
    postalCode: Optional[str] = Field(None, description="우편번호")
    country: Optional[str] = Field(None, description="국가")
    period: Optional[Dict[str, Any]] = Field(None, description="유효 기간")
    extension: Optional[List[AddressExtension]] = Field(None, description="주소 확장")


class Patient(BaseModel):
    """FHIR Patient 리소스"""
    resourceType: str = Field("Patient", description="리소스 타입")
    id: str = Field(..., description="리소스 ID")
    meta: Optional[Meta] = Field(None, description="메타데이터")
    implicitRules: Optional[str] = Field(None, description="암시적 규칙")
    language: Optional[str] = Field(None, description="언어")
    text: Optional[Dict[str, Any]] = Field(None, description="텍스트 요약")
    contained: Optional[List[Dict[str, Any]]] = Field(None, description="포함된 리소스")
    extension: Optional[List[Dict[str, Any]]] = Field(None, description="확장")
    modifierExtension: Optional[List[Dict[str, Any]]] = Field(None, description="수정자 확장")
    
    # Patient 특화 필드
    identifier: Optional[List[Identifier]] = Field(None, description="환자 식별자")
    active: Optional[bool] = Field(None, description="활성 상태")
    name: Optional[List[HumanName]] = Field(None, description="환자 이름")
    telecom: Optional[List[ContactPoint]] = Field(None, description="연락처")
    gender: Optional[str] = Field(None, description="성별")
    birthDate: Optional[str] = Field(None, description="생년월일")
    deceasedBoolean: Optional[bool] = Field(None, description="사망 여부")
    deceasedDateTime: Optional[str] = Field(None, description="사망 일시")
    address: Optional[List[Address]] = Field(None, description="주소")
    maritalStatus: Optional[CodeableConcept] = Field(None, description="결혼 상태")
    multipleBirthBoolean: Optional[bool] = Field(None, description="다태아 여부")
    multipleBirthInteger: Optional[int] = Field(None, description="다태아 순서")
    photo: Optional[List[Dict[str, Any]]] = Field(None, description="사진")
    contact: Optional[List[Dict[str, Any]]] = Field(None, description="연락처 정보")
    communication: Optional[List[Dict[str, Any]]] = Field(None, description="의사소통 정보")
    generalPractitioner: Optional[List[Reference]] = Field(None, description="주치의")
    managingOrganization: Optional[Reference] = Field(None, description="관리 기관")
    link: Optional[List[Dict[str, Any]]] = Field(None, description="연결된 환자 기록")


# ================== AllergyIntolerance 리소스 모델 ==================

class ClinicalStatusEnum(str, Enum):
    """임상 상태 열거형"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    RESOLVED = "resolved"


class VerificationStatusEnum(str, Enum):
    """검증 상태 열거형"""
    UNCONFIRMED = "unconfirmed"
    CONFIRMED = "confirmed"
    REFUTED = "refuted"
    ENTERED_IN_ERROR = "entered-in-error"


class TypeEnum(str, Enum):
    """알레르기/불내성 타입"""
    ALLERGY = "allergy"
    INTOLERANCE = "intolerance"


class CategoryEnum(str, Enum):
    """카테고리 열거형"""
    FOOD = "food"
    MEDICATION = "medication"
    ENVIRONMENT = "environment"
    BIOLOGIC = "biologic"


class CriticalityEnum(str, Enum):
    """심각도 열거형"""
    LOW = "low"
    HIGH = "high"
    UNABLE_TO_ASSESS = "unable-to-assess"


class SeverityEnum(str, Enum):
    """중증도 열거형"""
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"


class SubstanceExposureRiskExtension(BaseModel):
    """약물 노출 위험 확장"""
    url: str = Field("substance", description="확장 URL")
    valueCodeableConcept: Optional[CodeableConcept] = Field(None, description="약물 코드")


class ExposureRiskExtension(BaseModel):
    """노출 위험 확장"""
    url: str = Field("exposureRisk", description="확장 URL")
    valueCodeableConcept: Optional[CodeableConcept] = Field(None, description="위험 수준")


class AllergyIntoleranceExtension(BaseModel):
    """AllergyIntolerance 확장"""
    url: str = Field(..., description="확장 URL")
    extension: Optional[List[Union[SubstanceExposureRiskExtension, ExposureRiskExtension]]] = Field(
        None, description="중첩된 확장"
    )
    valueCode: Optional[str] = Field(None, description="코드 값")
    valueCodeableConcept: Optional[CodeableConcept] = Field(None, description="코드 개념")
    valueString: Optional[str] = Field(None, description="문자열 값")
    valueBoolean: Optional[bool] = Field(None, description="불린 값")
    valueInteger: Optional[int] = Field(None, description="정수 값")
    valueRange: Optional[Dict[str, Any]] = Field(None, description="범위 값")
    valueReference: Optional[Reference] = Field(None, description="참조 값")


class ReactionManifestation(BaseModel):
    """반응 증상"""
    coding: Optional[List[Coding]] = Field(None, description="증상 코딩")
    text: Optional[str] = Field(None, description="증상 텍스트")


class AllergyIntoleranceReaction(BaseModel):
    """알레르기/불내성 반응"""
    substance: Optional[CodeableConcept] = Field(None, description="원인 물질")
    manifestation: List[CodeableConcept] = Field(..., description="증상")
    description: Optional[str] = Field(None, description="반응 설명")
    onset: Optional[str] = Field(None, description="발생 시각")
    severity: Optional[SeverityEnum] = Field(None, description="중증도")
    exposureRoute: Optional[CodeableConcept] = Field(None, description="노출 경로")
    note: Optional[List[Annotation]] = Field(None, description="주석")
    extension: Optional[List[AllergyIntoleranceExtension]] = Field(None, description="반응 확장")


class AllergyIntolerance(BaseModel):
    """FHIR AllergyIntolerance 리소스"""
    resourceType: str = Field("AllergyIntolerance", description="리소스 타입")
    id: str = Field(..., description="리소스 ID")
    meta: Optional[Meta] = Field(None, description="메타데이터")
    implicitRules: Optional[str] = Field(None, description="암시적 규칙")
    language: Optional[str] = Field(None, description="언어")
    text: Optional[Dict[str, Any]] = Field(None, description="텍스트 요약")
    contained: Optional[List[Dict[str, Any]]] = Field(None, description="포함된 리소스")
    extension: Optional[List[AllergyIntoleranceExtension]] = Field(None, description="확장")
    modifierExtension: Optional[List[Dict[str, Any]]] = Field(None, description="수정자 확장")
    
    # AllergyIntolerance 특화 필드
    identifier: Optional[List[Identifier]] = Field(None, description="식별자")
    clinicalStatus: Optional[CodeableConcept] = Field(None, description="임상 상태")
    verificationStatus: Optional[CodeableConcept] = Field(None, description="검증 상태")
    type: Optional[str] = Field(None, description="타입 (allergy/intolerance)")
    category: Optional[List[CategoryEnum]] = Field(None, description="카테고리")
    criticality: Optional[CriticalityEnum] = Field(None, description="심각도")
    code: Optional[CodeableConcept] = Field(None, description="알레르기/불내성 코드")
    patient: Reference = Field(..., description="환자 참조")
    encounter: Optional[Reference] = Field(None, description="진료 참조")
    onsetDateTime: Optional[str] = Field(None, description="발생 일시")
    onsetAge: Optional[Dict[str, Any]] = Field(None, description="발생 연령")
    onsetPeriod: Optional[Dict[str, Any]] = Field(None, description="발생 기간")
    onsetRange: Optional[Dict[str, Any]] = Field(None, description="발생 범위")
    onsetString: Optional[str] = Field(None, description="발생 문자열")
    recordedDate: Optional[str] = Field(None, description="기록 일자")
    recorder: Optional[Reference] = Field(None, description="기록자")
    asserter: Optional[Reference] = Field(None, description="주장자")
    lastOccurrence: Optional[str] = Field(None, description="마지막 발생")
    note: Optional[List[Annotation]] = Field(None, description="주석")
    reaction: Optional[List[AllergyIntoleranceReaction]] = Field(None, description="반응 목록")


# ================== 통합 모델 ==================

class IntegratedPatientAllergy(BaseModel):
    """환자와 알레르기 정보를 통합한 모델"""
    patient: Patient = Field(..., description="환자 정보")
    allergies: List[AllergyIntolerance] = Field(default_factory=list, description="알레르기 목록")
    integration_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="통합 메타데이터 (매칭 정보, 버전 등)"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "patient": {
                    "resourceType": "Patient",
                    "id": "10295",
                    "name": [{"text": "홍길동"}],
                    "gender": "male",
                    "birthDate": "1990-01-01"
                },
                "allergies": [
                    {
                        "resourceType": "AllergyIntolerance",
                        "id": "10037",
                        "patient": {"reference": "Patient/10295"},
                        "category": ["medication"],
                        "criticality": "high"
                    }
                ],
                "integration_metadata": {
                    "matched_by": "resource.id",
                    "integration_date": "2025-01-21",
                    "version": "1.0"
                }
            }
        }
    )


# ================== 추출 결과 모델 ==================

class ExtractedAllergyData(BaseModel):
    """기존 추출 데이터와 호환되는 모델"""
    # 기본 정보
    resource_id: str = Field(..., alias="resource.id")
    resource_meta_lastUpdated: Optional[str] = Field(None, alias="resource.meta.lastUpdated")
    resource_meta_source: Optional[str] = Field(None, alias="resource.meta.source")
    resource_identifier_system: Optional[str] = Field(None, alias="resource.identifier.system")
    resource_identifier_value: Optional[str] = Field(None, alias="resource.identifier.value")
    
    # 임상 상태
    resource_clinicalStatus_coding_system: Optional[str] = Field(None, alias="resource.clinicalStatus.coding.system")
    resource_clinicalStatus_coding_code: Optional[str] = Field(None, alias="resource.clinicalStatus.coding.code")
    
    # 기본 속성
    resource_category: Optional[List[str]] = Field(None, alias="resource.category")
    resource_criticality: Optional[str] = Field(None, alias="resource.criticality")
    resource_patient_reference: Optional[str] = Field(None, alias="resource.patient.reference")
    resource_onsetDateTime: Optional[str] = Field(None, alias="resource.onsetDateTime")
    resource_recordedDate: Optional[str] = Field(None, alias="resource.recordedDate")
    resource_asserter_reference: Optional[str] = Field(None, alias="resource.asserter.reference")
    resource_note_text: Optional[str] = Field(None, alias="resource.note.text")
    
    # 위험 코드 (Extension)
    resource_extension_risk_codes_known_reaction_risk: Optional[List[str]] = Field(
        None, alias="resource.extension.risk_codes.known-reaction-risk"
    )
    resource_extension_risk_codes_potentially_crossreactive_risk: Optional[List[str]] = Field(
        None, alias="resource.extension.risk_codes.potentially-crossreactive-risk"
    )
    resource_extension_risk_codes_no_known_reaction_risk: Optional[List[str]] = Field(
        None, alias="resource.extension.risk_codes.no-known-reaction-risk"
    )
    
    # 추가 Extension 필드
    resource_extension_manifestations: Optional[List[str]] = Field(None, alias="resource.extension.manifestations")
    resource_extension_causality_assessments: Optional[List[str]] = Field(None, alias="resource.extension.causality_assessments")
    resource_extension_allergy_types: Optional[List[str]] = Field(None, alias="resource.extension.allergy_types")
    resource_extension_allergy_severities: Optional[List[str]] = Field(None, alias="resource.extension.allergy_severities")
    resource_extension_allergy_confirmations: Optional[List[str]] = Field(None, alias="resource.extension.allergy_confirmations")
    
    # 반응 정보 (최대 3개까지)
    resource_reaction_1_allergy_reaction_causality: Optional[List[str]] = Field(None, alias="resource.reaction_1.allergy-reaction-causality")
    resource_reaction_1_substance_info: Optional[List[str]] = Field(None, alias="resource.reaction_1.substance_info")
    resource_reaction_1_manifestation: Optional[List[str]] = Field(None, alias="resource.reaction_1.manifestation")
    resource_reaction_1_description: Optional[str] = Field(None, alias="resource.reaction_1.description")
    resource_reaction_1_onset: Optional[str] = Field(None, alias="resource.reaction_1.onset")
    resource_reaction_1_severity: Optional[str] = Field(None, alias="resource.reaction_1.severity")
    
    resource_reaction_2_allergy_reaction_causality: Optional[List[str]] = Field(None, alias="resource.reaction_2.allergy-reaction-causality")
    resource_reaction_2_substance_info: Optional[List[str]] = Field(None, alias="resource.reaction_2.substance_info")
    resource_reaction_2_manifestation: Optional[List[str]] = Field(None, alias="resource.reaction_2.manifestation")
    resource_reaction_2_description: Optional[str] = Field(None, alias="resource.reaction_2.description")
    resource_reaction_2_onset: Optional[str] = Field(None, alias="resource.reaction_2.onset")
    resource_reaction_2_severity: Optional[str] = Field(None, alias="resource.reaction_2.severity")
    
    resource_reaction_3_allergy_reaction_causality: Optional[List[str]] = Field(None, alias="resource.reaction_3.allergy-reaction-causality")
    resource_reaction_3_substance_info: Optional[List[str]] = Field(None, alias="resource.reaction_3.substance_info")
    resource_reaction_3_manifestation: Optional[List[str]] = Field(None, alias="resource.reaction_3.manifestation")
    resource_reaction_3_description: Optional[str] = Field(None, alias="resource.reaction_3.description")
    resource_reaction_3_onset: Optional[str] = Field(None, alias="resource.reaction_3.onset")
    resource_reaction_3_severity: Optional[str] = Field(None, alias="resource.reaction_3.severity")
    
    model_config = ConfigDict(
        populate_by_name=True,
        str_strip_whitespace=True
    )


class ExtractedPatientData(BaseModel):
    """Patient 리소스 추출 데이터 모델"""
    # 기본 정보
    resource_id: str = Field(..., alias="resource.id")
    resource_meta_versionId: Optional[str] = Field(None, alias="resource.meta.versionId")
    resource_meta_lastUpdated: Optional[str] = Field(None, alias="resource.meta.lastUpdated")
    resource_meta_source: Optional[str] = Field(None, alias="resource.meta.source")
    
    # 식별자
    resource_identifier_type_coding_system: Optional[str] = Field(None, alias="resource.identifier.type.coding.system")
    resource_identifier_type_coding_code: Optional[str] = Field(None, alias="resource.identifier.type.coding.code")
    resource_identifier_system: Optional[str] = Field(None, alias="resource.identifier.system")
    resource_identifier_value: Optional[str] = Field(None, alias="resource.identifier.value")
    
    # 개인 정보
    resource_name_text: Optional[str] = Field(None, alias="resource.name.text")
    resource_telecom_system: Optional[str] = Field(None, alias="resource.telecom.system")
    resource_telecom_value: Optional[str] = Field(None, alias="resource.telecom.value")
    resource_gender: Optional[str] = Field(None, alias="resource.gender")
    resource_birthDate: Optional[str] = Field(None, alias="resource.birthDate")
    
    # 주소
    resource_address_text: Optional[str] = Field(None, alias="resource.address.text")
    resource_address_postalCode: Optional[str] = Field(None, alias="resource.address.postalCode")
    resource_address_extension_url: Optional[str] = Field(None, alias="resource.address.extension.url")
    
    # 관리 기관
    resource_managingOrganization_reference: Optional[str] = Field(None, alias="resource.managingOrganization.reference")
    
    model_config = ConfigDict(
        populate_by_name=True,
        str_strip_whitespace=True
    )


# ================== 버전 관리 모델 ==================

class ResourceVersion(BaseModel):
    """리소스 버전 정보"""
    resource_id: str = Field(..., description="리소스 ID")
    resource_type: str = Field(..., description="리소스 타입")
    version_id: str = Field(..., description="버전 ID")
    last_updated: str = Field(..., description="최종 업데이트 시각")
    source: Optional[str] = Field(None, description="소스")
    is_current: bool = Field(True, description="현재 버전 여부")
    changes: Optional[Dict[str, Any]] = Field(None, description="변경 사항")


class VersionHistory(BaseModel):
    """버전 히스토리"""
    resource_id: str = Field(..., description="리소스 ID")
    resource_type: str = Field(..., description="리소스 타입")
    versions: List[ResourceVersion] = Field(default_factory=list, description="버전 목록")
    total_versions: int = Field(default=0, description="총 버전 수")
    current_version: Optional[ResourceVersion] = Field(None, description="현재 버전")


# ================== 오류 모델 ==================

class ErrorLog(BaseModel):
    """오류 로그"""
    timestamp: datetime = Field(default_factory=datetime.now, description="오류 발생 시각")
    error_type: str = Field(..., description="오류 타입")
    error_message: str = Field(..., description="오류 메시지")
    resource_type: Optional[str] = Field(None, description="리소스 타입")
    resource_id: Optional[str] = Field(None, description="리소스 ID")
    field_path: Optional[str] = Field(None, description="오류 발생 필드 경로")
    original_value: Optional[Any] = Field(None, description="원본 값")
    expected_type: Optional[str] = Field(None, description="예상 타입")
    stack_trace: Optional[str] = Field(None, description="스택 트레이스")


class ErrorReport(BaseModel):
    """오류 보고서"""
    total_errors: int = Field(..., description="총 오류 수")
    errors_by_type: Dict[str, int] = Field(..., description="타입별 오류 수")
    errors_by_resource: Dict[str, int] = Field(..., description="리소스별 오류 수")
    error_logs: List[ErrorLog] = Field(..., description="오류 로그 목록")
    processing_summary: Dict[str, Any] = Field(..., description="처리 요약")


# ================== 통계 모델 ==================

class FieldStatistics(BaseModel):
    """필드 통계"""
    field_path: str = Field(..., description="필드 경로")
    occurrence_count: int = Field(..., description="출현 횟수")
    occurrence_rate: float = Field(..., description="출현 비율")
    data_types: List[str] = Field(..., description="데이터 타입 목록")
    is_array: bool = Field(False, description="배열 여부")
    is_required: bool = Field(False, description="필수 여부")
    sample_values: List[Any] = Field(..., description="샘플 값")


class ResourceStatistics(BaseModel):
    """리소스 통계"""
    resource_type: str = Field(..., description="리소스 타입")
    total_count: int = Field(..., description="총 개수")
    field_statistics: List[FieldStatistics] = Field(..., description="필드 통계")
    total_unique_fields: int = Field(..., description="고유 필드 수")
    extraction_rate: float = Field(..., description="추출 비율")
