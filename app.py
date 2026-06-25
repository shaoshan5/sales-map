import streamlit as st
import pandas as pd
import folium
from folium.plugins import BeautifyIcon # 숫자가 들어간 예쁜 마커를 쓰기 위한 도구
from streamlit_folium import st_folium
import random

# --- 페이지 기본 설정 ---
st.set_page_config(page_title="영업사원 동선 검증", layout="wide")
st.title("🗺️ 영업사원 동선 및 법인카드 교차검증 시스템")
st.write("방문 일지와 법인카드 사용 내역을 지도 위에서 1:1로 대조해 보세요.")

# --- 1. 엑셀 데이터 불러오기 ---
@st.cache_data
def load_data(file):
    try:
        df_log = pd.read_excel(file, sheet_name='김효재 일지')
        df_card = pd.read_excel(file, sheet_name='카드사용내역')
        
        # 날짜 정리
        df_log['일자'] = pd.to_datetime(df_log['일자'], errors='coerce').dt.strftime('%Y-%m-%d')
        df_log = df_log.dropna(subset=['일자'])
        df_card['일자'] = df_card['사용일시'].astype(str).str[:10]
        
        return df_log, df_card
    except Exception as e:
        st.error(f"엑셀을 읽는 중 에러가 발생했습니다: {e}")
        return None, None

# --- 2. 임시 좌표 생성기 ---
def get_temp_lat_lng(place_name):
    lat = 37.56 + random.uniform(-0.03, 0.03)
    lng = 126.90 + random.uniform(-0.03, 0.03)
    return lat, lng

# --- 메인 화면 로직 ---
uploaded_file = st.file_uploader("김효재 일지 엑셀 파일을 업로드하세요", type=['xlsx'])

if uploaded_file:
    df_log, df_card = load_data(uploaded_file)
    
    if df_log is not None and df_card is not None:
        st.success("데이터 로드 완료!")
        
        date_list = sorted(df_log['일자'].unique())
        selected_date = st.selectbox("📅 조회 일자 선택 (선택하면 지도가 바로 그려집니다)", date_list)
        
        st.markdown(f"### 📍 {selected_date} 동선 분석 결과")
        
        target_log = df_log[df_log['일자'] == selected_date].copy()
        target_card = df_card[df_card['일자'] == selected_date].copy()
        
        m = folium.Map(location=[37.56, 126.90], zoom_start=13)
        
        # ==========================================
        # 1️⃣ 방문 일지 (파란색 선 & 번호가 적힌 마커)
        # ==========================================
        route_coords = []
        for index, row in target_log.reset_index(drop=True).iterrows():
            lat, lng = get_temp_lat_lng(row.get('방문처', '알수없음'))
            route_coords.append((lat, lng))
            place = row.get('방문처', '알수없음')
            
            # 숫자가 들어간 파란색 마커
            folium.Marker(
                location=[lat, lng],
                tooltip=f"<b>[방문 {index+1}]</b> {place}",
                icon=BeautifyIcon(
                    icon_shape='marker',
                    number=index + 1, # 마커 안에 방문 순서(1, 2, 3...) 표시
                    text_color='white',
                    background_color='#2563eb', # 파란색
                    border_color='#1e40af'
                )
            ).add_to(m)
            
        # 이동 동선 선 긋기
        if len(route_coords) > 1:
            folium.PolyLine(
                locations=route_coords, 
                color='#2563eb', 
                weight=3, 
                opacity=0.8,
                dash_array='5, 5' # 점선으로 표현
            ).add_to(m)
            
        # ==========================================
        # 2️⃣ 카드 결제 내역 (빨간색 별 모양 마커)
        # ==========================================
        for index, row in target_card.iterrows():
            lat, lng = get_temp_lat_lng(row.get('가맹점명', '알수없음'))
            shop = row.get('가맹점명', '알수없음')
            
            # 결제시간에서 시간만 깔끔하게 빼기 (예: "2026-05-14 13:45:00" -> "13:45")
            raw_time = str(row.get('사용일시', ''))
            pay_time = raw_time[11:16] if len(raw_time) > 15 else raw_time
            amt = f"{int(row.get('금액', 0)):,}원" if pd.notna(row.get('금액')) else "0원"
            memo = row.get('내용', '')
            
            folium.Marker(
                location=[lat, lng],
                tooltip=f"💳 <b>[{pay_time}]</b> {shop} ({amt})", # 마우스 올리면 즉시 시간과 금액이 보임
                popup=f"<b>가맹점: {shop}</b><br>시간: {pay_time}<br>금액: {amt}<br>내용: {memo}",
                icon=folium.Icon(color='red', icon='star') # 빨간색 별 모양 아이콘
            ).add_to(m)
            
        # 무한 깜빡임 방지 옵션 적용하여 출력
        st_folium(m, width=900, height=500, returned_objects=[])
        st.info("💡 파란색 번호 마커는 **'방문 순서'**, 빨간색 별 마커는 **'법인카드 사용처'**입니다. (현재 위치는 랜덤 테스트용)")
        