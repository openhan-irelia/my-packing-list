import streamlit as st
import pandas as pd
import pdfplumber
import io

st.set_page_config(page_title="인도 패킹리스트 전용 변환기", layout="wide")
st.title("📦 인도 패킹리스트 자동화 시스템 (오류 수정 버전)")

# 세션 상태 초기화 (데이터 보존용)
if 'final_df' not in st.session_state:
    st.session_state.final_df = None
if 'step2_active' not in st.session_state:
    st.session_state.step2_active = False

uploaded_file = st.file_uploader("패킹리스트 PDF 파일을 업로드하세요", type="pdf")

if uploaded_file:
    @st.cache_data
    def extract_custom_pdf(file):
        data = []
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                table = page.extract_table()
                if table:
                    for row in table:
                        if len(row) < 5: continue
                        style_val = str(row[2]).strip() if row[2] else ""
                        if style_val and style_val not in ['STYLE NO', 'None', '']:
                            data.append(row)
        return data

    raw_rows = extract_custom_pdf(uploaded_file)
    
    if raw_rows:
        unique_styles = sorted(list(set([str(r[2]).strip() for r in raw_rows if r[2]])))
        st.success(f"✅ 분석 완료: {len(unique_styles)}개의 스타일 발견")
        
        # 1단계: 상품명 입력
        st.divider()
        st.subheader("📝 1단계: 상품명 입력")
        
        name_map = {}
        input_cols = st.columns(3)
        for i, style in enumerate(unique_styles):
            with input_cols[i % 3]:
                # 입력값을 세션에 저장하여 새로고침 시 유지
                name_map[style] = st.text_input(f"[{style}] 상품명", key=f"input_{style}")

        # 2단계: 변환 실행
        if st.button("🚀 2단계: 데이터 정리 및 변환"):
            final_data = []
            for r in raw_rows:
                s_no = str(r[2]).strip()
                size_labels = ['S', 'M', 'L', 'XL', 'FREE']
                active_sizes = []
                for idx, label in enumerate(size_labels):
                    val = r[4+idx]
                    if val and str(val).strip() not in ['', 'None', '0']:
                        active_sizes.append(f"{label}({val})")
                
                final_data.append({
                    "상품명": name_map.get(s_no, ""),
                    "스타일 넘버": s_no,
                    "색상": r[3],
                    "사이즈 수량": ", ".join(active_sizes),
                    "박스수량": r[10],
                    "박스당수량": r[9],
                    "총수량": r[11]
                })
            
            # 결과를 세션 상태에 저장 (인쇄 버튼 눌러도 안 사라지게 함)
            st.session_state.final_df = pd.DataFrame(final_data)
            st.session_state.step2_active = True

        # 3단계: 결과 출력 (세션에 데이터가 있을 때만 표시)
        if st.session_state.step2_active and st.session_state.final_df is not None:
            st.divider()
            st.subheader("✅ 최종 정리 결과")
            st.dataframe(st.session_state.final_df, use_container_width=True)

            col_ex, col_pr = st.columns(2)
            
            with col_ex:
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    st.session_state.final_df.to_excel(writer, index=False)
                st.download_button("📥 엑셀 파일 다운로드", output.getvalue(), "packing_list.xlsx")
            
            with col_pr:
                # 인쇄 버튼 클릭 시 화면 유지 로직
                if st.button("🖨️ 인쇄 화면 열기"):
                    # JavaScript를 사용하여 현재 페이지의 '표' 부분만 인쇄 시도
                    js_code = """
                    <script>
                    window.print();
                    </script>
                    """
                    st.components.v1.html(js_code, height=0)
                    st.info("💡 인쇄 창이 뜨지 않으면 브라우저 상단의 팝업 차단을 확인해 주세요.")

    else:
        st.warning("표에서 데이터를 찾지 못했습니다.")
else:
    # 파일이 바뀌면 세션 초기화
    st.session_state.final_df = None
    st.session_state.step2_active = False