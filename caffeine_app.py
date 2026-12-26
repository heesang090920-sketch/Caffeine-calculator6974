from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo
import math
import streamlit as st

KST = ZoneInfo('Asia/Seoul')
MW = 194.19
HALF_LIFE = 5.0
THRESHOLD_UM = 7.3
DRINKS = {
    '아메리카노 (약 240 mL)': 150, '에스프레소 (1샷)': 63,
    '드립 커피 (약 240 mL)': 95, '인스턴트 커피 (1잔)': 60,
    '녹차 (약 240 mL)': 30, '홍차 (약 240 mL)': 47,
    '콜라 (약 355 mL)': 34, '에너지음료 (약 250 mL)': 80,
    '디카페인 커피 (약 240 mL)': 5,
}

st.set_page_config(page_title='카페인·수면 가이드', layout='centered')
if 'step' not in st.session_state: st.session_state.step = 1
if 'age_group' not in st.session_state: st.session_state.age_group = '13~17세'
if 'weight' not in st.session_state: st.session_state.weight = 50.0
if 'drink' not in st.session_state: st.session_state.drink = list(DRINKS)[0]
if 'servings' not in st.session_state: st.session_state.servings = 1.0
if 'caffeine_time' not in st.session_state: st.session_state.caffeine_time = time(15, 0)
if 'wake_time' not in st.session_state: st.session_state.wake_time = time(7, 0)

st.title('카페인 섭취와 수면 가이드')
st.caption('3단계를 차례로 입력하면 수면 권장 시간과 취침 전 카페인 잔량을 추정합니다. 모든 시간은 한국 표준시 기준입니다.')

steps = ['1단계 · 기본 정보', '2단계 · 카페인 섭취', '3단계 · 기상 시간 및 결과']
st.progress(st.session_state.step / 3)
st.markdown(f'**{steps[st.session_state.step-1]}**')

if st.session_state.step == 1:
    st.subheader('기본 정보를 입력해 주세요')
    st.selectbox('연령대', ['13~17세', '18~60세', '61세 이상'], key='age_group')
    st.number_input('체중 (kg)', min_value=10.0, max_value=200.0, step=1.0, key='weight')
    st.info('연령대에 따라 수면 권장 범위를 다르게 적용합니다.')
    if st.button('다음 단계 →', use_container_width=True): st.session_state.step = 2; st.rerun()

elif st.session_state.step == 2:
    st.subheader('오늘 섭취한 카페인을 입력해 주세요')
    st.selectbox('음료 종류', list(DRINKS), key='drink')
    st.number_input('마신 잔/캔 수', min_value=0.0, max_value=20.0, step=0.5, key='servings')
    st.caption(f"선택한 음료의 대표 함량: {DRINKS[st.session_state.drink]} mg / 잔·캔")
    st.time_input('마신 시각', step=timedelta(minutes=5), key='caffeine_time')
    st.caption('대표 함량은 예시값입니다. 실제 제품의 영양·카페인 표시가 있으면 그 값을 우선해 주세요.')
    a, b = st.columns(2)
    if a.button('← 이전 단계', use_container_width=True): st.session_state.step = 1; st.rerun()
    if b.button('다음 단계 →', use_container_width=True): st.session_state.step = 3; st.rerun()

