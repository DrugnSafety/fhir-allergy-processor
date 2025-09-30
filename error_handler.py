"""
FHIR 데이터 처리 오류 처리 및 로깅 시스템
"""

import logging
import traceback
from typing import Dict, List, Any, Optional, Union
from datetime import datetime
from pathlib import Path
import json
from enum import Enum
from dataclasses import dataclass, asdict


class ErrorLevel(str, Enum):
    """오류 레벨"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class ErrorCategory(str, Enum):
    """오류 카테고리"""
    VALIDATION = "validation"
    PARSING = "parsing"
    PROCESSING = "processing"
    INTEGRATION = "integration"
    IO = "io"
    SYSTEM = "system"


@dataclass
class ErrorContext:
    """오류 컨텍스트"""
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    field_name: Optional[str] = None
    operation: Optional[str] = None
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    additional_data: Optional[Dict[str, Any]] = None


@dataclass
class ProcessedError:
    """처리된 오류 정보"""
    error_id: str
    timestamp: datetime
    level: ErrorLevel
    category: ErrorCategory
    message: str
    exception_type: str
    exception_message: str
    traceback: str
    context: ErrorContext
    resolved: bool = False
    resolution_notes: Optional[str] = None


class FHIRErrorHandler:
    """FHIR 데이터 처리 오류 핸들러"""
    
    def __init__(self, log_file: str = "fhir_processing_errors.log"):
        self.errors: List[ProcessedError] = []
        self.error_counts: Dict[str, int] = {}
        self.log_file = log_file
        
        # 로깅 설정
        self._setup_logging()
    
    def _setup_logging(self):
        """로깅 설정"""
        # 루트 로거 설정
        logging.basicConfig(
            level=logging.DEBUG,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        
        # FHIR 처리기 전용 로거
        self.logger = logging.getLogger('fhir_processor')
        
        # 오류 전용 로거
        self.error_logger = logging.getLogger('fhir_errors')
        error_handler = logging.FileHandler('fhir_errors.log', encoding='utf-8')
        error_handler.setLevel(logging.ERROR)
        error_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s\n%(pathname)s:%(lineno)d'
        )
        error_handler.setFormatter(error_formatter)
        self.error_logger.addHandler(error_handler)
    
    def handle_error(
        self,
        exception: Exception,
        level: ErrorLevel = ErrorLevel.ERROR,
        category: ErrorCategory = ErrorCategory.PROCESSING,
        context: Optional[ErrorContext] = None,
        message: Optional[str] = None
    ) -> ProcessedError:
        """오류 처리 및 로깅"""
        
        # 오류 ID 생성
        error_id = f"ERR_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self.errors):04d}"
        
        # 컨텍스트 설정
        if context is None:
            context = ErrorContext()
        
        # 오류 메시지 생성
        if message is None:
            message = str(exception)
        
        # 처리된 오류 생성
        processed_error = ProcessedError(
            error_id=error_id,
            timestamp=datetime.now(),
            level=level,
            category=category,
            message=message,
            exception_type=type(exception).__name__,
            exception_message=str(exception),
            traceback=traceback.format_exc(),
            context=context
        )
        
        # 오류 저장
        self.errors.append(processed_error)
        
        # 오류 카운트 업데이트
        error_key = f"{category.value}_{level.value}"
        self.error_counts[error_key] = self.error_counts.get(error_key, 0) + 1
        
        # 로깅
        self._log_error(processed_error)
        
        return processed_error
    
    def _log_error(self, error: ProcessedError):
        """오류 로깅"""
        log_message = f"[{error.error_id}] {error.message}"
        
        if error.context.resource_type:
            log_message += f" (Resource: {error.context.resource_type}"
            if error.context.resource_id:
                log_message += f"/{error.context.resource_id}"
            log_message += ")"
        
        if error.context.field_name:
            log_message += f" (Field: {error.context.field_name})"
        
        # 레벨에 따른 로깅
        if error.level == ErrorLevel.DEBUG:
            self.logger.debug(log_message)
        elif error.level == ErrorLevel.INFO:
            self.logger.info(log_message)
        elif error.level == ErrorLevel.WARNING:
            self.logger.warning(log_message)
        elif error.level == ErrorLevel.ERROR:
            self.logger.error(log_message)
            self.error_logger.error(f"{log_message}\n{error.traceback}")
        elif error.level == ErrorLevel.CRITICAL:
            self.logger.critical(log_message)
            self.error_logger.critical(f"{log_message}\n{error.traceback}")
    
    def handle_validation_error(
        self,
        exception: Exception,
        resource_type: str,
        resource_id: str,
        field_name: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> ProcessedError:
        """검증 오류 처리"""
        context = ErrorContext(
            resource_type=resource_type,
            resource_id=resource_id,
            field_name=field_name,
            operation="validation",
            additional_data=additional_data
        )
        
        return self.handle_error(
            exception=exception,
            level=ErrorLevel.ERROR,
            category=ErrorCategory.VALIDATION,
            context=context,
            message=f"Validation failed for {resource_type} {resource_id}"
        )
    
    def handle_parsing_error(
        self,
        exception: Exception,
        file_path: str,
        line_number: Optional[int] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> ProcessedError:
        """파싱 오류 처리"""
        context = ErrorContext(
            file_path=file_path,
            line_number=line_number,
            operation="parsing",
            additional_data=additional_data
        )
        
        return self.handle_error(
            exception=exception,
            level=ErrorLevel.ERROR,
            category=ErrorCategory.PARSING,
            context=context,
            message=f"Parsing failed for file {file_path}"
        )
    
    def handle_processing_error(
        self,
        exception: Exception,
        operation: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> ProcessedError:
        """처리 오류 처리"""
        context = ErrorContext(
            resource_type=resource_type,
            resource_id=resource_id,
            operation=operation,
            additional_data=additional_data
        )
        
        return self.handle_error(
            exception=exception,
            level=ErrorLevel.ERROR,
            category=ErrorCategory.PROCESSING,
            context=context,
            message=f"Processing failed during {operation}"
        )
    
    def handle_integration_error(
        self,
        exception: Exception,
        patient_id: str,
        allergy_id: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> ProcessedError:
        """통합 오류 처리"""
        context = ErrorContext(
            resource_type="Integration",
            resource_id=f"Patient/{patient_id}",
            operation="integration",
            additional_data=additional_data
        )
        
        return self.handle_error(
            exception=exception,
            level=ErrorLevel.ERROR,
            category=ErrorCategory.INTEGRATION,
            context=context,
            message=f"Integration failed for Patient {patient_id}"
        )
    
    def handle_io_error(
        self,
        exception: Exception,
        file_path: str,
        operation: str = "file_operation",
        additional_data: Optional[Dict[str, Any]] = None
    ) -> ProcessedError:
        """IO 오류 처리"""
        context = ErrorContext(
            file_path=file_path,
            operation=operation,
            additional_data=additional_data
        )
        
        return self.handle_error(
            exception=exception,
            level=ErrorLevel.ERROR,
            category=ErrorCategory.IO,
            context=context,
            message=f"IO operation failed for {file_path}"
        )
    
    def get_error_summary(self) -> Dict[str, Any]:
        """오류 요약 반환"""
        total_errors = len(self.errors)
        
        # 레벨별 통계
        level_counts = {}
        for error in self.errors:
            level_counts[error.level.value] = level_counts.get(error.level.value, 0) + 1
        
        # 카테고리별 통계
        category_counts = {}
        for error in self.errors:
            category_counts[error.category.value.upper()] = category_counts.get(error.category.value.upper(), 0) + 1
        
        # 리소스 타입별 통계
        resource_type_counts = {}
        for error in self.errors:
            if error.context.resource_type:
                resource_type_counts[error.context.resource_type] = resource_type_counts.get(error.context.resource_type, 0) + 1
        
        return {
            "total_errors": total_errors,
            "level_distribution": level_counts,
            "category_distribution": category_counts,
            "resource_type_distribution": resource_type_counts,
            "error_counts": self.error_counts,
            "resolved_errors": sum(1 for error in self.errors if error.resolved),
            "unresolved_errors": sum(1 for error in self.errors if not error.resolved)
        }
    
    def get_errors_by_category(self, category: ErrorCategory) -> List[ProcessedError]:
        """카테고리별 오류 목록 반환"""
        return [error for error in self.errors if error.category == category]
    
    def get_errors_by_level(self, level: ErrorLevel) -> List[ProcessedError]:
        """레벨별 오류 목록 반환"""
        return [error for error in self.errors if error.level == level]
    
    def get_errors_by_resource(self, resource_type: str, resource_id: Optional[str] = None) -> List[ProcessedError]:
        """리소스별 오류 목록 반환"""
        errors = [error for error in self.errors if error.context.resource_type == resource_type]
        if resource_id:
            errors = [error for error in errors if error.context.resource_id == resource_id]
        return errors
    
    def resolve_error(self, error_id: str, resolution_notes: str) -> bool:
        """오류 해결 표시"""
        for error in self.errors:
            if error.error_id == error_id:
                error.resolved = True
                error.resolution_notes = resolution_notes
                return True
        return False
    
    def export_errors(self, file_path: str, format: str = "json") -> bool:
        """오류 내보내기"""
        try:
            if format.lower() == "json":
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump([asdict(error) for error in self.errors], f, ensure_ascii=False, indent=2, default=str)
            elif format.lower() == "csv":
                import csv
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    if self.errors:
                        writer = csv.DictWriter(f, fieldnames=asdict(self.errors[0]).keys())
                        writer.writeheader()
                        for error in self.errors:
                            writer.writerow(asdict(error))
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            self.logger.info(f"Errors exported to {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to export errors: {e}")
            return False
    
    def clear_errors(self):
        """오류 목록 초기화"""
        self.errors.clear()
        self.error_counts.clear()
        self.logger.info("Error list cleared")
    
    def get_recent_errors(self, hours: int = 24) -> List[ProcessedError]:
        """최근 N시간 내 오류 목록 반환"""
        cutoff_time = datetime.now().timestamp() - (hours * 3600)
        return [error for error in self.errors if error.timestamp.timestamp() > cutoff_time]


# 전역 오류 핸들러 인스턴스
error_handler = FHIRErrorHandler()


# 편의 함수들
def handle_validation_error(exception: Exception, resource_type: str, resource_id: str, **kwargs) -> ProcessedError:
    """검증 오류 처리 편의 함수"""
    return error_handler.handle_validation_error(exception, resource_type, resource_id, **kwargs)


def handle_processing_error(exception: Exception, operation: str, **kwargs) -> ProcessedError:
    """처리 오류 처리 편의 함수"""
    return error_handler.handle_processing_error(exception, operation, **kwargs)


def handle_integration_error(exception: Exception, patient_id: str, **kwargs) -> ProcessedError:
    """통합 오류 처리 편의 함수"""
    return error_handler.handle_integration_error(exception, patient_id, **kwargs)


def handle_io_error(exception: Exception, file_path: str, **kwargs) -> ProcessedError:
    """IO 오류 처리 편의 함수"""
    return error_handler.handle_io_error(exception, file_path, **kwargs)
