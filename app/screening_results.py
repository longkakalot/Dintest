"""Presentation and post-test routing only; no stimulus or threshold changes."""
import streamlit as st
from pure_tone_core import FREQUENCIES, audiogram
HOSPITAL = 'Bệnh viện Tai Mũi Họng Thành phố Hồ Chí Minh'
BASE = (500, 1000, 2000, 4000)
PTA_CUTOFF = 20

def ear_summary(rows, ear):
    selected = [r for r in rows if r.get('ear') == ear and not r.get('retest', False)]
    by_freq = {r['freq']: r for r in selected}
    complete = all(f in by_freq for f in FREQUENCIES)
    no_response = {f for f, row in by_freq.items() if row.get('nr')}
    valid = {
        f: row['threshold'] for f, row in by_freq.items()
        if f not in no_response and row.get('threshold') is not None and not row.get('inconclusive')
    }
    invalid = [f for f in FREQUENCIES if f not in no_response and f not in valid]
    elevated = [
        f for f in FREQUENCIES if f in no_response or (f in valid and valid[f] > PTA_CUTOFF)
    ]
    pta = None
    if not any(f in invalid for f in BASE):
        pta = sum(60 if f in no_response else valid[f] for f in BASE) / len(BASE)
    return dict(complete=complete, invalid=invalid, elevated=elevated, pta=pta,
                refer=pta is None or pta > PTA_CUTOFF)

def all_frequencies_measured(rows):
    return all(ear_summary(rows, ear)['complete'] for ear in ('R', 'L'))

def start_tone(*, rerun=True):
    for key in list(st.session_state):
        if key.startswith('pt_'):
            del st.session_state[key]
    st.session_state.measurement_mode = 'pure_tone'
    st.session_state.screen_stage = 7
    if rerun:
        st.rerun()

def start_din():
    from core import reset_test_state
    from pages import cleanup_old_trial_audio
    cleanup_old_trial_audio()
    reset_test_state(st)
    st.session_state.measurement_mode = 'din'
    st.session_state.screen_stage = 7
    st.session_state.page = 11
    st.rerun()

def finish():
    st.session_state.screen_stage = 9
    st.rerun()

def return_home():
    st.session_state.measurement_mode = 'home'
    st.session_state.screen_stage = 1
    st.rerun()

def question_after_din():
    st.markdown('<div class="din-simple-title">Bạn có muốn Đo sàng lọc bằng đơn âm không?</div>', unsafe_allow_html=True)
    yes, no = st.columns(2)
    if yes.button('Có', key='after_din_yes', type='primary', use_container_width=True):
        start_tone()
    if no.button('Không', key='after_din_no', use_container_width=True):
        finish()

def ear_result_card(rows, ear, label):
    result = ear_summary(rows, ear)
    pta = result['pta']
    elevated = result['elevated']
    advice = f'Nên đến {HOSPITAL} để được khám và tư vấn.'
    detail_html = ''
    if pta is not None and pta > PTA_CUTOFF:
        conclusion = 'Có khả năng gặp vấn đề về nghe'
        status = 'attention'
    elif pta is None:
        conclusion = 'Chưa xác định được kết quả sàng lọc'
        status = 'attention'
    else:
        conclusion = 'Ít có khả năng gặp vấn đề về nghe'
        status = 'clear'
        if elevated:
            frequencies = ', '.join(f'{f:,}'.replace(',', '.') for f in sorted(elevated))
            detail_html = f'<p>Nghi ngờ giảm thính lực tại tần số {frequencies} Hz.</p>'
        else:
            advice = (
                'Nếu bạn nhận thấy kết quả này không phù hợp với tình trạng sức nghe của bản thân '
                f'thì nên đến {HOSPITAL} để được khám và tư vấn.'
            )
    return (
        f'<article class="tone-result-ear {status}"><h2>{label}</h2>'
        f'<strong>{conclusion}</strong>{detail_html}<p>{advice}</p></article>'
    )

def child_tone_review(rows):
    st.markdown(
        f"""
        <style>
        .tone-audiogram-review {{ width:100%; text-align:center; }}
        .tone-audiogram-review h1 {{ font-size:clamp(21px,5vw,28px); }}
        .review-figure {{ display:grid; grid-template-columns:minmax(0,3fr) minmax(0,1fr);
                          align-items:center; width:100%; margin:0; }}
        .review-figure svg {{ display:block; width:100% !important; height:auto; }}
        .review-figure figcaption {{ display:grid; gap:8px; font-size:clamp(12px,3.4vw,16px); }}
        .stApp .st-key-review-actions {{ margin-top:12px; }}
        .stApp .st-key-review-actions [data-testid="stHorizontalBlock"] {{
            display:grid !important; grid-template-columns:1fr 1fr; width:100% !important;
        }}
        .stApp .st-key-review-actions :is([data-testid="stColumn"],.stButton > button) {{
            width:100% !important; min-width:0 !important;
        }}
        </style>
        <section class="tone-audiogram-review" aria-labelledby="tone-audiogram-title">
            <h1 id="tone-audiogram-title">Thính lực đồ</h1>
            <figure class="review-figure">{audiogram(rows)}
            <figcaption><span style="color:#b41e2c"><strong>○</strong> Tai phải</span>
               <span style="color:#174eac"><strong>×</strong> Tai trái</span></figcaption></figure>
        </section>
        """,
        unsafe_allow_html=True,
    )
    with st.container(key="review-actions"):
        repeat, result = st.columns(2)
    if repeat.button('Quay lại', key='pt_child_repeat', use_container_width=True):
        st.session_state.pt_result_ready = False
        st.rerun()
    return result.button('Đọc kết quả', key='pt_child_result', type='primary', use_container_width=True)


