import base64
import os
import logging
import time
import uuid
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from child_mode import uses_child_interface

from core import (
    TOTAL_TRIALS,
    voice_asset_errors,
    SUPPLEMENTAL_GAIN_DB,
    LOGO_FILE,
    get_voice_sample_playlist,
    generate_3_digits,
    check_2_of_3,
    update_snr,
    calculate_final_snr,
    get_reversal_points,
    reset_test_state,
    mix_trial_audio,
)


candy_keypad = components.declare_component(
    "din_candy", path=str(Path(__file__).resolve().parent / "din_candy")
)


PROVINCES = [
    "An Giang", "Bắc Ninh", "Cà Mau", "Cao Bằng", "Cần Thơ", "Đà Nẵng",
    "Đắk Lắk", "Điện Biên", "Đồng Nai", "Đồng Tháp", "Gia Lai", "Hà Nội",
    "Hà Tĩnh", "Hải Phòng", "Huế", "Hưng Yên", "Khánh Hòa", "Lai Châu",
    "Lâm Đồng", "Lạng Sơn", "Lào Cai", "Nghệ An", "Ninh Bình", "Phú Thọ",
    "Quảng Ngãi", "Quảng Ninh", "Quảng Trị", "Sơn La", "Tây Ninh",
    "Thái Nguyên", "Thanh Hóa", "TP. Hồ Chí Minh", "Tuyên Quang", "Vĩnh Long",
]


def go_to(page_number: int):
    if st.session_state.get('din_language', 'Tiếng Việt') != 'Tiếng Việt':
        if page_number == 7:
            if st.session_state.page == 8:
                page_number = 6
            else:
                cleanup_old_trial_audio()
                reset_test_state(st)
                st.session_state['test_run_id'] = uuid.uuid4().hex
                page_number = 8
    if page_number == 4 and st.session_state.get('measurement_mode') == 'din':
        page_number = 11
    st.session_state.page = page_number
    st.rerun()


def render_stepbar(step):
    parts = []
    for number in range(1, 10):
        state = "active" if number == step else "done" if number < step else ""
        parts.append(f'<div class="din-step-node color-{number} {state}">{number}</div>')
        if number < 9:
            line_state = "done" if number < step else ""
            parts.append(f'<div class="din-step-line {line_state}"></div>')
    st.markdown(
        f'<div class="din-stepbar">{"".join(parts)}</div>',
        unsafe_allow_html=True,
    )


def add_digit(d):
    current = st.session_state.get("typed_digits", "")
    if len(current) < 3:
        st.session_state["typed_digits"] = current + str(d)


def backspace_digit():
    current = st.session_state.get("typed_digits", "")
    st.session_state["typed_digits"] = current[:-1]


def clear_digits():
    st.session_state["typed_digits"] = ""


def cleanup_old_trial_audio():
    old_path = st.session_state.get("trial_audio_path")
    if old_path and os.path.exists(old_path):
        try:
            os.remove(old_path)
        except Exception:
            pass
    st.session_state["trial_audio_path"] = None


def file_to_data_url(file_path):
    path = Path(file_path)
    if not path.exists():
        return None

    suffix = path.suffix.lower()
    mime = "audio/mpeg" if suffix == ".mp3" else "audio/wav"
    data = base64.b64encode(path.read_bytes()).decode()
    return f"data:{mime};base64,{data}"


def render_continuous_audio_player(audio_files):
    data_urls = []
    for file_path in audio_files:
        url = file_to_data_url(file_path)
        if url:
            data_urls.append(url)

    if not data_urls:
        st.error("Không đọc được file âm thanh để nghe thử.")
        return

    js_array = "[" + ",".join([f'"{u}"' for u in data_urls]) + "]"

    child_volume = uses_child_interface(st.session_state.get("age"))
    volume_theme = ""
    if child_volume:
        css_path = Path(__file__).resolve().parent / "player_tone_mobile_v10" / "candy_buttons.css"
        volume_theme = f"<style>{css_path.read_text(encoding='utf-8')}</style>"
    volume_class = "child-volume" if child_volume else "adult-volume"

    html = f"""
    {volume_theme}
    <style>
        body {{margin:0;}}
        .volume-play {{ background: linear-gradient(145deg,#fff,#e1eaf4) !important;
    border: 1px solid #fff !important;
    border-radius: 18px !important;
    box-shadow: 6px 6px 14px #c7d4e4, -5px -5px 14px #fff, inset 0 1px 0 #ffffffcc !important;
    color: #111 !important;
    font-weight: 500 !important; }}
        .adult-volume button, .adult-volume .volume-play {{ background: linear-gradient(145deg,#fff,#e1eaf4) !important; color:#000 !important; border:1px solid white !important; box-shadow:3px 4px 8px #c7d4e4; }}
        .child-volume button:not(.volume-play) {{
            --control-surface: linear-gradient(145deg,#ffb5b5,#e85151);
            background: var(--control-surface) !important;
            border: 1px solid #fff !important;
            border-radius: 14px !important;
            box-shadow: 2px 3px 6px #713a3a30 !important;
        }}
    </style>
    <div class="{volume_class}" style="max-width:760px;margin:0 auto;text-align:center;font-family:Arial,sans-serif;">
        <audio id="player"></audio>

        <div style="display:flex;align-items:center;justify-content:center;gap:10px;margin-top:4px;">
            <button onclick="decreaseVolume()" style="
                width:42px;height:42px;border:none;border-radius:50%;
                background:#e8f1ff;font-size:20px;cursor:pointer;">
                🔉
            </button>

            <button class="volume-play" onclick="startPlayback()" style="
                min-width:140px;height:38px;border:none;border-radius:10px;
                background:#aedfff;color:#000;font-size:15px;font-weight:500;cursor:pointer;">
                Phát nghe thử
            </button>

            <button onclick="increaseVolume()" style="
                width:42px;height:42px;border:none;border-radius:50%;
                background:#e8f1ff;font-size:20px;cursor:pointer;">
                🔊
            </button>
        </div>

        <div id="volumeText" style="margin-top:3px;font-size:14px;font-weight:600;">
            Âm lượng hiện tại: 50%
        </div>
    </div>

    <script>
        const playlist = {js_array};
        const player = document.getElementById("player");
        const text = document.getElementById("volumeText");
        let currentIndex = 0;
        let started = false;

        const volumeKey = "din_playback_volume_v1";
        try {{
            const saved = sessionStorage.getItem(volumeKey);
            const value = saved === null ? 0.5 : Number(saved);
            player.volume = Number.isFinite(value) && value >= 0 && value <= 1 ? value : 0.5;
            sessionStorage.setItem(volumeKey, String(player.volume));
        }} catch (error) {{
            text.innerText = "Không lưu được âm lượng. Vui lòng cho phép lưu trữ của trình duyệt trước khi đo.";
            document.querySelectorAll("button").forEach(button => button.disabled = true);
            throw error;
        }}

        function updateDisplay() {{
            try {{
                sessionStorage.setItem(volumeKey, String(player.volume));
            }} catch (error) {{
                player.pause();
                text.innerText = "Không lưu được âm lượng. Vui lòng tải lại trang nghe thử.";
                return;
            }}
            const percent = Math.round(player.volume * 100);
            text.innerText = "Âm lượng hiện tại: " + percent + "%";
        }}

        function loadTrack(index) {{
            player.src = playlist[index];
            player.load();
        }}

        function startPlayback() {{
            if (playlist.length === 0) return;
            if (!started) {{
                started = true;
                currentIndex = 0;
                loadTrack(currentIndex);
            }}
            player.play();
            updateDisplay();
        }}

        function decreaseVolume() {{
            if (!started) startPlayback();
            player.volume = Math.max(0, player.volume - 0.05);
            updateDisplay();
        }}

        function increaseVolume() {{
            if (!started) startPlayback();
            player.volume = Math.min(1, player.volume + 0.05);
            updateDisplay();
        }}

        player.addEventListener("ended", function() {{
            if (playlist.length === 0) return;
            currentIndex = (currentIndex + 1) % playlist.length;
            loadTrack(currentIndex);
            player.play();
        }});

        updateDisplay();
    </script>
    """
    components.html(html, height=144)