else:
    st.subheader('기상 예정 시각을 입력해 주세요')
    st.time_input('내일 일어날 시각', step=timedelta(minutes=5), key='wake_time')
    a, b = st.columns(2)
    if a.button('← 이전 단계', use_container_width=True): st.session_state.step = 2; st.rerun()
    calculate = b.button('결과 확인하기', type='primary', use_container_width=True)
    if calculate:
        age = st.session_state.age_group
        if age == '13~17세': min_sleep, max_sleep, target_sleep = 8, 10, 9
        elif age == '18~60세': min_sleep, max_sleep, target_sleep = 7, 9, 8
        else: min_sleep, max_sleep, target_sleep = 7, 8, 7.5
        now = datetime.now(KST)
        wake = datetime.combine(now.date(), st.session_state.wake_time, tzinfo=KST)
        if wake <= now: wake += timedelta(days=1)
        bed_earliest = wake - timedelta(hours=max_sleep)
        bed_latest = wake - timedelta(hours=min_sleep)
        target_bed = wake - timedelta(hours=target_sleep)
        caffeine_mg = DRINKS[st.session_state.drink] * st.session_state.servings
        intake = datetime.combine(now.date(), st.session_state.caffeine_time, tzinfo=KST)
        if intake > now: intake -= timedelta(days=1)
        if target_bed < intake: target_bed += timedelta(days=1)
        elapsed = max(0, (target_bed - intake).total_seconds() / 3600)
        remaining_mg = caffeine_mg * (0.5 ** (elapsed / HALF_LIFE))
        concentration = (remaining_mg / (0.65 * st.session_state.weight)) * 1000 / MW if st.session_state.weight > 0 else 0
        reference = st.session_state.weight * 2.5
        st.session_state.result = {
            'min_sleep': min_sleep, 'max_sleep': max_sleep, 'target_sleep': target_sleep,
            'wake': wake, 'bed_earliest': bed_earliest, 'bed_latest': bed_latest,
            'target_bed': target_bed, 'caffeine_mg': caffeine_mg,
            'remaining_mg': remaining_mg, 'concentration': concentration,
            'reference': reference, 'elapsed': elapsed
        }
        st.session_state.show_result = True

    if st.session_state.get('show_result'):
        r = st.session_state.result
        st.divider()
        st.header('입력 결과 및 수면 가이드')
        st.success(f"권장 수면시간: 하루 {r['min_sleep']}~{r['max_sleep']}시간")
        st.metric('추천 취침 시각', r['target_bed'].strftime('%m월 %d일 %H:%M'))
        st.write(f"기상 예정 시각: **{r['wake'].strftime('%m월 %d일 %H:%M')}**")
        st.write(f"권장 수면 범위에 맞춘 취침 시간: **{r['bed_earliest'].strftime('%H:%M')}~{r['bed_latest'].strftime('%H:%M')}**")
        x, y = st.columns(2)
        x.metric('입력한 카페인 섭취량', f"{r['caffeine_mg']:.1f} mg")
        y.metric('체중×2.5 mg/kg 참고량', f"{r['reference']:.1f} mg")
        st.metric('추천 취침 시점의 카페인 잔량 추정', f"약 {r['remaining_mg']:.1f} mg")
        st.metric('혈중 농도 단순 추정치', f"약 {r['concentration']:.2f} μM")
        st.caption(f"카페인 섭취 후 추천 취침까지 {r['elapsed']:.1f}시간 경과한 것으로 계산했습니다.")
        st.info('수면시간 권장 범위는 일반적인 연령대별 수면 권고를 간략화한 참고값입니다. 개인의 건강 상태와 실제 수면 필요량에 따라 달라질 수 있습니다.')
        if r['caffeine_mg'] > r['reference']:
            st.warning('입력한 카페인 양이 앱의 체중 기반 참고량(2.5 mg/kg)을 넘습니다. 이 값은 의학적 안전 한계가 아닙니다.')
        st.caption('카페인 잔량은 반감기 5시간을 가정한 단순 계산입니다. 실제 흡수·대사 속도는 개인과 상황에 따라 다르며, 혈중 농도 추정치는 진단이나 수면 가능 여부를 판정하지 않습니다.')
        if st.button('처음부터 다시 입력하기', use_container_width=True):
            st.session_state.step = 1
            st.session_state.show_result = False
            st.rerun()

st.divider()
st.caption('교육용 참고 도구이며 의학적 조언이나 안전성 판정이 아닙니다. 카페인 함량과 개인별 대사 속도에는 큰 차이가 있습니다.')
