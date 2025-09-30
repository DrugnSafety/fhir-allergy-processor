"""
FHIR 데이터 처리 통합 시스템 (수정된 JSON 구조)
Patient 및 AllergyIntolerance 데이터 추출, 정제, 통합, 출력 기능 제공
"""

import json
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union
from datetime import datetime
from collections import defaultdict
import logging
from xlsxwriter import Workbook
import argparse
import re
from copy import deepcopy

# Pydantic 모델 임포트
from fhir_pydantic_models import (
    Patient, AllergyIntolerance, IntegratedPatientAllergy,
    ExtractedPatientData, ExtractedAllergyData,
    VersionHistory, ResourceVersion, ErrorLog, ErrorReport
)

# 오류 처리 임포트
from error_handler import error_handler, ErrorContext, ErrorLevel, ErrorCategory

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FHIRDataProcessor:
    """FHIR 데이터 처리 통합 클래스 (수정된 JSON 구조)"""
    
    def __init__(self, clean_data: bool = True):
        self.clean_data = clean_data
        self.patients: Dict[str, Patient] = {}
        self.allergies: Dict[str, List[AllergyIntolerance]] = defaultdict(list)
        self.version_history: Dict[str, VersionHistory] = {}
        self.errors: List[ErrorReport] = []
        self.processing_stats = {
            'patients_processed': 0,
            'allergies_processed': 0,
            'integrated_records': 0,
            'urls_cleaned': 0,
            'fields_cleaned': 0
        }
        
        # 데이터 정제 규칙
        self.cleaning_rules = {
            'remove_fields': [
                'resource.address.extension.url',
                'resource.clinicalStatus.coding.system',
                'resource.identifier.type.coding.system',
                'resource.identifier.type.coding.code'
            ],
            'url_prefixes': {
                'resource.extension.manifestations': ['http://terminology.hl7.org/CodeSystem/'],
                'resource.extension.causality_assessments': ['http://hl7.org/fhir/ValueSet/adverse-event-causality-assess##'],
                'resource.extension.allergy_types': ['http://snomed.info/sct##'],
                'resource.extension.allergy_confirmations': ['https://hins.or.kr/fhir/Allergy-MyHealthWay/ValueSet/allergy-confirmation##'],
                'resource.reaction_1.substance_info': ['https://biz.kpis.or.kr/CodeSystem'],
                'resource.reaction_1.manifestation': ['http://terminology.hl7.org/CodeSystem/']
            }
        }

    def clean_url_prefix(self, value: Union[str, List[str]], prefixes: List[str]) -> Union[str, List[str]]:
        """URL 접두사 제거"""
        if value is None or value == '':
            return value
            
        def clean_single_value(val: str) -> str:
            if not isinstance(val, str):
                return val
            
            cleaned = val
            for prefix in prefixes:
                if cleaned.startswith(prefix):
                    cleaned = cleaned[len(prefix):]
                    self.processing_stats['urls_cleaned'] += 1
                    break
            
            # ## 구분자로 분리된 경우 처리
            if '##' in cleaned:
                parts = cleaned.split('##')
                if len(parts) >= 2:
                    cleaned = '##'.join(parts[1:])  # 첫 번째 부분(URL) 제거
            
            return cleaned
        
        if isinstance(value, list):
            return [clean_single_value(v) for v in value]
        else:
            return clean_single_value(value)

    def clean_data_fields(self, data: Dict) -> Dict:
        """데이터 필드 정제"""
        if not self.clean_data:
            return data
        
        cleaned_data = deepcopy(data)
        
        # 불필요한 필드 제거
        for field_path in self.cleaning_rules['remove_fields']:
            self._remove_field(cleaned_data, field_path)
        
        # URL 접두사 제거
        for field_path, prefixes in self.cleaning_rules['url_prefixes'].items():
            self._clean_field_urls(cleaned_data, field_path, prefixes)
        
        return cleaned_data

    def _remove_field(self, data: Dict, field_path: str):
        """특정 필드 제거"""
        try:
            parts = field_path.split('.')
            current = data
            for part in parts[:-1]:
                if part in current and isinstance(current[part], dict):
                    current = current[part]
                else:
                    return
            
            if parts[-1] in current:
                del current[parts[-1]]
                self.processing_stats['fields_cleaned'] += 1
        except Exception as e:
            logger.warning(f"필드 제거 중 오류: {field_path} - {e}")

    def _clean_field_urls(self, data: Dict, field_path: str, prefixes: List[str]):
        """특정 필드의 URL 접두사 제거"""
        try:
            parts = field_path.split('.')
            current = data
            
            for part in parts[:-1]:
                if part in current and isinstance(current[part], dict):
                    current = current[part]
                else:
                    return
            
            if parts[-1] in current:
                current[parts[-1]] = self.clean_url_prefix(current[parts[-1]], prefixes)
        except Exception as e:
            logger.warning(f"URL 정제 중 오류: {field_path} - {e}")

    def load_bundle(self, file_path: str, resource_type: str = "both"):
        """통합 번들 로드 (Patient, AllergyIntolerance 또는 둘 다)
        
        Args:
            file_path: 번들 파일 경로
            resource_type: "patient", "allergy", "both" 중 하나
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                bundle_data = json.load(f)
            
            patient_count = 0
            allergy_count = 0
            
            if 'entry' in bundle_data:
                for entry in bundle_data['entry']:
                    if 'resource' in entry:
                        resource = entry['resource']
                        res_type = resource.get('resourceType')
                        
                        # Patient 처리
                        if res_type == 'Patient' and resource_type in ['patient', 'both']:
                            resource_data = resource
                            
                            # 데이터 정제
                            if self.clean_data:
                                resource_data = self.clean_data_fields(resource_data)
                            
                            # Pydantic 모델로 변환
                            patient = Patient(**resource_data)
                            self.patients[patient.id] = patient
                            self.processing_stats['patients_processed'] += 1
                            patient_count += 1
                            
                            # 버전 히스토리 추가
                            self._add_version_history(patient, 'Patient')
                        
                        # AllergyIntolerance 처리
                        elif res_type == 'AllergyIntolerance' and resource_type in ['allergy', 'both']:
                            resource_data = resource
                            
                            # 데이터 정제
                            if self.clean_data:
                                resource_data = self.clean_data_fields(resource_data)
                            
                            # Pydantic 모델로 변환
                            allergy = AllergyIntolerance(**resource_data)
                            
                            # 환자 참조 추출
                            patient_ref = None
                            if hasattr(allergy, 'patient') and allergy.patient:
                                if hasattr(allergy.patient, 'reference') and allergy.patient.reference:
                                    patient_ref = allergy.patient.reference
                            
                            if patient_ref:
                                self.allergies[patient_ref].append(allergy)
                                self.processing_stats['allergies_processed'] += 1
                                allergy_count += 1
                                
                                # 버전 히스토리 추가
                                self._add_version_history(allergy, 'AllergyIntolerance')
            
            logger.info(f"번들 로드 완료: Patient {patient_count}개, AllergyIntolerance {allergy_count}개")
            
        except Exception as e:
            error_msg = f"번들 로드 실패: {e}"
            logger.error(error_msg)
            self.errors.append(ErrorReport(
                timestamp=datetime.now(),
                error_type="LOAD_ERROR",
                message=error_msg,
                resource_id=file_path,
                context=ErrorContext.FILE_LOADING
            ))
    
    def load_patient_bundle(self, file_path: str):
        """Patient 번들 로드 (하위 호환성)"""
        self.load_bundle(file_path, "patient")

    def load_allergy_bundle(self, file_path: str):
        """AllergyIntolerance 번들 로드 (하위 호환성)"""
        self.load_bundle(file_path, "allergy")

    def _add_version_history(self, resource: Union[Patient, AllergyIntolerance], resource_type: str):
        """버전 히스토리 추가"""
        try:
            resource_id = resource.id
            version_id = resource.meta.versionId if hasattr(resource, 'meta') and resource.meta else "1"
            last_updated = resource.meta.lastUpdated if hasattr(resource, 'meta') and resource.meta else datetime.now()
            
            if resource_id not in self.version_history:
                self.version_history[resource_id] = VersionHistory(
                    resource_id=resource_id,
                    resource_type=resource_type,
                    versions=[]
                )
            
            version = ResourceVersion(
                resource_id=resource_id,
                resource_type=resource_type,
                version_id=version_id,
                last_updated=last_updated,
                current_version=resource.model_dump()
            )
            
            self.version_history[resource_id].versions.append(version)
            
        except Exception as e:
            logger.warning(f"버전 히스토리 추가 실패: {e}")

    def _extract_risk_codes(self, extensions: List[Dict]) -> Dict:
        """위험 코드 추출 (substanceExposureRisk extension에서)"""
        risk_codes = {
            'known_reaction_risk': [],
            'potentially_crossreactive_risk': [],
            'no_known_reaction_risk': []
        }
        
        for ext in extensions:
            # substanceExposureRisk extension 찾기
            if 'url' in ext and 'substanceExposureRisk' in ext['url']:
                if 'extension' in ext:
                    substances = []
                    exposure_risk = ''
                    
                    # extension 내부의 substance와 exposureRisk 추출
                    for sub_ext in ext['extension']:
                        if sub_ext.get('url') == 'substance':
                            if 'valueCodeableConcept' in sub_ext:
                                if 'coding' in sub_ext['valueCodeableConcept']:
                                    for coding in sub_ext['valueCodeableConcept']['coding']:
                                        # ATC#code#display 형식으로 저장
                                        system = coding.get('system', '')
                                        atc = 'ATC' if 'atc' in system.lower() else system.split('/')[-1] if '/' in system else system
                                        code = coding.get('code', '')
                                        display = coding.get('display', '')
                                        substance_str = f"{atc}#{code}#{display}"
                                        substances.append(substance_str)
                        elif sub_ext.get('url') == 'exposureRisk':
                            if 'valueCodeableConcept' in sub_ext:
                                if 'coding' in sub_ext['valueCodeableConcept']:
                                    for coding in sub_ext['valueCodeableConcept']['coding']:
                                        if 'code' in coding:
                                            exposure_risk = coding['code']
                    
                    # exposure risk 유형에 따라 분류
                    if exposure_risk == 'known-reaction-risk':
                        risk_codes['known_reaction_risk'].extend(substances)
                    elif exposure_risk == 'potentially-crossreactive-risk':
                        risk_codes['potentially_crossreactive_risk'].extend(substances)
                    elif exposure_risk == 'no-known-reaction-risk':
                        risk_codes['no_known_reaction_risk'].extend(substances)
        
        return risk_codes

    def _extract_manifestations(self, extensions: List[Dict]) -> List:
        """표현 추출 (allergy-manifestation extension에서)"""
        manifestations = []
        
        for ext in extensions:
            if 'url' in ext and 'allergy-manifestation' in ext['url']:
                if 'valueCodeableConcept' in ext:
                    if 'coding' in ext['valueCodeableConcept']:
                        for coding in ext['valueCodeableConcept']['coding']:
                            # system에서 마지막 mdr 값 추출
                            system = coding.get('system', '')
                            mdr_code = ''
                            if 'mdr' in system.lower():
                                # URL에서 마지막 부분 추출
                                parts = system.split('/')
                                if parts:
                                    mdr_code = parts[-1]
                            
                            # 축약 형태로 저장
                            manifestation_str = f"{mdr_code}#{coding.get('code', '')}#{coding.get('display', '')}"
                            manifestations.append(manifestation_str)
        
        return manifestations

    def _extract_additional_extensions(self, extensions: List[Dict]) -> Dict:
        """추가 확장 정보 추출 (수정: display만 추출)"""
        result = {
            'causality': [],  # 이름 변경
            'type': [],  # 이름 변경
            'severity': [],  # 이름 변경
            'confirmation': []  # 이름 변경
        }
        
        for ext in extensions:
            if 'url' in ext and 'valueCodeableConcept' in ext:
                url = ext['url']
                vcc = ext.get('valueCodeableConcept')
                if not vcc:
                    continue
                if 'allergy-causality-assessment' in url:
                    if 'coding' in vcc:
                        for coding in vcc['coding']:
                            display = coding.get('display', '')
                            if display:
                                result['causality'].append(display)
                elif 'allergy-type' in url:
                    if 'coding' in vcc:
                        for coding in vcc['coding']:
                            display = coding.get('display', '')
                            if display:
                                result['type'].append(display)
                elif 'allergy-severity' in url:
                    if 'coding' in vcc:
                        for coding in vcc['coding']:
                            # code 값도 포함하여 추출
                            code = coding.get('code', '')
                            display = coding.get('display', '')
                            if code or display:
                                result['severity'].append(display if display else code)
                elif 'allergy-confirmation' in url:
                    if 'coding' in vcc:
                        for coding in vcc['coding']:
                            display = coding.get('display', '')
                            if display:
                                result['confirmation'].append(display)
        
        return result

    def integrate_data(self) -> List[Dict]:
        """Patient와 AllergyIntolerance 데이터 통합 (수정된 JSON 구조)"""
        integrated_data = []
        processed_patient_refs = set()
        
        # Patient 데이터가 있는 경우 처리
        for patient_id, patient in self.patients.items():
            patient_ref = f"Patient/{patient_id}"
            patient_allergies = self.allergies.get(patient_ref, [])
            processed_patient_refs.add(patient_ref)
            
            # 환자 기본 정보 추출 (추가된 필드들 포함)
            patient_name = ""
            birth_date = ""
            gender = ""
            telecom_value = ""
            address_text = ""
            address_postal_code = ""
            managing_organization_reference = ""
            
            if hasattr(patient, 'name') and patient.name:
                for name in patient.name:
                    if hasattr(name, 'text') and name.text:
                        patient_name = name.text
                        break
                    elif hasattr(name, 'family') and name.family:
                        patient_name = name.family
                        break
            
            if hasattr(patient, 'birthDate') and patient.birthDate:
                birth_date = str(patient.birthDate)
            
            if hasattr(patient, 'gender') and patient.gender:
                gender = patient.gender.value if hasattr(patient.gender, 'value') else str(patient.gender)
            
            if hasattr(patient, 'telecom') and patient.telecom:
                for telecom in patient.telecom:
                    if hasattr(telecom, 'value') and telecom.value:
                        telecom_value = telecom.value
                        break
            
            if hasattr(patient, 'address') and patient.address:
                for address in patient.address:
                    if hasattr(address, 'text') and address.text:
                        address_text = address.text
                    if hasattr(address, 'postalCode') and address.postalCode:
                        address_postal_code = address.postalCode
                    # 둘 다 찾았으면 종료
                    if address_text and address_postal_code:
                        break
            
            if hasattr(patient, 'managingOrganization') and patient.managingOrganization:
                if hasattr(patient.managingOrganization, 'reference') and patient.managingOrganization.reference:
                    managing_organization_reference = patient.managingOrganization.reference
            
            # 알레르기 정보가 있는 경우
            if patient_allergies:
                for allergy in patient_allergies:
                    allergy_info = self._extract_allergy_info(allergy)
                    
                    # 통합 데이터 생성 (allergy 정보를 root로 이동)
                    integrated_record = {
                        'patient_id': patient_id,
                        'patient_name': patient_name,
                        'birth_date': birth_date,
                        'gender': gender,
                        'telecom_value': telecom_value,
                        'address_text': address_text,
                        'address_postal_code': address_postal_code,
                        'managing_organization_reference': managing_organization_reference,
                        # allergy 정보를 root로 이동
                        'allergy_id': allergy_info['allergy_id'],
                        'category': allergy_info['category'],
                        'recorded_date': allergy_info['recorded_date'],
                        'identifier_system': allergy_info['identifier_system'],
                        'identifier_value': allergy_info['identifier_value'],
                        'meta_last_updated': allergy_info['meta_last_updated'],
                        'meta_source': allergy_info['meta_source'],
                        'asserter_reference': allergy_info['asserter_reference'],
                        'propensity': allergy_info['propensity'],
                        'reactions': allergy_info['reactions']
                    }
                    
                    integrated_data.append(integrated_record)
            else:
                # 알레르기 정보가 없는 경우
                integrated_record = {
                    'patient_id': patient_id,
                    'patient_name': patient_name,
                    'birth_date': birth_date,
                    'gender': gender,
                    'telecom_value': telecom_value,
                    'address_text': address_text,
                    'address_postal_code': address_postal_code,
                    'managing_organization_reference': managing_organization_reference,
                    'allergy_id': '',
                    'category': '',
                    'recorded_date': '',
                    'identifier_system': '',
                    'identifier_value': '',
                    'meta_last_updated': '',
                    'meta_source': '',
                    'asserter_reference': '',
                    'propensity': {},
                    'reactions': []
                }
                
                integrated_data.append(integrated_record)
            
            self.processing_stats['integrated_records'] += 1
        
        # Patient 데이터가 없지만 AllergyIntolerance 데이터가 있는 경우 처리
        for patient_ref, allergies in self.allergies.items():
            if patient_ref not in processed_patient_refs:
                # AllergyIntolerance에서 환자 ID 추출
                patient_id = patient_ref.replace('Patient/', '')
                
                # 알레르기 정보 추출
                for allergy in allergies:
                    allergy_info = self._extract_allergy_info(allergy)
                    
                    # 통합 데이터 생성 (Patient 정보는 빈 값으로)
                    integrated_record = {
                        'patient_id': patient_id,
                        'patient_name': '',
                        'birth_date': '',
                        'gender': '',
                        'telecom_value': '',
                        'address_text': '',
                        'address_postal_code': '',
                        'managing_organization_reference': '',
                        # allergy 정보를 root로 이동
                        'allergy_id': allergy_info['allergy_id'],
                        'category': allergy_info['category'],
                        'recorded_date': allergy_info['recorded_date'],
                        'identifier_system': allergy_info['identifier_system'],
                        'identifier_value': allergy_info['identifier_value'],
                        'meta_last_updated': allergy_info['meta_last_updated'],
                        'meta_source': allergy_info['meta_source'],
                        'asserter_reference': allergy_info['asserter_reference'],
                        'propensity': allergy_info['propensity'],
                        'reactions': allergy_info['reactions']
                    }
                    
                    integrated_data.append(integrated_record)
                    self.processing_stats['integrated_records'] += 1
        
        return integrated_data

    def _extract_allergy_info(self, allergy) -> Dict:
        """알레르기 정보 추출 (수정된 JSON 구조)"""
        allergy_info = {
            'allergy_id': allergy.id if hasattr(allergy, 'id') else '',
            'category': '',
            'recorded_date': '',
            'identifier_system': '',
            'identifier_value': '',
            'meta_last_updated': '',
            'meta_source': '',
            'asserter_reference': '',
            'propensity': {
                'clinical_status': '',
                'manifestation': [],
                'type': [],
                'severity': [],
                'confirmation': [],
                'causality': [],
                'propensity_code': {
                    'known_reaction_risk': [],
                    'potentially_crossreactive_risk': [],
                    'no_known_reaction_risk': []
                },
                'recommendation': ''
            },
            'reactions': []
        }
        
        # 기본 정보 추출
        if hasattr(allergy, 'clinicalStatus') and allergy.clinicalStatus:
            if hasattr(allergy.clinicalStatus, 'coding') and allergy.clinicalStatus.coding:
                allergy_info['propensity']['clinical_status'] = allergy.clinicalStatus.coding[0].code
        
        if hasattr(allergy, 'category') and allergy.category:
            allergy_info['category'] = ', '.join(allergy.category)
        
        if hasattr(allergy, 'recordedDate') and allergy.recordedDate:
            allergy_info['recorded_date'] = str(allergy.recordedDate)
        
        # Identifier 정보
        if hasattr(allergy, 'identifier') and allergy.identifier:
            for identifier in allergy.identifier:
                if hasattr(identifier, 'system') and identifier.system:
                    allergy_info['identifier_system'] = identifier.system
                if hasattr(identifier, 'value') and identifier.value:
                    allergy_info['identifier_value'] = identifier.value
                break
        
        # Meta 정보
        if hasattr(allergy, 'meta') and allergy.meta:
            if hasattr(allergy.meta, 'lastUpdated') and allergy.meta.lastUpdated:
                allergy_info['meta_last_updated'] = str(allergy.meta.lastUpdated)
            if hasattr(allergy.meta, 'source') and allergy.meta.source:
                allergy_info['meta_source'] = allergy.meta.source
        
        # Asserter 정보
        if hasattr(allergy, 'asserter') and allergy.asserter:
            if hasattr(allergy.asserter, 'reference') and allergy.asserter.reference:
                allergy_info['asserter_reference'] = allergy.asserter.reference
        
        # Note 정보 -> recommendation
        if hasattr(allergy, 'note') and allergy.note:
            note_texts = []
            for note in allergy.note:
                if hasattr(note, 'text') and note.text:
                    note_texts.append(note.text)
            allergy_info['propensity']['recommendation'] = ' '.join(note_texts)
        
        # Extension 정보 추출
        if hasattr(allergy, 'extension') and allergy.extension:
            # Pydantic 모델을 딕셔너리로 변환
            extension_dicts = []
            for ext in allergy.extension:
                if hasattr(ext, 'model_dump'):
                    extension_dicts.append(ext.model_dump())
                else:
                    extension_dicts.append(ext)
            
            # Risk codes -> propensity_code
            risk_codes = self._extract_risk_codes(extension_dicts)
            allergy_info['propensity']['propensity_code'] = risk_codes
            
            # Manifestations
            manifestations = self._extract_manifestations(extension_dicts)
            allergy_info['propensity']['manifestation'] = manifestations
            
            # Additional extensions (이름 변경됨)
            additional_extensions = self._extract_additional_extensions(extension_dicts)
            allergy_info['propensity']['type'] = additional_extensions['type']
            allergy_info['propensity']['severity'] = additional_extensions['severity']
            allergy_info['propensity']['confirmation'] = additional_extensions['confirmation']
            allergy_info['propensity']['causality'] = additional_extensions['causality']
            
            # severity가 extension에서 비어있는 경우 valueString 확인
            if not allergy_info['propensity']['severity']:
                for ext in extension_dicts:
                    if 'url' in ext and 'allergy-severity' in ext['url']:
                        if 'valueString' in ext:
                            allergy_info['propensity']['severity'].append(ext['valueString'])
                        elif 'valueCode' in ext:
                            allergy_info['propensity']['severity'].append(ext['valueCode'])
        
        # 반응 정보 추가 (모든 반응 추출)
        if hasattr(allergy, 'reaction') and allergy.reaction:
            for i, reaction in enumerate(allergy.reaction):
                reaction_info = {
                    'reaction_number': i + 1,
                    'onset': '',
                    'manifestations': [],
                    'substances': [],
                    'severity': '',
                    'causality': [],
                    'description': ''
                }
                
                # Onset 정보
                if hasattr(reaction, 'onset') and reaction.onset:
                    reaction_info['onset'] = str(reaction.onset)
                
                # Manifestation 정보
                if hasattr(reaction, 'manifestation') and reaction.manifestation:
                    for manifestation in reaction.manifestation:
                        if hasattr(manifestation, 'coding') and manifestation.coding:
                            for coding in manifestation.coding:
                                coding_dict = coding.model_dump() if hasattr(coding, 'model_dump') else coding
                                # system의 마지막 단어 추출
                                system = coding_dict.get('system', '')
                                system_last = system.split('/')[-1] if '/' in system else system
                                
                                manifestation_str = f"{system_last}#{coding_dict.get('code', '')}#{coding_dict.get('display', '')}"
                                reaction_info['manifestations'].append(manifestation_str)
                
                # Substance 정보
                if hasattr(reaction, 'substance') and reaction.substance:
                    if hasattr(reaction.substance, 'coding') and reaction.substance.coding:
                        for coding in reaction.substance.coding:
                            coding_dict = coding.model_dump() if hasattr(coding, 'model_dump') else coding
                            # system의 마지막 단어 추출
                            system = coding_dict.get('system', '')
                            system_last = system.split('/')[-1] if '/' in system else system
                            
                            substance_str = f"{system_last}#{coding_dict.get('code', '')}#{coding_dict.get('display', '')}"
                            reaction_info['substances'].append(substance_str)
                
                # Severity 정보
                if hasattr(reaction, 'severity') and reaction.severity:
                    reaction_info['severity'] = reaction.severity.value if hasattr(reaction.severity, 'value') else str(reaction.severity)
                
                # Causality 정보
                if hasattr(reaction, 'extension') and reaction.extension:
                    for ext in reaction.extension:
                        ext_dict = ext.model_dump() if hasattr(ext, 'model_dump') else ext
                        if 'valueCodeableConcept' in ext_dict and ext_dict['valueCodeableConcept']:
                            if 'coding' in ext_dict['valueCodeableConcept'] and ext_dict['valueCodeableConcept']['coding']:
                                for coding in ext_dict['valueCodeableConcept']['coding']:
                                    reaction_info['causality'].append(coding.get('code', ''))
                
                # Description 정보
                if hasattr(reaction, 'description') and reaction.description:
                    reaction_info['description'] = reaction.description
                
                allergy_info['reactions'].append(reaction_info)
        
        return allergy_info

    def save_to_json(self, data: List[Dict], file_path: str):
        """JSON 파일로 저장"""
        # output 폴더가 없으면 생성
        Path('output').mkdir(exist_ok=True)
        
        # file_path가 output/로 시작하지 않으면 추가
        if not file_path.startswith('output/'):
            file_path = f"output/{file_path}"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        logger.info(f"JSON 파일 저장 완료: {file_path}")
    
    def save_to_excel(self, data: List[Dict], file_path: str):
        """Excel 파일로 저장 (수정된 JSON 구조에 맞춰)"""
        # output 폴더가 없으면 생성
        Path('output').mkdir(exist_ok=True)
        
        # file_path가 output/로 시작하지 않으면 추가
        if not file_path.startswith('output/'):
            file_path = f"output/{file_path}"
        
        # 통합 데이터를 평면화
        flattened_data = []
        for record in data:
            flat_record = {
                # Patient 정보
                'patient_id': record.get('patient_id', ''),
                'patient_name': record.get('patient_name', ''),
                'birth_date': record.get('birth_date', ''),
                'gender': record.get('gender', ''),
                'telecom_value': record.get('telecom_value', ''),
                'address_text': record.get('address_text', ''),
                'address_postal_code': record.get('address_postal_code', ''),
                'managing_organization_reference': record.get('managing_organization_reference', ''),
                # Allergy 정보
                'allergy_id': record.get('allergy_id', ''),
                'category': record.get('category', ''),
                'recorded_date': record.get('recorded_date', ''),
                'identifier_system': record.get('identifier_system', ''),
                'identifier_value': record.get('identifier_value', ''),
                'meta_last_updated': record.get('meta_last_updated', ''),
                'meta_source': record.get('meta_source', ''),
                'asserter_reference': record.get('asserter_reference', ''),
            }
            
            # Propensity 정보 추가
            propensity = record.get('propensity', {})
            flat_record['clinical_status'] = propensity.get('clinical_status', '')
            flat_record['manifestation'] = propensity.get('manifestation', [])
            flat_record['type'] = propensity.get('type', [])
            flat_record['severity'] = propensity.get('severity', [])
            flat_record['confirmation'] = propensity.get('confirmation', [])
            flat_record['causality'] = propensity.get('causality', [])
            flat_record['known_reaction_risk'] = propensity.get('propensity_code', {}).get('known_reaction_risk', [])
            flat_record['potentially_crossreactive_risk'] = propensity.get('propensity_code', {}).get('potentially_crossreactive_risk', [])
            flat_record['no_known_reaction_risk'] = propensity.get('propensity_code', {}).get('no_known_reaction_risk', [])
            flat_record['recommendation'] = propensity.get('recommendation', '')
            
            # Reaction 정보 추가
            for i, reaction in enumerate(record.get('reactions', [])):
                reaction_num = reaction.get('reaction_number', i+1)
                flat_record[f'reaction_{reaction_num}_onset'] = reaction.get('onset', '')
                flat_record[f'reaction_{reaction_num}_manifestations'] = reaction.get('manifestations', [])
                flat_record[f'reaction_{reaction_num}_substances'] = reaction.get('substances', [])
                flat_record[f'reaction_{reaction_num}_severity'] = reaction.get('severity', '')
                flat_record[f'reaction_{reaction_num}_causality'] = reaction.get('causality', [])
                flat_record[f'reaction_{reaction_num}_description'] = reaction.get('description', '')
            
            flattened_data.append(flat_record)
        
        df = pd.DataFrame(flattened_data)
        
        with pd.ExcelWriter(file_path, engine='xlsxwriter') as writer:
            # 전체 데이터 시트
            df.to_excel(writer, sheet_name='total', index=False)
            
            # 확장 가능한 컬럼들 처리
            columns_to_explode = [
                'known_reaction_risk',
                'potentially_crossreactive_risk',
                'no_known_reaction_risk',
                'manifestation',
                'type',
                'severity',
                'confirmation',
                'causality'
            ]
            
            # reaction 관련 컬럼 동적 추가
            for col in df.columns:
                if 'reaction_' in col and ('manifestations' in col or 'substances' in col or 'causality' in col):
                    columns_to_explode.append(col)
            
            for column in columns_to_explode:
                if column in df.columns:
                    df[column] = df[column].apply(lambda x: x if isinstance(x, list) else [])
                    if df[column].apply(len).sum() > 0:  # 데이터가 있는 경우만 처리
                        exploded_df = df.explode(column)
                        
                        # 데이터 타입에 따라 처리
                        if column == 'manifestation':
                            # manifestation은 dict 형태
                            manifestation_df = pd.json_normalize(exploded_df[column].dropna())
                            if not manifestation_df.empty:
                                result_df = pd.concat([
                                    exploded_df.drop(columns=[column]).reset_index(drop=True),
                                    manifestation_df.reset_index(drop=True)
                                ], axis=1)
                                sheet_name = 'Manifestation'[:31]
                                result_df.to_excel(writer, sheet_name=sheet_name, index=False)
                        else:
                            # '#'로 분리된 데이터 처리
                            if not exploded_df[column].empty and exploded_df[column].notna().any():
                                # string 타입으로 변환하고 '#'로 분리
                                exploded_df[column] = exploded_df[column].astype(str)
                                split_columns = exploded_df[column].str.split('#', expand=True)
                                
                                if split_columns.shape[1] == 3:
                                    split_columns.columns = [f'{column}_system', f'{column}_code', f'{column}_display']
                                elif split_columns.shape[1] == 2:
                                    split_columns.columns = [f'{column}_code', f'{column}_display']
                                elif split_columns.shape[1] == 1:
                                    split_columns.columns = [f'{column}_value']
                                
                                # 다른 컬럼들과 결합
                                columns_to_keep = [col for col in df.columns if col not in columns_to_explode or col == column]
                                final_df = pd.concat([exploded_df[columns_to_keep].drop(columns=[column]), split_columns], axis=1)
                                
                                # 시트 이름 생성 (31자 제한)
                                short_sheet_name = column.replace('_', ' ').title()[:31]
                                final_df.to_excel(writer, sheet_name=short_sheet_name, index=False)
        
        logger.info(f"Excel 파일 저장 완료: {file_path}")

    def save_version_history(self, file_path: str):
        """버전 히스토리 저장"""
        # output 폴더가 없으면 생성
        Path('output').mkdir(exist_ok=True)
        
        # file_path가 output/로 시작하지 않으면 추가
        if not file_path.startswith('output/'):
            file_path = f"output/{file_path}"
        
        version_data = {}
        for resource_id, history in self.version_history.items():
            version_data[resource_id] = history.model_dump()
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(version_data, f, ensure_ascii=False, indent=2, default=str)
        logger.info(f"버전 히스토리 저장 완료: {file_path}")

    def save_error_log(self, file_path: str):
        """오류 로그 저장"""
        # result 폴더가 없으면 생성
        Path('result').mkdir(exist_ok=True)
        
        # file_path가 result/로 시작하지 않으면 추가
        if not file_path.startswith('result/'):
            file_path = f"result/{file_path}"
        
        error_data = {
            'total_errors': len(self.errors),
            'errors_by_type': {},
            'errors_by_resource': {},
            'errors': []
        }
        
        for error in self.errors:
            error_data['errors'].append(error.model_dump())
            
            # 오류 유형별 집계
            error_type = error.error_type
            if error_type not in error_data['errors_by_type']:
                error_data['errors_by_type'][error_type] = 0
            error_data['errors_by_type'][error_type] += 1
            
            # 리소스별 집계
            resource_id = error.resource_id
            if resource_id not in error_data['errors_by_resource']:
                error_data['errors_by_resource'][resource_id] = 0
            error_data['errors_by_resource'][resource_id] += 1
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(error_data, f, ensure_ascii=False, indent=2, default=str)
        logger.info(f"오류 로그 저장 완료: {file_path}")

    def save_execution_report(self, output_prefix: str, timestamp: str, 
                            patient_file: str, allergy_file: str, 
                            json_file: str, excel_file: str):
        """실행 결과 보고서 저장"""
        # result 폴더가 없으면 생성
        Path('result').mkdir(exist_ok=True)
        
        report_file = f"result/{output_prefix}_실행_결과_보고서_{timestamp}.md"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(f"# FHIR 데이터 처리 실행 결과 보고서\n\n")
            f.write(f"**작업 일시**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"**작업 파일 이름**: {output_prefix}\n\n")
            f.write(f"## 입력 파일\n")
            f.write(f"- **Patient 리소스 파일**: {patient_file}\n")
            f.write(f"- **AllergyIntolerance 리소스 파일**: {allergy_file}\n\n")
            f.write(f"## 출력 파일\n")
            f.write(f"- **데이터 출력 폴더**: `output/`\n")
            f.write(f"  - JSON 파일: `{json_file}`\n")
            f.write(f"  - Excel 파일: `{excel_file}`\n")
            f.write(f"- **보고서 폴더**: `result/`\n")
            f.write(f"  - 실행 보고서: `{output_prefix}_실행_결과_보고서_{timestamp}.md`\n")
            f.write(f"  - 오류 로그: `{output_prefix}_error_log_{timestamp}.json`\n\n")
            f.write(f"## 처리 통계\n")
            f.write(f"- 환자 수: {self.processing_stats['patients_processed']}\n")
            f.write(f"- 알레르기 수: {self.processing_stats['allergies_processed']}\n")
            f.write(f"- 통합 레코드 수: {self.processing_stats['integrated_records']}\n")
            f.write(f"- 오류 수: {len(self.errors)}\n")
            f.write(f"- URL 정제 수: {self.processing_stats['urls_cleaned']}\n")
            f.write(f"- 필드 정제 수: {self.processing_stats['fields_cleaned']}\n\n")
            f.write(f"## 데이터 구조 변경사항\n")
            f.write(f"- **Patient 정보 추가**: birth_date, gender, telecom_value, address_text, address_postal_code, managing_organization_reference\n")
            f.write(f"- **Allergy 정보 재구성**: allergy_id, category, recorded_date, identifier_system, identifier_value, meta_last_updated, meta_source, asserter_reference를 root로 이동\n")
            f.write(f"- **Propensity 구조 변경**: manifestation, type, severity, confirmation, causality, propensity_code, recommendation으로 재구성\n")
            f.write(f"- **Reactions 구조 변경**: reaction_number, onset, manifestations, substances, severity, causality, description 순서로 재구성\n")
        
        logger.info(f"실행 보고서 저장 완료: {report_file}")

def main():
    """메인 실행 함수"""
    parser = argparse.ArgumentParser(description='FHIR 데이터 처리 통합 시스템')
    parser.add_argument('--patient', type=str, help='Patient 리소스 파일 경로')
    parser.add_argument('--allergy', type=str, help='AllergyIntolerance 리소스 파일 경로')
    parser.add_argument('--combined', type=str, help='Patient와 AllergyIntolerance가 모두 포함된 파일 경로')
    parser.add_argument('--no-clean', action='store_true', help='데이터 정제 비활성화')
    parser.add_argument('--output-prefix', type=str, default='processed', help='출력 파일 접두사')
    
    args = parser.parse_args()
    
    # 처리기 초기화
    processor = FHIRDataProcessor(clean_data=not args.no_clean)
    
    try:
        # 데이터 로드
        if args.combined:
            # 통합 파일 처리
            processor.load_bundle(args.combined, "both")
        else:
            # 개별 파일 처리
            if args.patient:
                processor.load_patient_bundle(args.patient)
            if args.allergy:
                processor.load_allergy_bundle(args.allergy)
        
        # 데이터 통합
        integrated_data = processor.integrate_data()
        
        # 결과 저장
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # JSON 저장
        json_file = f"{args.output_prefix}_integrated_data_{timestamp}.json"
        processor.save_to_json(integrated_data, json_file)
        
        # Excel 저장
        excel_file = f"{args.output_prefix}_integrated_data_{timestamp}.xlsx"
        processor.save_to_excel(integrated_data, excel_file)
        
        # 버전 히스토리 저장
        if processor.version_history:
            version_file = f"{args.output_prefix}_version_history_{timestamp}.json"
            processor.save_version_history(version_file)
        
        # 오류 로그 저장
        if processor.errors:
            error_file = f"{args.output_prefix}_error_log_{timestamp}.json"
            processor.save_error_log(error_file)
        
        # 실행 보고서 저장
        processor.save_execution_report(
            args.output_prefix,
            timestamp,
            args.patient if args.patient else '',
            args.allergy if args.allergy else '',
            json_file,
            excel_file
        )
        
        # 처리 통계 출력
        print(f"\n=== 처리 완료 ===")
        print(f"환자 수: {processor.processing_stats['patients_processed']}")
        print(f"알레르기 수: {processor.processing_stats['allergies_processed']}")
        print(f"통합 레코드 수: {processor.processing_stats['integrated_records']}")
        print(f"오류 수: {len(processor.errors)}")
        print(f"출력 파일: {json_file}, {excel_file}")
        
    except Exception as e:
        logger.error(f"처리 중 오류 발생: {e}")
        raise

if __name__ == "__main__":
    main()
