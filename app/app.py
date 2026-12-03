from pathlib import Path
import base64

import streamlit as st
from core import init_session_state
from pages import (
    page_1_intro,
    page_2_profile,
    page_3_health,
    page_2_environment,
    page_4_volume_setup,
    page_5_choose_voice,
    page_6_instruction,
    page_7_main_test,
    page_8_result,
)

st.set_page_config(
    page_title="DIN Screening",
    page_icon="🎧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_session_state(st)
if "age" not in st.session_state and type(st.session_state.get("birth_year")) is int:
    from child_mode import current_year
    st.session_state.age = current_year() - st.session_state.birth_year

stage = st.session_state.get('screen_stage', 1)

st.markdown(
    """
    <style>
    :root{
        --din-blue:#075fb8;
        --din-navy:#12304a;
        --din-bg:#f5f9fd;
        --din-border:#dbe7f2;
        --din-muted:#607386;
    }

    .stApp{
        background:
          radial-gradient(circle at 8% 5%,rgba(57,150,220,.13),transparent 30%),
          radial-gradient(circle at 92% 12%,rgba(15,100,180,.10),transparent 26%),
          linear-gradient(180deg,#f2f8fe 0,#f8fbfd 42%,#f6f8fb 100%);
    }

    header[data-testid="stHeader"]{background:transparent;}
    #MainMenu, footer, div[data-testid="stToolbar"]{visibility:hidden;}

    .block-container{
        width:min(100%, 900px);
        max-width:900px;
        padding:1.25rem 1.6rem 2.5rem;
        margin:0 auto;
    }

    .block-container > div[data-testid="stVerticalBlock"]{gap:.8rem;}
    label, p, button, input{line-height:1.45 !important;}

    .din-card{
        background:rgba(255,255,255,.96);
        border:1px solid var(--din-border);
        border-radius:22px;
        padding:22px 18px;
        box-shadow:0 14px 38px rgba(15,61,94,.10);
    }

    .din-stepbar{display:flex;align-items:center;justify-content:center;margin:2px auto 22px;max-width:690px;padding:12px 14px;background:rgba(255,255,255,.82);border:1px solid rgba(205,224,240,.9);border-radius:18px;box-shadow:0 8px 24px rgba(20,65,100,.07);}
    .din-step-node{--step-color:#2196d2;--step-light:#8fd9f5;width:32px;height:32px;flex:0 0 32px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(145deg,#fff,#dfe9f0);border:2px solid #d2e0eb;color:#7990a3;font-size:12px;font-weight:900;box-shadow:inset 2px 2px 4px rgba(255,255,255,.95),inset -3px -3px 6px rgba(52,82,103,.12),0 4px 8px rgba(34,71,98,.12);transition:.2s ease;}
    .din-step-node.color-1{--step-color:#1d78d0;--step-light:#67c4ff;}
    .din-step-node.color-2{--step-color:#7357c9;--step-light:#b79cff;}
    .din-step-node.color-3{--step-color:#12a5a0;--step-light:#63ded5;}
    .din-step-node.color-4{--step-color:#28a868;--step-light:#7ee0a9;}
    .din-step-node.color-5{--step-color:#d49b19;--step-light:#ffda68;}
    .din-step-node.color-6{--step-color:#e17b2f;--step-light:#ffb773;}
    .din-step-node.color-7{--step-color:#dc536a;--step-light:#ff9aaa;}
    .din-step-node.color-8{--step-color:#b94ca0;--step-light:#ee91d8;}
    .din-step-node.color-9{--step-color:#3476aa;--step-light:#78b8e7;}
    .din-step-node.done{background:linear-gradient(145deg,var(--step-light),var(--step-color));border-color:rgba(255,255,255,.8);color:#fff;text-shadow:0 1px 2px rgba(0,0,0,.2);}
    .din-step-node.active{background:radial-gradient(circle at 32% 24%,#fff 0 5%,var(--step-light) 18%,var(--step-color) 68%);border-color:#fff;color:#fff;text-shadow:0 1px 2px rgba(0,0,0,.28);box-shadow:inset 3px 3px 5px rgba(255,255,255,.5),inset -4px -5px 7px rgba(0,35,80,.22),0 0 0 5px color-mix(in srgb,var(--step-color) 18%,transparent),0 7px 13px rgba(28,67,96,.25);transform:scale(1.14) translateY(-1px);}
    .din-step-line{height:6px;min-width:12px;flex:1;max-width:48px;background:linear-gradient(180deg,#edf3f7,#cddce7);border-radius:99px;box-shadow:inset 0 2px 3px rgba(49,79,101,.14),0 1px 0 #fff;}
    .din-step-line.done{background:linear-gradient(180deg,#75cdf0,#2189c8);box-shadow:inset 0 2px 2px rgba(255,255,255,.38),0 2px 4px rgba(30,111,161,.18);}
    .din-simple-title{text-align:center;color:var(--din-navy);font-size:26px;font-weight:850;line-height:1.25;margin:2px 0 22px;text-transform:uppercase;letter-spacing:.035em;}

    .din-kicker{font-size:12px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:#5680a5;text-align:center;}
    .din-title{font-size:27px;line-height:1.2;font-weight:850;color:var(--din-navy);text-align:center;margin:7px 0 8px;text-transform:uppercase;letter-spacing:.025em;}
    .din-subtitle{font-size:15px;line-height:1.55;color:#607386;text-align:center;margin:0 0 16px;}

    div[data-testid="stColumn"],
    div[data-testid="column"]{
        padding-left: 0.03rem !important;
        padding-right: 0.03rem !important;
    }

    .st-key-keypad-wrap,
    .st-key-test-nav{max-width:440px;margin-left:auto;margin-right:auto;}
    .st-key-intro-action{max-width:420px;margin-left:auto;margin-right:auto;}
    .st-key-intro-logo{width:100%;max-width:420px;margin-left:auto;margin-right:auto;}
    .st-key-intro-logo div[data-testid="stImage"]{width:100%;display:flex;justify-content:center;}
    .st-key-intro-logo img{width:100% !important;max-width:420px !important;height:auto !important;object-fit:contain;}
    .st-key-result-action{max-width:720px;margin-left:auto;margin-right:auto;}
    .st-key-result-action [data-testid="stHorizontalBlock"]{flex-wrap:nowrap;}
    .st-key-result-action [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{flex:1 1 0;width:0;min-width:0;}

    .stButton > button{
        border-radius:12px !important;
        min-height:46px !important;
        height:auto !important;
        padding:.55rem .7rem !important;
        font-size:15px !important;
        font-weight:750 !important;
        border:1px solid #cbdceb !important;
        box-shadow:0 3px 10px rgba(20,65,100,.07) !important;
        margin-top: 0px !important;
        margin-bottom: 0px !important;
    }
    .stButton > button:hover{border-color:#408bc5 !important;color:#075fb8 !important;transform:translateY(-1px);}
    .stButton > button[kind="primary"]{background:linear-gradient(135deg,#075fb8,#0c82cf) !important;color:#fff !important;border:none !important;}

    div[data-testid="stCheckbox"]{
        display:flex;
        justify-content:center;
        font-size:20px;
    }

    div[data-testid="stRadio"]{
        font-size:20px;
    }

    audio{
        width:100%;
    }

    div[data-baseweb="select"] > div{
        min-height:48px;
        border-radius:12px;
        border-color:#cbdceb;
        background:#fff;
    }

    div[data-testid="stMultiSelect"] span[data-baseweb="tag"]{background:#e2f1fc;color:#164c74;border-radius:8px;}
    div[data-testid="stTextInput"] input{min-height:48px;border-radius:12px;}
    div[data-testid="stAlert"]{border-radius:14px;margin:.15rem 0;}
    div[data-testid="stCaptionContainer"]{margin:.1rem 0 .2rem;}
    img{max-width:100%;height:auto;}
    div[data-testid="stImage"]{display:flex;justify-content:center;}

    div[data-testid="stProgress"]{margin-top:.2rem;}
    .din-volume-instruction{font-size:clamp(16px,2.1vw,20px);line-height:1.45;}
    .din-volume-note{font-size:13px;line-height:1.35;}
    .din-test-instruction{font-size:18px;line-height:1.4;}

    /* Toàn bộ st.columns trong ứng dụng là hàng điều hướng 2 nút.
       Khóa thành grid cân giữa để không lệch trên laptop/tablet. */
    div[data-testid="stHorizontalBlock"]{
        display:grid !important;
        grid-template-columns:repeat(2,minmax(0,1fr)) !important;
        gap:1rem !important;
        width:100% !important;
        max-width:540px;
        margin-left:auto !important;
        margin-right:auto !important;
        align-items:stretch !important;
    }
    div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
    div[data-testid="stHorizontalBlock"] > div[data-testid="column"]{
        width:100% !important;
        min-width:0 !important;
        flex:none !important;
    }
    .st-key-keypad-wrap div[data-testid="stHorizontalBlock"]{
        grid-template-columns:repeat(3,minmax(0,1fr)) !important;
        max-width:440px;
        gap:.5rem !important;
    }
    .st-key-keypad-wrap div[data-testid="stVerticalBlock"]{gap:.28rem !important;}
    .din-keypad-display{height:34px !important;margin-bottom:2px !important;}

    @media (max-width: 820px){
        .block-container{max-width:700px;padding:1rem 1.1rem 2rem;}
        .block-container > div[data-testid="stVerticalBlock"]{gap:.72rem;}
    }

    @media (max-width: 520px){
        .block-container{width:100% !important;max-width:100% !important;padding:.35rem .55rem .75rem !important;overflow-x:hidden;}
        .block-container > div[data-testid="stVerticalBlock"]{gap:.62rem;}
        .din-card{padding:19px 15px;border-radius:18px;}
        .din-title{font-size:24px;}
        .din-stepbar{padding:10px 8px;margin-bottom:16px;border-radius:15px;}
        .din-step-node{width:25px;height:25px;flex-basis:25px;font-size:10px;}
        .din-step-node.active{box-shadow:0 0 0 3px rgba(7,95,184,.12);}
        .din-step-line{min-width:4px;height:2px;}
        .din-simple-title{font-size:22px;margin-bottom:16px;}
        .din-volume-instruction{font-size:16px !important;line-height:1.35 !important;margin-bottom:4px !important;}
        .din-volume-note{font-size:11px !important;line-height:1.25 !important;padding:6px 8px !important;margin-top:-4px !important;}
        .din-test-instruction{font-size:16px !important;line-height:1.32 !important;}
        div[data-testid="stColumn"],div[data-testid="column"]{min-width:0 !important;}
        .st-key-keypad-wrap,.st-key-test-nav{width:100%;max-width:370px;}
        .block-container [style*="font-size:22px"]{font-size:16px !important;line-height:1.4 !important;}
        .stButton > button{min-height:42px !important;padding:.4rem .45rem !important;font-size:14px !important;}
        .st-key-keypad-wrap .stButton > button{min-height:34px !important;padding:.18rem .35rem !important;}
        .st-key-test-nav .stButton > button{min-height:38px !important;padding:.28rem .4rem !important;}
    }

    @media (min-width:521px) and (max-width:900px){
        .block-container{width:100% !important;max-width:760px !important;padding:.75rem 1rem 1.2rem !important;}
    }

    @media (max-width:520px){
        div[data-testid="stHorizontalBlock"]{gap:.55rem !important;max-width:100%;}
        .st-key-keypad-wrap div[data-testid="stHorizontalBlock"]{gap:.35rem !important;}
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.markdown('<style>\n.stApp{background:radial-gradient(ellipse at 15% 5%,#e0efff 0,transparent 45%),linear-gradient(155deg,#f6faff,#e9f0f8)!important;color:#183951}\nheader[data-testid="stHeader"]{background:transparent!important}\n.block-container{max-width:760px!important;padding:1.2rem 1.6rem 2rem!important}\n.din-simple-title,.din-title{color:#111!important;font-weight:850!important;letter-spacing:.035em;text-shadow:0 1px #f8fafc,0 2px #8e959c,0 4px 5px #11111122;margin:16px 0 24px!important}\n.st-key-intro-logo img{max-width:310px!important;filter:drop-shadow(0 16px 12px rgba(23,74,124,.16));padding:16px}\n.st-key-intro-action{max-width:390px!important}\n.stButton>button{border-radius:18px!important;min-height:56px!important;padding:12px 18px!important;font-size:17px!important;border:1px solid #fff!important;color:#224c70!important;background:linear-gradient(145deg,#fff,#e1eaf4)!important;box-shadow:6px 6px 14px #c7d4e4,-5px -5px 14px #fff,inset 0 1px 0 #fff!important;transform:none!important;transition:none!important;touch-action:manipulation}\n.stButton>button:hover{transform:none!important;color:#075fb8!important;border-color:#fff!important}\n.stButton>button:active{box-shadow:inset 3px 3px 7px #bccbdd,inset -3px -3px 7px #fff!important}\n.stButton>button[kind="primary"]{background:linear-gradient(145deg,#2798e1,#075fb8)!important;color:white!important;box-shadow:5px 7px 14px #b3c9df,inset 0 2px 1px #ffffff65,inset 0 -3px 2px #003e7b45!important}\n.stButton>button:disabled{transform:none!important;opacity:.6!important}\n[data-baseweb="select"]>div,.st-key-shared-profile [data-testid="stNumberInput"] [data-baseweb="input"],[data-testid="stTextInput"] input{border-radius:15px!important;border:1px solid #d5e2ef!important;background:#f4f8fd!important;box-shadow:inset 3px 3px 7px #dce6f0,inset -3px -3px 7px #fff!important;min-height:48px!important}\n[data-testid="stSelectbox"] label,.st-key-shared-profile [data-testid="stNumberInput"] label,[data-testid="stMultiSelect"] label{font-weight:650!important;color:#426681!important}\n[data-testid="stAlert"]{border-radius:16px!important}\n[data-testid="stCheckbox"]{background:linear-gradient(145deg,#fff,#eaf1f8);padding:15px;border-radius:16px;box-shadow:4px 4px 10px #d5e0eb,-4px -4px 10px white}\n[data-testid="stHorizontalBlock"]{gap:14px!important}\n@media(max-width:520px){.block-container{padding:.6rem .8rem 1.1rem!important;max-width:100%!important}.din-simple-title,.din-title{font-size:21px!important;line-height:1.4!important;margin:12px 0 20px!important}.st-key-intro-logo img{max-width:245px!important;padding:10px}.stButton>button{min-height:50px!important;font-size:16px!important;border-radius:16px!important;padding:10px 12px!important}.st-key-keypad-wrap .stButton>button{min-height:39px!important;padding:5px!important}.din-stepbar{margin-bottom:16px!important}.st-key-test-nav .stButton>button{min-height:45px!important}[data-testid="stHorizontalBlock"]{gap:10px!important}}\n</style>\n', unsafe_allow_html=True)

st.markdown('<style>.screen-logo{width:min(100%,440px);height:300px;margin:25px auto 20px;display:grid;place-items:center;overflow:hidden}.screen-logo img{width:100%;height:auto;max-width:none;transform:scale(1.28);filter:drop-shadow(0 12px 14px #16478122)}.st-key-language-options{max-width:160px;margin:0 auto}.st-key-language-options .stButton>button{width:160px!important;min-height:48px!important;height:48px!important;padding:8px 14px!important;font-size:16px!important}.st-key-intro-action .stButton>button{font-size:19px!important;min-height:60px!important}@media(max-width:520px){.screen-logo{height:255px;width:min(100%,390px);margin:12px auto 18px}.st-key-intro-action{max-width:350px!important}.st-key-intro-action .stButton>button{font-size:17px!important}}</style>', unsafe_allow_html=True)

st.markdown('<style>\n.st-key-shared-profile [data-testid="stSelectbox"]{width:33.333%!important;min-width:0!important}\n.st-key-shared-profile [data-testid="stHorizontalBlock"]{width:50%!important;max-width:none!important;margin-left:0!important;margin-right:0!important}\n.st-key-shared-health [data-testid="stMultiSelect"],.st-key-shared-health [data-testid="stTextInput"]{width:50%!important;min-width:0!important}\n.st-key-shared-health [data-testid="stHorizontalBlock"]{width:33.333%!important;max-width:none!important;margin-left:0!important;margin-right:0!important;gap:6px!important}\n.st-key-shared-profile .stButton>button,.st-key-shared-health .stButton>button{padding:8px 4px!important;white-space:normal!important}\n.st-key-language_back{margin-left:0!important;margin-right:auto!important;width:160px!important}\n@media(max-width:520px){.st-key-shared-profile [data-testid="stSelectbox"] label,.st-key-shared-profile [data-testid="stNumberInput"] label,.st-key-shared-health [data-testid="stMultiSelect"] label{font-size:12px!important}.st-key-shared-health .stButton>button{font-size:12px!important;padding:6px 2px!important;min-height:44px!important}.st-key-shared-profile .stButton>button{font-size:13px!important}.st-key-shared-health [data-testid="stHorizontalBlock"]{gap:4px!important}}\n</style>', unsafe_allow_html=True)

st.markdown('<style>.st-key-language-options{max-width:120px!important}.st-key-language-options .stButton>button{width:120px!important}.st-key-language_back{width:120px!important}.st-key-shared-profile [data-testid="stSelectbox"],.st-key-shared-health [data-testid="stMultiSelect"],.st-key-shared-health [data-testid="stTextInput"]{margin-left:auto!important;margin-right:auto!important}.st-key-shared-profile [data-testid="stHorizontalBlock"]{width:40%!important;margin-left:auto!important;margin-right:auto!important}.st-key-shared-health [data-testid="stHorizontalBlock"]{margin-left:auto!important;margin-right:auto!important}</style>', unsafe_allow_html=True)

st.markdown('<style>.st-key-shared-health [data-testid="stCaptionContainer"]{text-align:center!important;width:100%!important}.st-key-shared-health [data-testid="stCaptionContainer"] p{text-align:center!important}.st-key-language-options{width:80px!important;max-width:80px!important}.st-key-language-options .stButton>button,.st-key-language_back .stButton>button{width:80px!important;min-height:32px!important;height:32px!important;padding:3px 5px!important;font-size:13px!important;border-radius:10px!important}.st-key-language_back{width:80px!important}.st-key-method_tone,.st-key-method_din{width:33.333%!important;margin-left:auto!important;margin-right:auto!important}.st-key-method_tone .stButton>button,.st-key-method_din .stButton>button{width:100%!important;min-height:50px!important;padding:7px 5px!important;white-space:normal!important;font-size:15px!important}</style>', unsafe_allow_html=True)

st.markdown('<style>.st-key-method-options{width:33.333%!important;margin:0 auto!important}.st-key-method-options .st-key-method_tone,.st-key-method-options .st-key-method_din{width:100%!important}</style>', unsafe_allow_html=True)

st.markdown('<style>.st-key-language-options{width:160px!important;max-width:160px!important}.st-key-language-options .stButton>button{width:160px!important}.st-key-keypad-wrap{max-width:240px!important;margin:auto!important}.st-key-keypad-wrap [data-testid="stHorizontalBlock"]{gap:8px!important;max-width:240px!important}.st-key-keypad-wrap .stButton>button{width:62px!important;min-width:62px!important;height:62px!important;min-height:62px!important;max-height:62px!important;border-radius:50%!important;padding:0!important;margin:0 auto!important;font-size:26px!important;line-height:1!important;display:flex!important;align-items:center!important;justify-content:center!important}.st-key-keypad-wrap .stButton>button p{font-size:26px!important;line-height:1!important;margin:0!important}@media(max-width:520px){.st-key-keypad-wrap{max-width:210px!important}.st-key-keypad-wrap .stButton>button{width:54px!important;min-width:54px!important;height:54px!important;min-height:54px!important;max-height:54px!important;font-size:24px!important}.st-key-keypad-wrap .stButton>button p{font-size:24px!important}}</style>', unsafe_allow_html=True)

st.markdown("""
<style>
/* Voice choice: stack options inside the actual handset-width container. */
.stApp .st-key-din-voice {
    width: 100% !important;
    min-width: 0 !important;
    max-width: 100% !important;
}
.stApp .st-key-din-voice [data-testid="stRadio"] {
    width: 100% !important;
    min-width: 0 !important;
}
.stApp .st-key-din-voice [role="radiogroup"] {
    box-sizing: border-box;
    width: min(100%, 240px) !important;
    max-width: 100% !important;
    min-width: 0 !important;
    margin-inline: auto !important;
    display: flex !important;
    flex-direction: column !important;
    flex-wrap: nowrap !important;
    align-items: stretch !important;
    justify-content: flex-start !important;
    gap: 12px !important;
}
.stApp .st-key-din-voice [role="radiogroup"] > * {
    width: 100% !important;
    min-width: 0 !important;
    max-width: 100% !important;
    flex: 0 0 auto !important;
}
.stApp .st-key-din-voice [role="radiogroup"] label {
    box-sizing: border-box;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    width: 100% !important;
    min-width: 0 !important;
    min-height: 38px;
    gap: 8px !important;
    margin: 0 !important;
}
.stApp .st-key-din-voice [role="radiogroup"] label > div {
    min-width: 0 !important;
    margin: 0;
}
.stApp .st-key-din-voice [role="radiogroup"] label > div:first-of-type {
    flex-shrink: 0;
}
.stApp .st-key-din-voice [role="radiogroup"] label :is(p, span) {
    font-size: 20px !important;
    line-height: 1.4 !important;
    white-space: normal !important;
    overflow-wrap: anywhere;
    margin: 0 !important;
}
.stApp .st-key-din-voice div[data-testid="stHorizontalBlock"] {
    width: min(100%, 260px) !important;
    max-width: 100% !important;
    margin-inline: auto !important;
    gap: 12px !important;
}
.st-key-test-nav div[data-testid="stHorizontalBlock"] {
    width: 66.6667% !important;
}
.stApp .st-key-din-voice .stButton > button {
    min-height: 40px !important;
    padding: 4px 6px !important;
    white-space: normal !important;
}
.st-key-test-nav .stButton > button {
    min-height: 38px !important;
    padding: 4px 6px !important;
}
@media (max-width: 520px) {
    .st-key-test-nav .stButton > button {
        min-height: 32px !important;
    }
}
</style>
""", unsafe_allow_html=True)

# Shared preparation; original DIN screens remain in pages.py.
import pages as din_pages
# Hide the visual step bar throughout DIN without modifying its pages or test logic.
din_pages.render_stepbar = lambda *args, **kwargs: None
st.markdown("""
<style>
.stApp .din-title,
.stApp .din-simple-title,
.stApp .tone-result .tone-result-header h1 {
    font-family: "Times New Roman", "Liberation Serif", serif !important;
    font-weight: 900 !important;
    text-transform: uppercase;
    font-size: clamp(1.45rem, 3.4vw, 1.9rem) !important;
    letter-spacing: .04em;
    color: #174777 !important;
    background: linear-gradient(180deg, #10335a 12%, #4a80ad 40%,
        #285987 46%, #123859 63%, #0c2d4f 86%);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
    -webkit-text-stroke: .45px #163e65;
    text-shadow: none !important;
    filter: drop-shadow(0 1px 0 #102f50) drop-shadow(0 1px 1px #102f5040);
}
.stApp .tone-result .tone-result-header h1 {
    font-size: clamp(2.15rem, 5.5vw, 3.15rem) !important;
}
</style>
""", unsafe_allow_html=True)


st.markdown("""
<style>
.stApp .st-key-method-options,
.stApp .shared-profile-title,
.stApp .st-key-shared-profile {
    width: min(100%, 17rem) !important;
    margin-inline: auto !important;
}
.stApp .st-key-method-options .st-key-method_back,
.stApp .st-key-shared-profile :is([data-testid="stSelectbox"],[data-testid="stNumberInput"]) {
    width: 100% !important;
}
.stApp .st-key-method-options .stButton > button {
    width: 100% !important;
    height: 56px !important;
    min-height: 56px !important;
    font-size: 15px !important;
    line-height: 1.2;
    padding: 7px 10px !important;
    white-space: normal !important;
}
.st-key-shared-profile [data-testid="stNumberInput"] [data-baseweb="base-input"],
.st-key-shared-profile [data-testid="stNumberInput"] input {background:transparent !important;}
.st-key-shared-profile [data-testid="stNumberInput"] button {display:none;}
.st-key-shared-profile [data-testid="stNumberInput"] input {appearance:textfield;}
.st-key-shared-profile [data-testid="stNumberInput"] input::-webkit-inner-spin-button {appearance:none;}
.stApp .shared-profile-title {
    width: 100% !important;
    white-space: nowrap !important;
    font-size: clamp(1.1rem, 5.5vw, 1.9rem) !important;
}
.stApp .st-key-shared-profile [data-testid="stHorizontalBlock"] {
    display: grid !important;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    width: 100% !important;
}
.stApp .st-key-shared-profile [data-testid="stColumn"] {
    width: 100% !important;
    min-width: 0 !important;
}
.stApp .st-key-shared-profile [data-testid="stFormSubmitButton"] > button {
    width:100% !important; min-height:48px !important; padding:8px 10px !important;
    border:1px solid white !important; border-radius:18px !important;
    background:linear-gradient(145deg,#fff,#e1eaf4) !important; color:#111 !important;
    box-shadow:6px 6px 14px #c7d4e4,-5px -5px 14px #fff,inset 0 1px 0 white !important;
}
.stApp .st-key-shared-profile .stButton > button {
    width: 100% !important;
    min-height: 56px !important;
    padding: 8px 10px !important;
    white-space: nowrap !important;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
.stApp .block-container {
    padding-top: calc(1rem + 1cm) !important;
}
.stApp .block-container :is(.din-title, .din-simple-title) {
    margin-top: 4px !important;
}
.stApp .screen-logo {
    margin-top: 0 !important;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
/* Exclude style-only Markdown widgets from the vertical layout. */
.stApp :is([data-testid="stElementContainer"], .element-container):has(
    > [data-testid="stMarkdown"] [data-testid="stMarkdownContainer"] > style:only-child
) {
    display: none !important;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
@media (max-width: 820px), (max-height: 650px) {
    .stApp [data-testid="stMain"] {
        overflow-y: auto !important;
    }
    .stApp .block-container {
        overflow: visible !important;
    }
    .stApp :is(.st-key-din-guide, .st-key-din-measurement) {
        min-width: 0 !important;
    }
    .stApp :is(.st-key-din-guide, .st-key-din-measurement) iframe {
        display: block;
        max-width: 100%;
        flex-shrink: 0;
    }
    .stApp :is(.st-key-din-guide, .st-key-din-measurement) iframe[height="1"] {
        overflow: hidden;
    }
    .stApp :is(.st-key-din-instruction, .st-key-test-nav) [data-testid="stHorizontalBlock"] {
        display: grid !important;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        width: 100% !important;
    }
    .stApp :is(.st-key-din-instruction, .st-key-test-nav) [data-testid="stColumn"] {
        min-width: 0 !important;
        width: 100% !important;
    }
}
@media (max-width: 820px) and (max-height: 650px) {
    .stApp .block-container:has(:is(.st-key-din-guide, .st-key-din-measurement, .st-key-tone-player:has(iframe[data-tone-view]))) {
        padding-top: .4rem !important;
        padding-bottom: .5rem !important;
    }
    .stApp :is(.st-key-din-guide, .st-key-din-measurement) [data-testid="stVerticalBlock"] {
        gap: 4px !important;
    }
    .st-key-din-measurement :is([data-testid="stElementContainer"], .element-container):has(
        [data-testid="stMarkdownContainer"] > div:only-child:is([style="height:1px"], [style="height:2px"])
    ) {
        display: none !important;
    }
    .st-key-din-measurement div[data-testid="stProgress"] {
        margin-top: 0;
    }
    .st-key-din-measurement .din-keypad-display {
        height: 30px !important;
        margin-bottom: 0 !important;
    }
}
</style>
""", unsafe_allow_html=True)

# Both tests share the headphone confirmation controls.
headphone_art = Path(__file__).resolve().parent / "player_tone_mobile_v10" / "headphone-candy.webp"
headphone_art_url = base64.b64encode(headphone_art.read_bytes()).decode("ascii")
headphone_css = (Path(__file__).resolve().parent / "styles" / "headphone_confirmation.css").read_text(encoding="utf-8")
st.markdown(
    "<style>" + headphone_css.replace("HEADPHONE_CANDY_IMAGE", headphone_art_url) + "</style>",
    unsafe_allow_html=True,
)

st.markdown("""
<style>
.stApp .stButton > button,
.stApp .stButton > button :is(p, span) {
    color: #000 !important;
    text-shadow: none !important;
    -webkit-text-stroke: 0 !important;
}
.stApp .stButton > button,
.stApp .stButton > button :is(p, span) {
    font-weight: 500 !important;
}
.stApp .st-key-keypad-wrap .stButton > button,
.stApp .st-key-keypad-wrap .stButton > button :is(p, span) {
    font-weight: 850 !important;
}
.stApp .stButton > button[kind="primary"] {
    background: linear-gradient(145deg, #fff, #e1eaf4) !important;
}
.stApp .st-key-health-options button[kind="primary"] {
    outline: 2px solid #494349;
    outline-offset: 1px;
}
@media (max-width: 640px), (max-height: 650px) {
 .stApp .block-container:has(:is(.st-key-pt-measurement,.review-figure,.tone-result,.st-key-result-action,.st-key-shared-health)){
   padding-top:.5rem!important; padding-bottom:.7rem!important; max-width:100%!important;
 }
 .stApp .st-key-shared-health [data-testid="stVerticalBlock"] { gap:5px!important; }
 .stApp .st-key-health-options button {min-height:40px!important;height:auto!important;padding:5px 8px!important;}
 .stApp .st-key-health-panel {max-width:100%!important;}
 .stApp .block-container:has(.st-key-result-action) .din-card {padding:4px!important;margin:0!important;}
 .stApp .block-container:has(.st-key-result-action) .din-title {margin:2px auto!important;font-size:21px!important;}
 .stApp .st-key-result-action [data-testid="stHorizontalBlock"] {display:grid!important;grid-template-columns:1fr 1.5fr;width:100%!important;}
 .stApp .st-key-result-action [data-testid="stColumn"] {min-width:0;width:100%!important;}
 .stApp .block-container:has(:is(.tone-result,.st-key-result-action)) {overflow:visible!important;}
 .stApp [data-testid="stMain"]:has(:is(.tone-result,.st-key-result-action,.st-key-health-panel)) {overflow-y:auto!important;}
}
/* Align DIN navigation to the keypad for each screen. */
.stApp .st-key-din-instruction-adult {
    width:min(100%,280px)!important; max-width:280px!important; margin-inline:auto!important;
}
.stApp .st-key-din-measurement:has(.st-key-keypad-wrap) {--adult-keypad-width:240px;}
@media (max-width:600px) {
    .stApp .st-key-din-measurement:has(.st-key-keypad-wrap) {--adult-keypad-width:210px;}
}
.stApp .st-key-din-measurement:has(.st-key-keypad-wrap) :is(.st-key-test-nav,.st-key-keypad-wrap) {
    width:min(100%,var(--adult-keypad-width))!important;max-width:var(--adult-keypad-width)!important;margin-inline:auto!important;
}
.stApp .st-key-keypad-wrap [data-testid="stColumn"]:first-child button {margin-left:0!important;}
.stApp .st-key-keypad-wrap [data-testid="stColumn"]:last-child button {margin-right:0!important;}
.stApp :is(.st-key-din-instruction-adult,.st-key-din-instruction,.st-key-test-nav) [data-testid="stHorizontalBlock"] {
    display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:6px!important;width:100%!important;
}
.stApp :is(.st-key-din-instruction-adult,.st-key-din-instruction,.st-key-test-nav) [data-testid="stColumn"] {
    width:100%!important;min-width:0!important;padding:0!important;
}
.stApp :is(.st-key-din-instruction-adult,.st-key-din-instruction,.st-key-test-nav) [data-testid="stColumn"] .stButton > button {
    width:100%!important; min-width:0!important;max-width:none!important;min-height:44px!important;height:44px!important;max-height:44px!important;padding:4px!important;
}
/* The outgoing screen stays opaque until the incoming screen can be painted. */
.st-key-screen-deck { gap: 0 !important; }
.st-key-screen-deck [data-stale="true"] {
    opacity: 1 !important;
    transition: none !important;
}
.stApp:has(.st-key-tone-player iframe[data-tone-view]) .st-key-pt-headphone-confirmation {
    display: none !important;
}
.stApp .st-key-keypad-wrap .st-key-din_erase .stButton > button p {
    font-weight: 950 !important;
}
.st-key-din-measurement .din-keypad-display {
    box-sizing: border-box;
    position: relative;
    z-index: 1;
    min-height: 34px;
    margin-bottom: 12px !important;
    border-color: #a8bdd1 !important;
    background: #fff !important;
}
.st-key-pt-measurement:has(.st-key-pt-headphone-confirmation)
.st-key-tone-player:not(:has(iframe[data-tone-view])) {
    position: absolute !important;
    width: 100%;
    visibility: hidden;
    pointer-events: none;
}
@media (max-width: 600px), (max-width: 950px) and (max-height: 600px) and (pointer: coarse) {
    .stApp .st-key-tone-player iframe[data-tone-view="loading"] {
        position: fixed !important;
        inset: 0 !important;
        z-index: 1000;
        width: 100% !important;
        height: 100vh !important;
        height: 100dvh !important;
    }
}
@media (max-width: 820px) and (max-height: 650px) {
    .stApp .block-container:has(.st-key-tone-player iframe[data-tone-view]) {
        padding-top: 0 !important;
        padding-bottom: 0 !important;
    }
    .stApp :is(.st-key-tone-player, .st-key-pt-measurement) {
        min-width: 0 !important;
    }
    .stApp .st-key-tone-player iframe {
        display: block;
        max-width: 100%;
        flex-shrink: 0;
    }
}
</style>
""", unsafe_allow_html=True)


def render_child_button_style():
    from child_mode import uses_child_interface

    if uses_child_interface(st.session_state.get('age')):
        css_path = Path(__file__).resolve().parent / 'player_tone_mobile_v10' / 'candy_buttons.css'
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def current_screen():
    if stage != 7:
        return ("shared", stage, bool(st.session_state.get("method_headphones_ready")) if stage == 6 else None)
    if st.session_state.get("measurement_mode") == "pure_tone":
        if st.session_state.get("pt_result_ready"):
            return ("tone", "result" if st.session_state.get("pt_show_result") else "review")
        # Headphone confirmation and the preloaded player share a mounted iframe.
        return ("tone", "player")
    page = st.session_state.page
    if page == 9 and not st.session_state.get("trial1_started", False):
        return ("din", "countdown")
    return ("din", page)


# Streamlit retains children when it replaces a container at the same position.
# Alternate positions on navigation. Widget updates on one screen keep their position.
screen = current_screen()
if screen != st.session_state.get("_visible_screen"):
    st.session_state["_visible_screen"] = screen
    st.session_state["_screen_slot"] = 1 - st.session_state.get("_screen_slot", 1)
slot = st.session_state["_screen_slot"]
current = f".st-key-screen-slot-{slot}"
previous = f".st-key-screen-slot-{1 - slot}"
paintable = (":is(button, input, select, textarea, img, svg, iframe[data-tone-view], iframe[data-method-ready], "
             ".din-simple-title, .din-title, .din-countdown, [role=alert], "
             "[data-testid=stMarkdownContainer] p, h1, h2, h3)")
# Mount the active screen immediately; never require content inside an iframe
# to become ready before making the active screen visible.
st.markdown(f"""<style>
    {current} {{visibility:visible!important;pointer-events:auto!important;}}
    {previous} {{display:none!important;pointer-events:none!important;}}
</style>""", unsafe_allow_html=True)
st.markdown("""
<style>
/* Keep each screen and its controls in the same scrollable viewport. */
.stApp [data-testid="stMain"] .block-container:has(.st-key-screen-deck) {
    width: 100% !important;
    max-width: none !important;
    padding: 0 !important;
    margin: 0 auto !important;
}
.stApp .st-key-screen-deck {
    box-sizing: border-box;
    position: relative;
    width: 100% !important;
    min-width: 0;
    --screen-height: 100vh;
    --screen-height: 100dvh;
    flex: none !important;
    height: var(--screen-height) !important;
    min-height: var(--screen-height) !important;
    max-height: var(--screen-height) !important;
    justify-content: safe center;
    padding: max(8px, env(safe-area-inset-top)) max(12px, env(safe-area-inset-right))
             max(12px, env(safe-area-inset-bottom)) max(12px, env(safe-area-inset-left));
    overflow: auto !important;
    overscroll-behavior: contain;
    contain: layout paint;
}
.stApp .st-key-screen-deck :is(.st-key-screen-slot-0, .st-key-screen-slot-1) {
    flex: 0 0 auto;
    min-width: 0;
    width: 100%;
    margin-block: auto;
}
.st-key-screen-deck :is([data-testid="stColumn"], .stButton, [data-testid="stFormSubmitButton"]) {
    min-width: 0;
    max-width: 100%;
}
.st-key-screen-deck iframe {max-width: 100%;}
.stApp .st-key-screen-deck iframe[data-tone-view="loading"] {max-height: 100% !important;}

/* Desktop uses the same single-column proportions as the handset. */
@media (min-width: 701px) and (pointer: fine), (min-width: 960px) {
    .stApp [data-testid="stMain"] .block-container:has(.st-key-screen-deck) {
        padding: 12px !important;
    }
    .stApp .st-key-screen-deck {
        width: min(414px, 100%) !important;
        --screen-height: min(810px, calc(100vh - 24px));
        --screen-height: min(810px, calc(100dvh - 24px));
        margin-inline: auto;
        margin-block: max(0px, calc((100dvh - 834px) / 2));
        padding: 18px 14px;
        border: 6px solid #294862;
        border-radius: 34px;
        background: linear-gradient(155deg, #f6faff, #e9f0f8);
        box-shadow: 0 0 0 1px #a7bed0, 0 10px 26px #20446529;
        scrollbar-width: thin;
        scrollbar-color: #a4b8c9 transparent;
    }
    .stApp .st-key-screen-deck .tone-result-grid {grid-template-columns: minmax(0, 1fr);}
}
</style>
""", unsafe_allow_html=True)

with st.container(key="screen-deck"):
    screens = [st.container(key=f"screen-slot-{i}") for i in range(2)]

if stage in (7, 8, 9):
    mode = st.session_state.get('measurement_mode')
    if (mode == 'din' and st.session_state.page != 11) or (
        mode == 'pure_tone' and (
            stage != 7 or st.session_state.get('pt_result_ready')
        )
    ):
        render_child_button_style()
if stage == 5 or (stage == 7 and st.session_state.get('measurement_mode') == 'din' and st.session_state.page != 11):
    st.markdown('<style>.din-volume-instruction,.din-test-instruction{margin-top:0!important}.din-simple-title{margin-top:0!important}</style>', unsafe_allow_html=True)
def next_stage(n):
    st.session_state.screen_stage = n
    st.rerun()
def measurement_completed(method, button_key):
    with st.container(key='measurement-completed'):
        st.markdown('<div class="din-simple-title">ĐÃ HOÀN TẤT BÀI ĐO</div>',
                    unsafe_allow_html=True)
        st.write(f'Bạn đã hoàn tất {method}. Bấm **Xem kết quả** để đọc kết quả.')
        return st.button('Xem kết quả', key=button_key, type='primary', use_container_width=True)


with screens[slot]:
    if stage == 8:
        from screening_results import question_after_din
        question_after_din()
        st.stop()
    if stage == 9:
        st.markdown('<div class="din-simple-title">ĐÃ KẾT THÚC ĐO SÀNG LỌC</div>', unsafe_allow_html=True)
        st.write('Cảm ơn bạn đã thực hiện kiểm tra.')
        if st.button('Về trang đầu', key='finished_home', use_container_width=True):
            st.session_state.measurement_mode = 'home'
            next_stage(1)
        st.stop()
    if stage == 1:
        from core import LOGO_FILE
        if LOGO_FILE.exists():
            import base64
            logo_url = 'data:image/png;base64,' + base64.b64encode(LOGO_FILE.read_bytes()).decode()
            st.markdown('<div class="screen-logo"><img src="'+logo_url+'" alt="Biểu tượng ứng dụng"></div>', unsafe_allow_html=True)
        with st.container(key='intro-action'):
            if st.button('ĐO SÀNG LỌC SỨC NGHE', type='primary', use_container_width=True):
                din_pages.cleanup_old_trial_audio()
                st.session_state.clear()
                next_stage(3)
        st.stop()
    if stage in (3, 4):
        if stage == 3:
            st.session_state.method_headphones_ready = False
            st.markdown('<div class="din-simple-title shared-profile-title">THÔNG TIN CHUNG</div>', unsafe_allow_html=True)
        with st.container(key='shared-profile' if stage == 3 else 'shared-health'):
            if stage == 3:
                page_2_profile(navigate=lambda n: next_stage({1: 1, 3: 4}[n]))
            else:
                page_3_health(navigate=lambda n: next_stage({2: 3, 4: 5}[n]))
        st.stop()
    if stage == 5:
        page_2_environment(navigate=lambda n: next_stage({3: 4, 5: 6}[n]))
        st.stop()

    if stage == 6:
        from streamlit.components.v1 import declare_component
        from child_mode import uses_child_interface
        from screening_results import start_tone

        entry = declare_component("method_entry", path=str(Path(__file__).resolve().parent / "method_entry"))
        def select_method(method):
            if method == "pure_tone":
                start_tone(rerun=False)
            else:
                st.session_state.measurement_mode = "din"
                st.session_state.page = 11
            st.session_state.screen_stage = 7

        if st.session_state.get("method_headphones_ready", False):
            with st.container(key="method-options"):
                st.markdown("""<style>
                    .stApp .st-key-method-options {width:min(100%,17rem)!important;margin-inline:auto}
                    .stApp .st-key-method-options h2 {text-align:center;font:700 clamp(21px,5vw,26px)/1.25 system-ui;color:#111}
                    .stApp .st-key-method-options .stButton button {width:100%!important;min-height:48px!important;color:#111!important}
                </style><h2>PHƯƠNG PHÁP ĐO</h2>""", unsafe_allow_html=True)
                st.button("Sàng lọc bằng đơn âm", key="choose-tone", on_click=select_method,
                          args=("pure_tone",), use_container_width=True)
                st.button("Sàng lọc bằng chữ số/ Tiếng ồn", key="choose-din", on_click=select_method,
                          args=("din",), use_container_width=True)
                st.button("Quay lại", key="choose-back", on_click=st.session_state.update,
                          args=({"screen_stage": 5},), use_container_width=True)
        else:
            visit = st.session_state.get("method_visit", 0)
            child_entry = uses_child_interface(st.session_state.get("age"))
            action = entry(child=child_entry, key=f"headphone_entry_{int(child_entry)}_{visit}", default=None)
            if action in ("back", "confirmed"):
                st.session_state.method_visit = visit + 1
                if action == "back":
                    next_stage(5)
                st.session_state.method_headphones_ready = True
                st.rerun()
        st.stop()
    if st.session_state.get('measurement_mode') == 'pure_tone':
        from pure_tone import render_pure_tone
        if st.session_state.get('pt_result_ready') and not st.session_state.get('pt_show_result'):
            from child_mode import uses_child_interface
            if uses_child_interface(st.session_state.get('age')):
                from screening_results import child_tone_review
                show_result = child_tone_review(st.session_state.get('pt_rows', []))
            else:
                show_result = measurement_completed('bài đo đơn âm', 'pt_open_conclusion')
            if show_result:
                st.session_state.pt_show_result = True
                st.rerun()
            st.stop()
        @st.fragment
        def tone_measurement():
            with st.container(key='pt-measurement'):
                render_pure_tone()
            if st.session_state.pop('pt_back_requested', False):
                next_stage(6)

        tone_measurement()
        st.stop()
    if st.session_state.page == 1:
        # Original DIN repeat action resets its state and routes here.
        # Return to the common application landing screen instead of DIN's old intro.
        st.session_state.measurement_mode = 'home'
        next_stage(1)

    if st.session_state.page == 11:
        with st.container(key='din-language-screen'):
            st.markdown('<style>.st-key-din_language_choice [data-testid="stMarkdownContainer"] p,.st-key-din_language_choice label{font-size:20px!important;line-height:1.5!important}.st-key-din_language_choice [role="radiogroup"]{gap:.6rem!important}</style>', unsafe_allow_html=True)
            st.markdown('<div class="din-simple-title">CHỌN NGÔN NGỮ</div>',
                        unsafe_allow_html=True)
            languages = ['Tiếng Việt', 'Tiếng Quảng Đông', 'Tiếng Chăm', 'Tiếng Khmer (Vĩnh Long)']
            language = st.radio('Ngôn ngữ', languages, index=languages.index(st.session_state.get('din_language', 'Tiếng Việt')), key='din_language_choice')
            back, forward = st.columns(2)
            if back.button('Quay lại', key='din_language_back', use_container_width=True):
                next_stage(6)
            if forward.button('Tiếp tục', key='din_language_next', use_container_width=True):
                from core import voice_asset_errors, reset_test_state
                voice = {'Tiếng Chăm': 'Giọng Chăm', 'Tiếng Quảng Đông': 'Giọng Quảng Đông',
                         'Tiếng Khmer (Vĩnh Long)': 'Giọng Khmer (Vĩnh Long)'}.get(language)
                if language == 'Tiếng Việt':
                    voice = st.session_state.get('vietnamese_voice', 'Giọng Miền Bắc')
                errors = voice_asset_errors(voice)
                if errors:
                    st.error('Không thể bắt đầu DIN: ' + ' '.join(errors))
                else:
                    din_pages.cleanup_old_trial_audio()
                    reset_test_state(st)
                    st.session_state.din_language = language
                    st.session_state.selected_voice = voice
                    st.session_state.voice = voice
                    st.session_state.page = 6
                    st.rerun()
        render_child_button_style()
        st.stop()

    if st.session_state.page == 4:
        # The DIN back button returns to the shared environment screen.
        next_stage(5)

    page = st.session_state.page

    if page == 1:
        page_1_intro()
    elif page == 2:
        page_2_profile()
    elif page == 3:
        page_3_health()
    elif page == 4:
        page_2_environment()
    elif page == 5:
        din_pages.go_to(11)
    elif page == 6:
        page_4_volume_setup()
    elif page == 7:
        with st.container(key='din-voice'):
            page_5_choose_voice()
    elif page == 8:
        with st.container(key='din-guide'):
            page_6_instruction()
    elif page == 9:
        with st.container(key='din-measurement'):
            page_7_main_test()
    elif page == 10:
        page_8_result()
    elif page == 12:
        if measurement_completed('bài đo sàng lọc bằng chữ số/ tiếng ồn', 'din_open_conclusion'):
            st.session_state.page = 10
            st.rerun()