def render_hidden_autoplay_audio(audio_path, trial_number, run_id):
    audio_url = file_to_data_url(audio_path)
    if not audio_url:
        st.error("Không đọc được file âm thanh lượt đo.")
        return

    play_key = f"din_{run_id}_trial_{trial_number}"

    html = f"""
    <audio id="trialAudio" preload="auto" style="display:none;">
        <source src="{audio_url}" type="audio/wav">
    </audio>

    <script>
        const audio = document.getElementById("trialAudio");
        const playKey = "{play_key}";

        function setPlayerHeight(height) {{
            const frame = window.frameElement;
            if (!frame) return;
            const container = frame.closest('[data-testid="stElementContainer"], .element-container');
            frame.style.height = height + "px";
            if (container) container.style.height = height + "px";
        }}

        let volumeReady = false;
        try {{
            const saved = sessionStorage.getItem("din_playback_volume_v1");
            const value = saved === null ? NaN : Number(saved);
            if (Number.isFinite(value) && value >= 0 && value <= 1) {{
                audio.volume = value;
                volumeReady = true;
            }}
        }} catch (error) {{}}
        if (!volumeReady) {{
            const message = document.createElement("div");
            message.textContent = "Chưa lưu được mức âm lượng. Vui lòng quay lại trang nghe thử để thiết lập trước khi đo.";
            message.style.cssText = "font:14px Arial;color:#a12424";
            document.body.appendChild(message);
            setPlayerHeight(message.offsetHeight + 20);
        }}

        function playOnce() {{
            if (!volumeReady) return;
            if (sessionStorage.getItem(playKey) === "1") return;
            audio.currentTime = 0;
            audio.play().then(() => {{
                sessionStorage.setItem(playKey, "1");
                if (retry.hidden) return;
                retry.hidden = true;
                setPlayerHeight(1);
            }}).catch(() => {{
                retry.hidden = false;
                setPlayerHeight(retry.offsetHeight + 20);
            }});
        }}

        const retry = document.createElement("button");
        retry.textContent = "Bấm để phát âm thanh của lượt này";
        retry.style.cssText = "font:16px Arial;padding:6px 10px";
        retry.hidden = true;
        retry.addEventListener("click", playOnce);
        document.body.appendChild(retry);

        if (volumeReady && sessionStorage.getItem(playKey) !== "1") {{
            setTimeout(playOnce, 150);
        }}
    </script>
    """
    components.html(html, height=1)


def page_1_intro():
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    if LOGO_FILE.exists():
        with st.container(key="intro-logo"):
            st.image(str(LOGO_FILE), width=420)
    else:
        st.error(f"Không tìm thấy logo tại: {LOGO_FILE}")

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    with st.container(key="intro-action"):
        if st.button("Bắt đầu kiểm tra", type="primary", use_container_width=True):
            go_to(2)


def page_2_profile(navigate=go_to):
    render_stepbar(1)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    st.markdown(
        """<style>
        .st-key-shared-profile [data-testid="InputInstructions"] {display:none!important}
        .stApp .st-key-profile_age {width:100%!important; margin-inline:auto!important}
        .stApp .st-key-profile_age [data-baseweb="input"] {
            min-height:48px!important; border:1px solid #d5e2ef!important;
            border-radius:15px!important; background:#f4f8fd!important;
            box-shadow:inset 3px 3px 7px #dce6f0,inset -3px -3px 7px #fff!important;
        }
        .stApp .st-key-profile_age [data-baseweb="base-input"],
        .stApp .st-key-profile_age input {
            background:transparent!important; border:0!important; box-shadow:none!important;
            min-height:0!important;
        }
        .stApp .st-key-profile_age label {font-weight:650!important;color:#426681!important}
        @media(max-width:520px){.stApp .st-key-profile_age label {font-size:12px!important}}
        </style>""",
        unsafe_allow_html=True,
    )
    with st.form("profile_entry", border=False, enter_to_submit=False):
        gender_options = ["Chọn giới tính", "Nam", "Nữ"]
        current_gender = st.session_state.get("gender", "")
        gender_index = gender_options.index(current_gender) if current_gender in gender_options else 0
        gender = st.selectbox("Giới tính", gender_options, index=gender_index)

        age_text = st.text_input("Tuổi", value=str(st.session_state.get("age") or ""),
                                 placeholder="Nhập tuổi", key="profile_age", max_chars=3,
                                 autocomplete="off")


        province_options = ["Chọn tỉnh/thành phố"] + PROVINCES
        current_province = st.session_state.get("province", "")
        province_index = province_options.index(current_province) if current_province in province_options else 0
        province = st.selectbox("Nơi ở hiện tại", province_options, index=province_index)

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            if st.form_submit_button("Quay lại", use_container_width=True):
                navigate(1)
        with c2:
            if st.form_submit_button("Tiếp tục", use_container_width=True):
                age = int(age_text) if age_text.isascii() and age_text.isdecimal() else None
                if gender == gender_options[0] or age is None or not 10 <= age <= 120 or province == province_options[0]:
                    st.warning("Vui lòng nhập tuổi từ 10 đến 120 và chọn đầy đủ giới tính, nơi ở.")
                else:
                    st.session_state["gender"] = gender
                    st.session_state["age"] = age
                    st.session_state["province"] = province
                    navigate(3)