def tone_results(rows):
    right = ear_result_card(rows, 'R', 'Tai phải')
    left = ear_result_card(rows, 'L', 'Tai trái')
    st.markdown(
        f"""
<style>
.tone-result {{
    max-width: 880px;
    margin: 0 auto 1.25rem;
    color: #152d45;
}}
.tone-result-header {{
    padding: 1.3rem 1rem;
    margin-bottom: 1.4rem;
    text-align: center;
    border: 1px solid #b4d7ef;
    border-radius: 22px;
    background: linear-gradient(155deg, #fff, #e1f2ff);
    box-shadow: 0 5px 0 #adcfe8, 0 12px 24px #164a7426;
}}
.tone-result .tone-result-header h1 {{
    color: #111;
    font-size: clamp(2rem, 5.5vw, 3rem);
    font-weight: 850;
    line-height: 1.15;
    text-shadow: 0 1px #f8fafc, 0 2px #8e959c, 0 4px 5px #11111122;
    margin: 0 0 .8rem;
    padding: 0;
}}
.tone-result-header p {{ margin: 0; }}
.tone-result-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }}
.tone-result-ear {{
    padding: 1rem;
    border: 1px solid #c2d8e9;
    border-top: 4px solid #287753;
    border-radius: 16px;
    background: #fff;
    box-shadow: 0 6px 15px #123c5f17;
    overflow-wrap: anywhere;
}}
.tone-result-ear.attention {{ border-top-color: #ac6818; }}
.tone-result .tone-result-ear h2 {{ color: #104f7b; font-size: 1.2rem; margin: 0 0 .55rem; padding: 0; }}
.tone-result-ear strong {{ display: block; color: #205b42; line-height: 1.35; }}
.tone-result-ear.attention strong {{ color: #824b11; }}
.tone-result-ear p {{ margin: .55rem 0 0; }}
@media (max-width: 540px) {{
    .tone-result-grid {{ grid-template-columns: 1fr; gap:.4rem; }}
}}
@media (max-height:650px) {{
    .stApp [data-testid="stMain"]:has(.tone-result) {{ overflow-y:auto !important; }}
    .stApp .block-container:has(.tone-result) {{ padding: .65rem .8rem 1.25rem !important; }}
    .tone-result {{ margin:0 auto .4rem; }}
    .tone-result-header {{ padding:.45rem .65rem; margin-bottom:.45rem; }}
    .tone-result .tone-result-header h1 {{ font-size:1.5rem; margin:0; padding:0; }}
    .tone-result-ear {{ padding:.45rem .65rem; }}
    .tone-result .tone-result-ear h2, .tone-result-ear p {{ margin:.15rem 0; }}
    .tone-result p,.tone-result strong {{ font-size:.9rem; line-height:1.3 !important; }}
}}
</style>
<section class="tone-result">
    <header class="tone-result-header">
        <h1>KẾT QUẢ</h1>
        <p>Đây là ứng dụng đo sàng lọc không thay thế phương pháp đo thính lực đơn âm.</p>
    </header>
    <div class="tone-result-grid">{right}{left}</div>
</section>
""",
        unsafe_allow_html=True,
    )
    st.markdown("""
<style>
.stApp .st-key-tone-result-actions {width:100%!important;max-width:880px!important;margin-inline:auto!important;min-width:0!important}
.stApp .st-key-tone-result-actions [data-testid="stHorizontalBlock"] {display:grid!important;grid-template-columns:minmax(0,1fr) minmax(0,2.3fr)!important;gap:8px!important;width:100%!important}
.stApp .st-key-tone-result-actions [data-testid="stColumn"] {width:100%!important;min-width:0!important;flex:none!important}
.stApp .st-key-tone-result-actions button {width:100%!important;min-width:0!important;min-height:44px!important;padding:6px 3px!important;font-size:clamp(10px,3vw,15px)!important;white-space:nowrap!important}
.stApp .st-key-tone-result-actions button p {font-size:inherit!important;white-space:nowrap!important;margin:0!important;letter-spacing:0!important}
</style>
""", unsafe_allow_html=True)
    with st.container(key='tone-result-actions'):
        back, din = st.columns([1, 2])
        if back.button('Quay lại', key='after_tone_back', type='secondary', use_container_width=True):
            return_home()
        if din.button('Đo bằng chữ số/ Tiếng ồn', key='after_tone_yes',
                      type='secondary', use_container_width=True):
            start_din()
