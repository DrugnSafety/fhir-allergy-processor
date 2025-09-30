#!/usr/bin/env python3
"""
Streamlit 기반 FHIR 데이터 처리 GUI

웹 브라우저에서 파일을 선택하고 데이터 처리를 실행할 수 있는 인터페이스
"""

import streamlit as st
import subprocess
import sys
from pathlib import Path
import json
import pandas as pd
from datetime import datetime
import os


def main():
    """메인 Streamlit 앱"""
    st.set_page_config(
        page_title="FHIR 데이터 처리 시스템",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # 제목
    st.title("🏥 FHIR 데이터 처리 시스템")
    st.markdown("---")
    
    # 사이드바 - 설정
    with st.sidebar:
        st.header("⚙️ 설정")
        
        # 데이터 정제 옵션
        clean_data = st.checkbox("데이터 정제 활성화", value=True, help="URL 접두사 제거 및 불필요한 필드 제거")
        
        # 출력 접두사
        output_prefix = st.text_input(
            "출력 파일 접두사", 
            value=f"GUI실행_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            help="생성될 파일들의 접두사"
        )
        
        st.markdown("---")
        st.markdown("### 📁 폴더 구조")
        st.markdown("""
        - **input/**: 입력 파일 업로드
        - **output/**: 처리된 데이터 파일
        - **result/**: 보고서 및 로그 파일
        """)
    
    # 메인 컨텐츠
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.header("📂 파일 선택")
        
        # input 폴더 생성
        input_folder = Path("input")
        input_folder.mkdir(exist_ok=True)
        
        # Patient 파일 업로드
        st.subheader("1️⃣ Patient 리소스 파일")
        patient_file = st.file_uploader(
            "Patient JSON 파일을 선택하세요",
            type=['json'],
            help="Patient 리소스가 포함된 JSON 파일",
            key="patient_uploader"
        )
        
        if patient_file:
            # 파일 저장
            patient_path = input_folder / patient_file.name
            with open(patient_path, "wb") as f:
                f.write(patient_file.getbuffer())
            st.success(f"✅ Patient 파일 저장됨: {patient_file.name}")
            
            # 파일 미리보기
            with st.expander("📄 Patient 파일 미리보기"):
                try:
                    with open(patient_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    st.json(data[:2] if isinstance(data, list) else data)  # 처음 2개만 표시
                except Exception as e:
                    st.error(f"파일 읽기 오류: {e}")
        
        # AllergyIntolerance 파일 업로드
        st.subheader("2️⃣ AllergyIntolerance 리소스 파일")
        allergy_file = st.file_uploader(
            "AllergyIntolerance JSON 파일을 선택하세요",
            type=['json'],
            help="AllergyIntolerance 리소스가 포함된 JSON 파일",
            key="allergy_uploader"
        )
        
        if allergy_file:
            # 파일 저장
            allergy_path = input_folder / allergy_file.name
            with open(allergy_path, "wb") as f:
                f.write(allergy_file.getbuffer())
            st.success(f"✅ AllergyIntolerance 파일 저장됨: {allergy_file.name}")
            
            # 파일 미리보기
            with st.expander("📄 AllergyIntolerance 파일 미리보기"):
                try:
                    with open(allergy_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    st.json(data[:2] if isinstance(data, list) else data)  # 처음 2개만 표시
                except Exception as e:
                    st.error(f"파일 읽기 오류: {e}")
    
    with col2:
        st.header("🚀 데이터 처리")
        
        # 처리 실행 버튼
        if st.button("🔄 데이터 처리 실행", type="primary", use_container_width=True):
            if not allergy_file:
                st.error("❌ AllergyIntolerance 파일을 먼저 선택해주세요!")
            else:
                # 처리 실행
                run_processing(patient_file, allergy_file, output_prefix, clean_data)
        
        # 기존 파일 목록 표시
        st.subheader("📋 기존 파일 목록")
        
        # input 폴더 파일 목록
        if input_folder.exists():
            input_files = list(input_folder.glob("*.json"))
            if input_files:
                st.write("**Input 폴더:**")
                for file in input_files:
                    st.write(f"📄 {file.name}")
            else:
                st.write("Input 폴더가 비어있습니다.")
        
        # output 폴더 파일 목록
        output_folder = Path("output")
        if output_folder.exists():
            output_files = list(output_folder.glob("*.json")) + list(output_folder.glob("*.xlsx"))
            if output_files:
                st.write("**Output 폴더:**")
                for file in sorted(output_files, key=lambda x: x.stat().st_mtime, reverse=True)[:5]:  # 최근 5개만
                    st.write(f"📊 {file.name}")
            else:
                st.write("Output 폴더가 비어있습니다.")
        
        # result 폴더 파일 목록
        result_folder = Path("result")
        if result_folder.exists():
            result_files = list(result_folder.glob("*.md")) + list(result_folder.glob("*.json"))
            if result_files:
                st.write("**Result 폴더:**")
                for file in sorted(result_files, key=lambda x: x.stat().st_mtime, reverse=True)[:5]:  # 최근 5개만
                    st.write(f"📋 {file.name}")
            else:
                st.write("Result 폴더가 비어있습니다.")
    
    # 하단 - 결과 표시
    st.markdown("---")
    st.header("📊 처리 결과")
    
    # 최근 실행 결과 표시
    display_recent_results()


def run_processing(patient_file, allergy_file, output_prefix, clean_data):
    """데이터 처리 실행"""
    try:
        # 진행 표시
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        status_text.text("🔄 데이터 처리 중...")
        progress_bar.progress(25)
        
        # 명령어 구성
        cmd = [sys.executable, "fhir_data_processor_v2.py"]
        
        if patient_file:
            patient_path = Path("input") / patient_file.name
            cmd.extend(["--patient", str(patient_path)])
        
        allergy_path = Path("input") / allergy_file.name
        cmd.extend(["--allergy", str(allergy_path)])
        
        if not clean_data:
            cmd.append("--no-clean")
        
        cmd.extend(["--output-prefix", output_prefix])
        
        progress_bar.progress(50)
        status_text.text("🔄 FHIR 데이터 처리기 실행 중...")
        
        # 처리 실행
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            encoding='utf-8',
            cwd=os.getcwd()
        )
        
        progress_bar.progress(75)
        status_text.text("🔄 결과 파일 생성 중...")
        
        if result.returncode == 0:
            progress_bar.progress(100)
            status_text.text("✅ 데이터 처리 완료!")
            
            # 성공 메시지
            st.success("🎉 데이터 처리가 성공적으로 완료되었습니다!")
            
            # 결과 파일 링크
            st.subheader("📁 생성된 파일")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Output 폴더 (데이터 파일):**")
                output_files = list(Path("output").glob(f"{output_prefix}*"))
                for file in output_files:
                    st.write(f"📊 {file.name}")
            
            with col2:
                st.write("**Result 폴더 (보고서):**")
                result_files = list(Path("result").glob(f"{output_prefix}*"))
                for file in result_files:
                    st.write(f"📋 {file.name}")
            
            # 실행 로그 표시
            with st.expander("📝 실행 로그"):
                st.text(result.stdout)
                
        else:
            st.error("❌ 데이터 처리 중 오류가 발생했습니다!")
            st.error(f"오류 내용: {result.stderr}")
            
            with st.expander("📝 상세 오류 로그"):
                st.text(result.stderr)
    
    except Exception as e:
        st.error(f"❌ 처리 실행 중 오류가 발생했습니다: {str(e)}")


def display_recent_results():
    """최근 실행 결과 표시"""
    # 최근 실행 결과 파일 찾기
    result_folder = Path("result")
    if result_folder.exists():
        report_files = list(result_folder.glob("실행_결과_보고서_*.md"))
        if report_files:
            # 가장 최근 보고서 선택
            latest_report = max(report_files, key=lambda x: x.stat().st_mtime)
            
            with st.expander(f"📋 최근 실행 결과: {latest_report.name}"):
                try:
                    with open(latest_report, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # 보고서 내용을 마크다운으로 표시
                    st.markdown(content)
                except Exception as e:
                    st.error(f"보고서 읽기 오류: {e}")


if __name__ == "__main__":
    main()