def page_3_health(navigate=go_to):
    st.markdown(
        """
        <style>
        .block-container{padding-top:.55rem !important;padding-bottom:.75rem !important;}
        .din-stepbar{margin-bottom:22px !important;padding-top:8px !important;padding-bottom:8px !important;}
        .stApp .st-key-health-panel {
            width:max-content !important; max-width:100%; margin-inline:auto;
        }
        .stApp .st-key-health-panel .din-simple-title {
            font-size:clamp(20px, 5.8vw, 26px) !important;
            margin:0 0 8px !important; line-height:1.3 !important;
        }
        .stApp .st-key-health-panel .st-key-health-options {
            padding-top:24px !important; gap:10px !important;
        }
        .stApp .st-key-health-panel .st-key-health-options [data-testid="stVerticalBlock"] {gap:10px !important;}
        .stApp .st-key-health-panel .stButton > button {
            width:100% !important; height:44px !important; min-height:44px !important;
            border-radius:16px !important; padding:4px 8px !important;
        }
        .stApp .st-key-health-panel .stButton > button p {font-size:16px !important; font-weight:500 !important;}
        .stApp .st-key-health-content {contain:inline-size; width:100% !important;}
        .stApp .st-key-health-content [data-testid="stHorizontalBlock"] {
            display:grid !important; grid-template-columns:repeat(2,minmax(0,1fr));
            width:100% !important; gap:10px !important;
        }
        .stApp .st-key-health-content [data-testid="stColumn"] {
            width:100% !important; min-width:0 !important;
        }
        .stApp .st-key-health-panel [data-testid="stCaptionContainer"] {
            text-align:center; margin-top:5px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    render_stepbar(2)
    with st.container(key="health-panel"):
        st.markdown('<div class="din-simple-title">Tình trạng sức khỏe</div>', unsafe_allow_html=True)
        with st.container(key="health-content"):
            no_condition = "Không có bệnh lý kèm theo"
            declined = "Không đồng ý cung cấp thông tin"
            saved_conditions = st.session_state.get("health_conditions", [])
            choices = (
                ("none", "Không có bệnh lý"),
                ("conditions", "Có bệnh lý"),
                ("declined", "Không cung cấp"),
            )
            if "health_status_selection" not in st.session_state:
                if no_condition in saved_conditions:
                    st.session_state.health_status_selection = "none"
                elif declined in saved_conditions or "Không rõ/không muốn cung cấp" in saved_conditions:
                    st.session_state.health_status_selection = "declined"
                elif saved_conditions:
                    st.session_state.health_status_selection = "conditions"

            def choose_health_status(choice):
                st.session_state.health_status_selection = choice

            choice = st.session_state.get("health_status_selection")
            with st.container(key="health-options"):
                for option, label in choices:
                    st.button(
                        label, key=f"health_status_{option}", on_click=choose_health_status,
                        args=(option,), use_container_width=True,
                        type="primary" if choice == option else "secondary",
                    )

            details = ""
            if choice == "conditions":
                saved_details = st.session_state.get("other_condition", "")
                if "Bệnh lý khác" in saved_conditions:
                    saved_details = ", ".join(
                        saved_details if condition == "Bệnh lý khác" else condition
                        for condition in saved_conditions
                    )
                elif not saved_details:
                    saved_details = ", ".join(saved_conditions)
                guidance = "Vui lòng nhập thông tin các bệnh lý kèm theo vào đây"
                details = st.text_area(guidance, value=saved_details, height=68).strip()

            st.caption("Thông tin này không được dùng để chẩn đoán bệnh.")
            c1, c2 = st.columns(2, gap="medium")
            with c1:
                if st.button("Quay lại", use_container_width=True):
                    navigate(2)
            with c2:
                if st.button("Tiếp tục", type="primary", use_container_width=True):
                    if not choice:
                        st.warning("Vui lòng chọn một mục về tình trạng sức khỏe.")
                    elif choice == "conditions" and not details:
                        st.warning("Vui lòng nhập thông tin các bệnh lý kèm theo.")
                    else:
                        status = {"none": no_condition, "conditions": details, "declined": declined}
                        st.session_state["health_conditions"] = [status[choice]]
                        st.session_state["other_condition"] = ""
                        navigate(4)


def page_2_environment(navigate=go_to):
    render_stepbar(3)

    st.markdown(
        """
        <div style="
            text-align:center;
            font-size:22px;
            line-height:1.55;
            font-weight:650;
            max-width:900px;
            margin:0 auto 6px auto;
            color:#1f2937;">
            Nên thực hiện đo trong môi trường<br>
            càng yên tĩnh càng tốt.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("""
        <style>
        .stApp .block-container:has(.st-key-environment-gauge) { padding-top: 1.4rem !important; }
        .st-key-environment-gauge [data-testid="stElementContainer"]:has(iframe) {
            height: auto !important;
        }
        .st-key-environment-gauge iframe { display: block; }
        </style>
    """, unsafe_allow_html=True)
    gauge_html = """
    <style>
        html,body{margin:0;padding:0;background:transparent !important;overflow:visible;}
        *{box-sizing:border-box;font-family:'Segoe UI',Tahoma,Arial,sans-serif !important;}
        button{font-family:'Segoe UI',Tahoma,Arial,sans-serif !important;line-height:1.35;}
    </style>
    <div style="
        width:100%;
        max-width:330px;
        margin:0 auto;
        text-align:center;
        font-family:'Segoe UI',Tahoma,Arial,sans-serif;
        background:transparent;
        border:none;
        border-radius:24px;
        box-shadow:none;
        padding:2px 10px 2px;
        box-sizing:border-box;
    ">
        <div style="font-size:12px;font-weight:800;letter-spacing:.1em;color:#6b879d;text-transform:uppercase;">
            Đo nhanh môi trường
        </div>
        <canvas id="gauge" width="330" height="180"
            style="width:100%;max-width:215px;height:auto;display:block;margin:-4px auto 0;
            background:radial-gradient(circle at 50% 72%,rgba(45,139,204,.13),transparent 45%);">
        </canvas>

        <div id="dbValue" style="
            font-size:32px;
            font-weight:900;
            color:#64748b;
            line-height:1;
            margin-top:-22px;">
            -- dB
        </div>

        <div id="status" style="
            display:inline-block;
            font-size:14px;
            font-weight:800;
            color:#64748b;
            background:#eef4f8;
            border-radius:999px;
            padding:5px 10px;
            margin-top:5px;">
            Nhấn để kiểm tra tiếng ồn
        </div>

        <button id="startBtn" style="
            width:100%;
            margin-top:7px;
            background:linear-gradient(145deg,#fff,#e1eaf4);
            color:#000;
            border:none;
            border-radius:14px;
            padding:9px 15px;
            font-size:15px;
            font-weight:500;
            cursor:pointer;
            box-shadow:0 8px 18px rgba(11,99,206,0.22);">
            <span style="display:inline-flex;align-items:center;justify-content:center;gap:8px;">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                    <rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor"/>
                    <path d="M6.5 11.5a5.5 5.5 0 0 0 11 0M12 17v4M9 21h6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
                Kiểm tra tiếng ồn
            </span>
        </button>

        <div style="
            margin-top:3px;
            font-size:11px;
            color:#748596;
            line-height:1.35;">
            Kết quả chỉ mang tính tham khảo, không thay thế thiết bị đo chuyên dụng.
        </div>
    </div>

    <script>
    const canvas = document.getElementById("gauge");
    const ctx = canvas.getContext("2d");
    const dbText = document.getElementById("dbValue");
    const status = document.getElementById("status");
    const btn = document.getElementById("startBtn");

    let analyser, dataArray, audioContext;
    let smoothDb = 35;
    let running = false;
    const OFFSET = 88;

    function clamp(v, min, max){
        return Math.max(min, Math.min(max, v));
    }

    function draw(db){
        ctx.clearRect(0, 0, 330, 180);

        const cx = 165;
        const cy = 145;
        const rOuter = 101;
        const rLabel = 72;

        function arc(from, to, color, width){
            ctx.beginPath();
            ctx.arc(cx, cy, rOuter, Math.PI + (from / 80) * Math.PI, Math.PI + (to / 80) * Math.PI);
            ctx.strokeStyle = color;
            ctx.lineWidth = width;
            ctx.lineCap = "round";
            ctx.stroke();
        }

        ctx.save();
        ctx.shadowColor = "rgba(25,56,78,.22)";
        ctx.shadowBlur = 12;
        ctx.shadowOffsetY = 7;
        arc(0, 80, "#e5edf3", 18);
        ctx.restore();

        arc(0, 34, "#36b978", 14);
        arc(36, 49, "#f2b83f", 14);
        arc(51, 80, "#ed6570", 14);

        ctx.save();
        ctx.globalAlpha = .48;
        arc(1, 33, "#8be0b2", 4);
        arc(37, 48, "#ffe49a", 4);
        arc(52, 79, "#ffadb3", 4);
        ctx.restore();

        const safeA = Math.PI + (35 / 80) * Math.PI;
        ctx.beginPath();
        ctx.moveTo(cx + (rOuter - 12) * Math.cos(safeA), cy + (rOuter - 12) * Math.sin(safeA));
        ctx.lineTo(cx + (rOuter + 9) * Math.cos(safeA), cy + (rOuter + 9) * Math.sin(safeA));
        ctx.lineWidth = 3;
        ctx.strokeStyle = "#0b63ce";
        ctx.lineCap = "round";
        ctx.stroke();

        const labels = [
            {v: 0, text: "0"},
            {v: 35, text: "35"},
            {v: 50, text: "50"},
            {v: 80, text: "80"}
        ];

        labels.forEach(item => {
            const a = Math.PI + (item.v / 80) * Math.PI;
            const tx = cx + rLabel * Math.cos(a);
            const ty = cy + rLabel * Math.sin(a);
            ctx.font = "bold 12px Arial";
            ctx.fillStyle = item.v === 35 ? "#0b63ce" : "#475569";
            ctx.textAlign = "center";
            ctx.fillText(item.text, tx, ty + 4);
        });

        ctx.font = "bold 13px Arial";
        ctx.fillStyle = "#64748b";
        ctx.textAlign = "center";
        ctx.fillText("dB", cx, 34);

        const val = clamp(db, 0, 80);
        const a = Math.PI + (val / 80) * Math.PI;
        const nx = cx + 70 * Math.cos(a);
        const ny = cy + 70 * Math.sin(a);

        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(nx, ny);
        ctx.lineWidth = 6;
        const needleGradient = ctx.createLinearGradient(cx, cy, nx, ny);
        needleGradient.addColorStop(0, "#071e31");
        needleGradient.addColorStop(1, "#39779e");
        ctx.strokeStyle = needleGradient;
        ctx.lineCap = "round";
        ctx.shadowColor = "rgba(15,50,75,.25)";
        ctx.shadowBlur = 6;
        ctx.stroke();
        ctx.shadowBlur = 0;

        const hub = ctx.createRadialGradient(cx - 4, cy - 5, 2, cx, cy, 15);
        hub.addColorStop(0, "#ffffff");
        hub.addColorStop(.2, "#8fb8d1");
        hub.addColorStop(.45, "#284f69");
        hub.addColorStop(1, "#071e31");
        ctx.beginPath();
        ctx.arc(cx, cy, 15, 0, 2 * Math.PI);
        ctx.fillStyle = hub;
        ctx.shadowColor = "rgba(5,25,40,.35)";
        ctx.shadowBlur = 9;
        ctx.shadowOffsetY = 4;
        ctx.fill();
        ctx.shadowBlur = 0;
        ctx.shadowOffsetY = 0;

        ctx.beginPath();
        ctx.arc(cx - 3, cy - 4, 4, 0, 2 * Math.PI);
        ctx.fillStyle = "rgba(255,255,255,.88)";
        ctx.fill();
    }

    function loop(){
        if(!running || !analyser) return;

        analyser.getByteTimeDomainData(dataArray);

        let sum = 0;
        for(let i = 0; i < dataArray.length; i++){
            let v = (dataArray[i] - 128) / 128;
            sum += v * v;
        }

        let rms = Math.sqrt(sum / dataArray.length);
        let db = 20 * Math.log10(rms + 0.00001) + OFFSET;

        db = clamp(db, 25, 80);
        smoothDb += (db - smoothDb) * 0.15;

        const val = Math.round(smoothDb);
        dbText.innerText = val + " dB";
        draw(smoothDb);

        if(val <= 35){
            dbText.style.color = "#16a34a";
            status.style.color = "#16a34a";
            status.style.background = "#eaf9f0";
            status.innerText = "Môi trường yên tĩnh";
        }else if(val <= 50){
            dbText.style.color = "#d97706";
            status.style.color = "#d97706";
            status.style.background = "#fff7df";
            status.innerText = "Có tiếng ồn nhẹ";
        }else{
            dbText.style.color = "#dc2626";
            status.style.color = "#dc2626";
            status.style.background = "#fff0f1";
            status.innerText = "Tiếng ồn cao";
        }

        requestAnimationFrame(loop);
    }

    let micStream = null;
    let starting = false;
    function releaseMicrophone(){
        running = false;
        if(micStream){ micStream.getTracks().forEach(track => track.stop()); micStream = null; }
        if(audioContext){ audioContext.close().catch(() => {}); audioContext = null; }
    }
    window.addEventListener("pagehide", releaseMicrophone);
    btn.onclick = async function(){
        if(running || starting) return;
        starting = true;
        btn.disabled = true;
        try{
            if(!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia){
                const error = new Error("Micro yêu cầu HTTPS hoặc localhost. Nếu mở bằng địa chỉ IP qua HTTP trên điện thoại, vui lòng dùng địa chỉ HTTPS.");
                error.name = "InsecureContextError";
                throw error;
            }
            const AudioContextClass = window.AudioContext || window.webkitAudioContext;
            if(!AudioContextClass){
                const error = new Error("Trình duyệt này không hỗ trợ đo âm thanh. Vui lòng dùng Chrome, Edge hoặc Safari phiên bản mới.");
                error.name = "UnsupportedAudioError";
                throw error;
            }
            audioContext = new AudioContextClass();
            // Resume directly from the user's click; mobile browsers may suspend it.
            await audioContext.resume();
            micStream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: false,
                    noiseSuppression: false,
                    autoGainControl: false
                }
            });
            if(audioContext.state !== "running") await audioContext.resume();
            let mic = audioContext.createMediaStreamSource(micStream);
            analyser = audioContext.createAnalyser();
            analyser.fftSize = 2048;
            dataArray = new Uint8Array(analyser.fftSize);
            mic.connect(analyser);
            running = true;
            btn.innerText = "Đang đo...";
            btn.style.background = "#16a34a";
            loop();
        }catch(e){
            releaseMicrophone();
            const errors = {
                NotAllowedError: "Micro đang bị chặn. Mở quyền của trang web, cho phép Micro rồi bấm thử lại.",
                SecurityError: "Trình duyệt đang chặn quyền Micro của trang web.",
                NotFoundError: "Không tìm thấy micro. Kiểm tra micro của máy hoặc tai nghe.",
                DevicesNotFoundError: "Không tìm thấy micro. Kiểm tra thiết bị ghi âm.",
                NotReadableError: "Không mở được micro. Kiểm tra quyền Micro của hệ điều hành và ứng dụng khác đang dùng micro.",
                TrackStartError: "Không mở được micro. Kiểm tra thiết bị ghi âm.",
                OverconstrainedError: "Micro không đáp ứng được cấu hình yêu cầu. Kiểm tra thiết bị ghi âm."
            };
            status.style.color = "#dc2626";
            status.style.whiteSpace = "normal";
            status.innerText = errors[e.name] || e.message || "Không truy cập được micro. Vui lòng kiểm tra quyền Micro và thử lại.";
            btn.innerText = "Thử lại đo tiếng ồn";
        }finally{
            starting = false;
            btn.disabled = false;
        }
    };

    // Size the frame to the panel, including status messages that wrap.
    const panel = document.getElementById("gauge").parentElement;
    function fitPanel() {
        if (window.frameElement) {
            window.frameElement.style.height = Math.ceil(panel.getBoundingClientRect().height + 4) + "px";
        }
    }
    new ResizeObserver(fitPanel).observe(panel);
    fitPanel();
    draw(35);
    </script>
    """

    with st.container(key="environment-gauge"):
        components.html(gauge_html, height=255)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        if st.button("Quay lại", use_container_width=True):
            navigate(3)
    with c2:
        if st.button("Tiếp tục", use_container_width=True):
            navigate(5)


def page_4_volume_setup():
    render_stepbar(5)
    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="din-volume-instruction" style="
            text-align:center;
            font-weight:600;
            max-width:980px;
            margin:0 auto 8px auto;">
            Bấm nút phát nghe thử để nghe, chỉnh âm lượng bằng cách bấm vào biểu tượng hình loa trên màn hình. Để âm lượng ở mức vừa đủ nghe, không quá to, giữ nguyên mức âm lượng này trong suốt quá trình đo. Nếu đã chỉnh lên mức cao nhất mà vẫn không nghe, có thể bạn đã gặp vấn đề về nghe, bạn nên đến bệnh viện Tai Mũi Họng Thành phố Hồ Chí Minh để khám và tư vấn
        </div>
        """,
        unsafe_allow_html=True
    )

    voice = st.session_state.get("selected_voice", "Giọng Miền Bắc")
    errors = voice_asset_errors(voice)
    playlist = []
    preview_ready = False
    if errors:
        st.error("Không thể nghe thử: " + " ".join(errors))
    else:
        try:
            playlist = get_voice_sample_playlist(voice, count=3)
            if playlist:
                render_continuous_audio_player(playlist)
                preview_ready = True
            else:
                st.error(f"Không tìm thấy file âm thanh thử cho {voice}")
        except Exception:
            logging.getLogger(__name__).exception("DIN preview audio generation failed")
            st.error("Không thể tạo âm thanh nghe thử. Vui lòng kiểm tra bộ âm gốc và FFmpeg.")
        finally:
            # Preview bổ sung được tạo tạm và đã nhúng base64 vào component.
            # Không xóa các file chữ số gốc của tiếng Việt.
            if voice in SUPPLEMENTAL_GAIN_DB:
                for path in playlist:
                    try:
                        Path(path).unlink(missing_ok=True)
                    except OSError:
                        pass

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        if st.button("Quay lại", use_container_width=True):
            go_to(11)
    with c2:
        if st.button("Tiếp tục", use_container_width=True, disabled=not preview_ready):
            go_to(7)


def page_5_choose_voice():
    render_stepbar(6)
    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    voice_options = ["Giọng Miền Bắc", "Giọng Miền Trung", "Giọng Miền Nam"]
    selected_voice = st.session_state.get("selected_voice", "Giọng Miền Bắc")
    voice = st.radio(
        "Chọn giọng đọc", voice_options,
        index=voice_options.index(selected_voice) if selected_voice in voice_options else 0,
        label_visibility="collapsed",
    )
    st.session_state["selected_voice"] = voice
    st.session_state["vietnamese_voice"] = voice

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        if st.button("Quay lại", use_container_width=True):
            go_to(6)
    with c2:
        if st.button("Tiếp tục", use_container_width=True):
            errors = voice_asset_errors(voice)
            if errors:
                st.error("Không thể bắt đầu DIN: " + " ".join(errors))
                return
            cleanup_old_trial_audio()
            reset_test_state(st)
            st.session_state["voice"] = voice
            st.session_state["selected_voice"] = voice
            st.session_state["test_run_id"] = uuid.uuid4().hex
            st.session_state["trial1_started"] = False
            go_to(8)


def page_6_instruction():
    render_stepbar(7)
    if uses_child_interface(st.session_state.get("age")):
        candy_keypad(round="practice", practice=True, key="din_candy_practice")
        with st.container(key="din-instruction"):
            render_instruction_navigation()
        return
    # Tăng khoảng cách phía trên để không bị mất dòng hướng dẫn
    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    st.markdown(
        """
        <div class="din-test-instruction" style="
            max-width:900px;
            margin:0 auto;
            text-align:center;
            font-weight:600;">
            Hệ thống sẽ đọc các số từ 0–9, bạn nghe và bấm vào các phím số tương ứng. Sau khi nhập xong, bấm vào nút "Kế tiếp" để tiếp tục kiểm tra.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    demo_html = """
    <div style="display:flex;justify-content:center;">
        <div style="position:relative;width:min(100%,280px);">

            <div class="din-keypad-display" style="
                border:1.2px solid #d9e2f1;
                border-radius:8px;
                height:30px;
                display:flex;
                align-items:center;
                justify-content:center;
                font-size:17px;
                font-weight:700;
                color:#0b63ce;
                background:#f8fbff;
                margin-bottom:14px;">
                <span id="typedDemo">&nbsp;</span>
            </div>

            <div class="grid">
                <div class="key" id="k1">1</div>
                <div class="key" id="k2">2</div>
                <div class="key" id="k3">3</div>
                <div class="key" id="k4">4</div>
                <div class="key" id="k5">5</div>
                <div class="key" id="k6">6</div>
                <div class="key" id="k7">7</div>
                <div class="key" id="k8">8</div>
                <div class="key" id="k9">9</div>
                <div class="key small" id="kxoa">Xóa</div>
                <div class="key" id="k0">0</div>
                <div class="key small" id="kback">←</div>
            </div>

            <div class="real-buttons">
                <div class="demoBtn">Quay lại</div>
                <div class="demoBtn" id="nextBtn">Kế tiếp</div>
            </div>

            <div id="finger">👆</div>
        </div>
    </div>

    <style>
        html,body{
            margin:0;
            padding:0;
            overflow:hidden;
            background:transparent;
        }

        .grid{
            display:grid;
            grid-template-columns:repeat(3, 1fr);
            gap:4px;
        }

        .key{
            height:26px;
            border-radius:8px;
            background:white;
            border:1px solid #d9e2f1;
            color:#1f2937;
            display:flex;
            align-items:center;
            justify-content:center;
            font-size:14px;
            font-weight:600;
            box-shadow:0 1px 3px rgba(0,0,0,0.08);
        }

        .key.small{
            font-size:13px;
            color:#334155;
        }

        .key.active{
            background:#dbeafe;
            border:2px solid #0b63ce;
            color:#0b63ce;
            transform:scale(0.96);
        }

        .real-buttons{
            display:grid;
            grid-template-columns:1fr 1fr;
            gap:24px;
            margin-top:6px;
        }

        .demoBtn{
            height:28px;
            border-radius:8px;
            background:white;
            border:1px solid #d9e2f1;
            color:#1f2937;
            display:flex;
            align-items:center;
            justify-content:center;
            font-size:13px;
            font-weight:600;
            box-shadow:0 1px 3px rgba(0,0,0,0.08);
        }

        .key, .key.small, .key.active, .demoBtn, .demoBtn.active {
            color:#000;
        }

        .demoBtn.active{
            background:#dbeafe;
            border:2px solid #0b63ce;
            transform:scale(0.96);
        }

        #finger{
            position:absolute;
            font-size:32px;
            left:115px;
            top:42px;
            transition:all 0.55s ease-in-out;
            z-index:10;
            transform:rotate(-18deg);
            pointer-events:none;
        }
    </style>

    <script>
        const typedDemo = document.getElementById("typedDemo");
        const finger = document.getElementById("finger");

        const steps = [
            {key:"k2", text:"2", x:115, y:42},
            {key:"k5", text:"2  5", x:115, y:72},
            {key:"k9", text:"2  5  9", x:207, y:102},
            {key:"nextBtn", text:"2  5  9", x:190, y:150}
        ];

        let index = 0;

        function clearActive(){
            document.querySelectorAll(".key").forEach(k => k.classList.remove("active"));
            document.querySelectorAll(".demoBtn").forEach(k => k.classList.remove("active"));
        }

        function runDemo(){
            clearActive();

            const step = steps[index];

            finger.style.left = step.x + "px";
            finger.style.top = step.y + "px";
            typedDemo.innerText = step.text;

            const el = document.getElementById(step.key);
            el.classList.add("active");

            index++;

            if(index >= steps.length){
                setTimeout(() => {
                    clearActive();
                    typedDemo.innerHTML = "&nbsp;";
                    index = 0;
                    runDemo();
                }, 800);
            }else{
                setTimeout(runDemo, 800);
            }
        }

        setTimeout(runDemo, 400);
    </script>
    """

    components.html(demo_html, height=200)

    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    with st.container(key="din-instruction-adult"):
        render_instruction_navigation()


def render_instruction_navigation():
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        if st.button("Quay lại", use_container_width=True):
            go_to(7)
    with c2:
        if st.button("Bắt đầu", use_container_width=True):
            cleanup_old_trial_audio()
            reset_test_state(st)
            st.session_state["test_run_id"] = uuid.uuid4().hex
            go_to(9)


def ensure_trial_generated():
    state = st.session_state
    path = state.get("trial_audio_path")
    if state.get("current_digits") and path and Path(path).is_file():
        return

    cleanup_old_trial_audio()
    if not state.get("current_digits"):
        state["current_digits"] = generate_3_digits()
        state["typed_digits"] = ""

    voice = state.get("selected_voice", state.get("voice", "Giọng Miền Bắc"))
    state["voice"] = voice
    path, files = mix_trial_audio(voice, state["current_digits"], state["current_snr"])
    state["trial_audio_path"] = path
    state["used_digit_files"] = files


def render_keypad():
    typed = st.session_state.get("typed_digits", "")
    display_value = "\u00a0\u00a0".join(typed)

    with st.container(key="keypad-wrap"):
        st.markdown("""<style>
.stApp .st-key-din-measurement .st-key-keypad-wrap .din-keypad-display {margin-bottom:14px!important;}
</style>""", unsafe_allow_html=True)
        progress_percent = int((st.session_state["trial_index"] / TOTAL_TRIALS) * 100)
        st.progress(progress_percent, text=f"Lượt {st.session_state['trial_index']} / {TOTAL_TRIALS}")

        st.markdown("<div style='height:1px'></div>", unsafe_allow_html=True)

        st.markdown(
            f"""
            <div class="din-keypad-display" style="
                border:1.2px solid #d9e2f1;
                border-radius:8px;
                height:38px;
                display:flex;
                align-items:center;
                justify-content:center;
                text-align:center;
                line-height:1;
                font-size:20px;
                font-weight:700;
                color:#0b63ce;
                background:#f8fbff;
                margin-bottom:6px;"><span>{display_value}</span></div>
            """,
            unsafe_allow_html=True
        )

        rows = [
            ["1", "2", "3"],
            ["4", "5", "6"],
            ["7", "8", "9"],
            ["Xóa", "0", "←"],
        ]

        for row in rows:
            cols = st.columns(3, gap="small")
            for column, key in zip(cols, row):
                if key.isdigit():
                    column.button(key, on_click=add_digit, args=(key,), use_container_width=True)
                elif key == "Xóa":
                    column.button(key, on_click=backspace_digit, use_container_width=True)
                else:
                    column.button(key, key="din_erase", on_click=clear_digits, use_container_width=True)


def page_7_main_test():
    voice = st.session_state.get("selected_voice", st.session_state.get("voice", "Giọng Miền Bắc"))
    errors = voice_asset_errors(voice)
    if not errors:
        try:
            ensure_trial_generated()
        except Exception:
            logging.getLogger(__name__).exception("DIN trial audio generation failed")
            errors = ["Không thể tạo âm thanh lượt đo. Vui lòng kiểm tra bộ âm gốc và FFmpeg."]
    if errors:
        st.error(" ".join(errors))
        if st.button("Quay lại", key="din_audio_error_back"):
            cleanup_old_trial_audio()
            reset_test_state(st)
            go_to(8)
        return

    trial = st.session_state["trial_index"]
    snr = st.session_state["current_snr"]
    digits = st.session_state["current_digits"]
    audio_path = st.session_state.get("trial_audio_path")
    run_id = st.session_state.get("test_run_id", "default_run")

    if trial == 1 and not st.session_state.get("trial1_started", False):
        overlay = st.empty()
        countdown_colors = {
            5: ("#2468d8", "#76c7ff"),
            4: ("#7048c8", "#c39cff"),
            3: ("#079f91", "#64e5d2"),
            2: ("#e09118", "#ffd66a"),
            1: ("#db3d64", "#ff91aa"),
        }

        child_countdown = uses_child_interface(st.session_state.get("age"))
        digit_dir = Path(__file__).resolve().parent / "images" / "din_countdown"
        digit_images = {
            sec: base64.b64encode((digit_dir / f"{sec}.webp").read_bytes()).decode("ascii")
            for sec in countdown_colors if child_countdown
        }

        for sec in [5, 4, 3, 2, 1]:
            deep_color, light_color = countdown_colors[sec]
            if child_countdown:
                digit_markup = f'<img class="din-count-number" alt="{sec}" src="data:image/webp;base64,{digit_images[sec]}">'
            else:
                digit_markup = f'<span class="din-adult-digit">{sec}</span>'
            overlay.markdown(
                f"""
                <style>
                    @keyframes countEnter {{
                        0% {{opacity:0;transform:translateY(20px) scale(.72);filter:blur(7px);}}
                        55% {{opacity:1;transform:translateY(-5px) scale(1.07);filter:blur(0);}}
                        100% {{opacity:1;transform:translateY(0) scale(1);}}
                    }}
                    .din-count-number {{
                        display:block;
                        width:clamp(104px, 30vw, 165px);
                        height:clamp(130px, 38vw, 205px);
                        object-fit:contain;
                        filter:drop-shadow(0 12px 10px #182c4026);
                    }}
                    .din-adult-digit {{
                        font:900 clamp(112px,30vw,176px)/1.1 Arial,sans-serif;
                        background:linear-gradient(155deg,#e1eaf4 10%,#fff 34%,#c7d4e4 49%,#fff 59%,#d5e0ec 78%);
                        background-clip:text; -webkit-background-clip:text; color:transparent;
                        -webkit-text-stroke:1px #a2b3c5;
                        filter:drop-shadow(1px 2px 0 #9caec0) drop-shadow(1px 2px 0 #92a4b6) drop-shadow(2px 5px 4px #aab9c9);
                    }}
                    @media (prefers-reduced-motion: no-preference) {{
                        .din-count-number {{ animation:countEnter .3s ease-out both; }}
                    }}
                </style>
                <div class="din-countdown" style="
                    position:fixed;
                    z-index:999999;
                    inset:0;
                    background:
                        linear-gradient(125deg,{light_color}15 0%,transparent 34%),
                        linear-gradient(305deg,{deep_color}12 0%,transparent 38%),
                        linear-gradient(160deg,#f8fcff,#eef6fc);
                    display:flex;
                    align-items:center;
                    justify-content:center;
                    flex-direction:column;">
                    {digit_markup}
                </div>
                """,
                unsafe_allow_html=True
            )
            time.sleep(1)

        st.session_state["trial1_started"] = True
        st.rerun()

    render_stepbar(8)
    st.markdown("<div style='height:2px'></div>", unsafe_allow_html=True)
    if audio_path and os.path.exists(audio_path):
        render_hidden_autoplay_audio(audio_path, trial_number=trial, run_id=run_id)
    else:
        st.error("Không tạo được file âm thanh của lượt đo.")

    st.markdown("<div style='height:1px'></div>", unsafe_allow_html=True)
    if uses_child_interface(st.session_state.get("age")):
        round_id = f"{run_id}:{trial}"
        st.progress(trial / TOTAL_TRIALS, text=f"Lượt {trial} / {TOTAL_TRIALS}")
        value = candy_keypad(round=round_id, key="din_candy_test", default=None)
        typed = ""
        if isinstance(value, dict) and value.get("round") == round_id:
            answer = value.get("digits")
            if isinstance(answer, str) and len(answer) <= 3 and all(d in "0123456789" for d in answer):
                typed = answer
    else:
        render_keypad()
        typed = st.session_state.get("typed_digits", "")
    st.markdown("<div style='height:1px'></div>", unsafe_allow_html=True)

    with st.container(key="test-nav"):
        back, forward = st.columns(2, gap="medium")
        if back.button("Quay lại", use_container_width=True):
            cleanup_old_trial_audio()
            reset_test_state(st)
            st.session_state["test_run_id"] = ""
            go_to(8)
        if not forward.button("Kế tiếp", use_container_width=True):
            return
        if len(typed) != 3:
            st.warning("Vui lòng nhập đủ 3 số.")
            return

    user_digits = list(typed)
    passed, correct_count = check_2_of_3(digits, user_digits)
    st.session_state["snr_history"].append(snr)
    st.session_state["results"].append({
        "trial": trial,
        "target": "".join(digits),
        "answer": typed,
        "correct_count": correct_count,
        "passed": passed,
        "snr": snr,
    })
    st.session_state["current_snr"] = update_snr(snr, passed)
    cleanup_old_trial_audio()
    st.session_state["current_digits"] = []
    st.session_state["typed_digits"] = ""

    if trial >= TOTAL_TRIALS:
        st.session_state["final_snr"] = calculate_final_snr(st.session_state["snr_history"])
        st.session_state["page"] = 12
    else:
        st.session_state["trial_index"] = trial + 1
    st.rerun()


def page_8_result():
    with st.container(key="din-result-panel"):
        render_din_result_panel()


def render_din_result_panel():
    st.markdown("""
<style>
.stApp .st-key-din-result-panel {width:100%!important;max-width:36rem!important;margin-inline:auto!important;min-width:0}
.stApp .block-container:has(.st-key-din-result-panel) {height:auto!important;justify-content:flex-start!important;padding:clamp(10px,3vh,26px) 12px max(16px,env(safe-area-inset-bottom))!important}
.stApp [data-testid="stMain"]:has(.st-key-din-result-panel) {overflow-y:auto!important}
.din-report-title,.din-report-score,.din-report-summary {box-sizing:border-box;width:100%;border:1px solid #c2d8e9;border-radius:16px;color:#152d45;padding:12px 16px;margin:0;background:white;box-shadow:0 3px 10px #123c5f12}
.stApp .din-report-title {font:700 clamp(20px,5vw,26px)/1.25 Arial,sans-serif!important;letter-spacing:0!important;text-transform:none!important;text-shadow:none!important;filter:none!important;-webkit-text-stroke:0!important;-webkit-text-fill-color:#152d45!important;text-align:center;background:linear-gradient(155deg,#fff,#e1f2ff)}
.din-report-score {display:flex;align-items:baseline;justify-content:center;gap:.6em;color:#104f7b;font-weight:600}
.din-report-score strong {font-size:1.55rem}
.din-report-summary {border-top:4px solid var(--zone);line-height:1.4;overflow-wrap:break-word}
/* Keep score and actions outside the scrollable interpretation. */
.din-report-summary .din-report-note {max-height:5.6em;line-height:1.4;
    overflow-y:auto;scrollbar-gutter:stable;scrollbar-width:thin;scrollbar-color:#7999ae #edf4f9}
.din-report-note:focus-visible {outline:2px solid #104f7b;outline-offset:2px}
.stApp .din-report-title {border-color:#b4d7ef;border-radius:20px;box-shadow:0 3px 0 #adcfe8}
.din-report-summary strong {color:var(--zone)}
.din-report-summary p {font-size:.93rem;line-height:1.4;margin:.45em 0 0}
.stApp .st-key-din-result-panel .st-key-result-action {width:100%!important;max-width:none!important}
.stApp .st-key-din-result-panel .st-key-result-action [data-testid="stHorizontalBlock"] {width:100%!important;display:grid!important;grid-template-columns:minmax(0,1fr) minmax(0,2.5fr)!important;gap:8px!important}
.stApp .st-key-din-result-panel .st-key-result-action [data-testid="stColumn"] {width:100%!important;min-width:0!important}
.stApp .st-key-din-result-panel .st-key-result-action button {height:48px!important;min-height:48px!important;width:100%!important;min-width:0!important;white-space:nowrap!important;padding:6px 3px!important;font-size:clamp(10px,2.8vw,15px)!important;display:flex!important;align-items:center!important;justify-content:center!important}
.stApp .st-key-din-result-panel .st-key-result-action button :is(p,span) {font-size:inherit!important;white-space:nowrap!important;line-height:1.2!important;margin:0!important;letter-spacing:0!important}
@media(max-height:570px){.din-report-title,.din-report-score,.din-report-summary{padding:8px 12px}.st-key-din-result-panel [data-testid="stVerticalBlock"]{gap:6px!important}}
</style>
<h1 class="din-report-title">KẾT QUẢ SÀNG LỌC</h1>
""", unsafe_allow_html=True)

    final_snr = st.session_state.get("final_snr", None)

    language = st.session_state.get("din_language", "Tiếng Việt")
    results = st.session_state.get("results", [])
    perfect_run = (final_snr is None and len(results) == TOTAL_TRIALS
                   and all(row.get("passed") is True for row in results))
    if final_snr is None and not perfect_run:
        st.warning(
            "Không đủ điểm đảo chiều để tính kết quả SRT. Có thể bạn thực hiện chưa đúng hoặc đang gặp "
            "vấn đề về nghe. Bạn cần đến Bệnh viện Tai Mũi Họng TP.HCM để kiểm tra và đánh giá sức nghe."
        )
    else:
        if final_snr is not None:
            st.markdown(
                f'<div class="din-report-score"><span>SRT</span><strong>{final_snr}</strong><span>dB SNR</span></div>',
                unsafe_allow_html=True,
            )

        if language != "Tiếng Việt":
            st.caption("**Kết quả đang tham chiếu theo ngưỡng tiếng Việt.**")

        if perfect_run or final_snr < -13.055:
            result_color = "#166534"
            result_icon = "🟢"
            result_title = "Ít có khả năng gặp khó khăn khi nghe hiểu lời nói trong môi trường có tiếng ồn."
            result_note = (
                "Đây là kết quả đo sàng lọc sức nghe bằng đo thính lực lời (chữ số) trong tiếng ồn.\n\n"
                "Kết quả này không thay thế đo thính lực đơn âm, đặc biệt trong các trường hợp nghe kém một bên "
                "hoặc bệnh lý tai giữa như viêm tai giữa, xốp xơ tai...\n\n"
                "Nếu bạn vẫn nghi ngờ mình gặp khó khăn khi nghe, nên đến kiểm tra tầm soát sức nghe tại "
                "Bệnh viện Tai Mũi Họng TP.HCM."
            )
        elif final_snr < -12.47:
            result_color = "#92400e"
            result_icon = "🟡"
            result_title = "Có khả năng gặp khó khăn nghe hiểu lời nói trong môi trường có tiếng ồn."
            result_note = "Nên kiểm tra tầm soát sức nghe tại Bệnh viện Tai Mũi Họng TP.HCM."
        else:
            result_color = "#991b1b"
            result_icon = "🔴"
            result_title = "Gặp khó khăn khi nghe hiểu lời nói trong môi trường có tiếng ồn."
            result_note = "Cần phải đo thính lực tại Bệnh viện Tai Mũi Họng TP.HCM."

        st.markdown(
            f'<section class="din-report-summary" style="--zone:{result_color}">'
            f'<strong>{result_icon} {result_title}</strong><p class="din-report-note" tabindex="0" aria-label="Lời tư vấn">{result_note}</p></section>',
            unsafe_allow_html=True,
        )

        if perfect_run:
            st.caption(
                f"Đúng {TOTAL_TRIALS}/{TOTAL_TRIALS} lượt. Chưa xác định được SRT vì không có điểm đảo chiều."
            )

    render_din_result_actions()


def render_din_result_actions():
    with st.container(key="result-action"):
        repeat, tone = st.columns([1, 2.5])
        if repeat.button("Quay lại", type="secondary", use_container_width=True):
            cleanup_old_trial_audio()
            reset_test_state(st)
            st.session_state["test_run_id"] = uuid.uuid4().hex
            st.session_state["trial1_started"] = False
            from screening_results import return_home
            return_home()
        if tone.button("Đo sàng lọc bằng đơn âm", key="din_result_continue",
                       type="secondary", use_container_width=True):
            from screening_results import start_tone
            start_tone()
