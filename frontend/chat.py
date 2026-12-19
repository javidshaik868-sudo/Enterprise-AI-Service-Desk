from __future__ import annotations

import html

import streamlit as st
from streamlit.components.v1 import html as components_html

from ai_engine.speech import VoiceInputError, transcribe_audio
from frontend import api_client
from frontend.api_client import ApiError


def render_chat_thread() -> None:
    messages = st.session_state.chat_messages
    if not messages:
        st.markdown(
            '<div class="chat-thread"><div class="chat-row">'
            '<div class="chat-face">✦</div><div class="bubble">'
            "Hi, I'm Thara. Tell me about your IT issue and I'll help you troubleshoot it."
            "</div></div></div>",
            unsafe_allow_html=True,
        )
        return

    parts = ['<div class="chat-thread">']
    for message in messages[-8:]:
        safe_text = html.escape(message["content"])
        if message["role"] == "user":
            parts.append(
                '<div class="chat-row user"><div class="bubble user">'
                f'{safe_text}<div class="bubble-meta"><span>You</span>'
                '<span>Just now</span></div></div><div class="chat-face">👤</div></div>'
            )
            continue

        sources = message.get("sources", [])
        source_text = " · ".join(
            f"{source['title']} ({source['source']})" for source in sources
        )
        source_html = (
            f'<div class="bubble-meta"><span>📄 Sources: {html.escape(source_text)}</span>'
            "<span>Just now</span></div>"
            if source_text
            else ""
        )
        parts.append(
            '<div class="chat-row"><div class="chat-face">🤖</div>'
            f'<div class="bubble">{safe_text}{source_html}</div></div>'
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)
    latest_answer = next(
        (
            message["content"]
            for message in reversed(messages)
            if message["role"] == "assistant"
        ),
        None,
    )
    if latest_answer:
        button_text = html.escape(latest_answer, quote=True)
        components_html(
            f"""
            <button id="thara-speak" data-answer="{button_text}" type="button"
                    aria-label="Speak Thara's latest reply">
                🔊 Speak Thara
            </button>
            <script>
                const button = document.getElementById("thara-speak");
                button.addEventListener("click", () => {{
                    if (!("speechSynthesis" in window)) {{
                        button.textContent = "Speech is unavailable in this browser";
                        return;
                    }}
                    window.speechSynthesis.cancel();
                    const utterance = new SpeechSynthesisUtterance(
                        button.dataset.answer
                    );
                    window.speechSynthesis.speak(utterance);
                }});
            </script>
            <style>
                body {{ margin: 0; }}
                button {{
                    border: 1px solid #405a91;
                    border-radius: 9px;
                    padding: 8px 12px;
                    color: #eef4ff;
                    background: #17294e;
                    cursor: pointer;
                    font: 14px system-ui, sans-serif;
                }}
            </style>
            """,
            height=42,
        )


@st.cache_data(ttl=5)
def thara_status() -> tuple[str, str]:
    try:
        state = api_client.health()
    except ApiError as error:
        return "Offline", str(error)

    if state.get("assistant", {}).get("ready"):
        return "Online", "Thara is ready. Your chat runs on this computer."
    return "Setup needed", "The API is running, but the Thara model is not ready."


def send_to_thara(prompt: str) -> None:
    st.session_state.chat_error = None
    st.session_state.chat_messages.append({"role": "user", "content": prompt})
    try:
        response = api_client.chat(
            st.session_state.chat_messages[-20:],
            st.session_state.access_token,
        )
    except ApiError as error:
        st.session_state.chat_error = str(error)
        return
    st.session_state.chat_messages.append(
        {
            "role": "assistant",
            "content": response["answer"],
            "sources": response.get("sources", []),
        }
    )


def render_voice_input(key: str) -> None:
    transcript_key = f"voice_transcript_{key}"
    error_key = f"voice_error_{key}"
    nonce_key = f"voice_nonce_{key}"
    if nonce_key not in st.session_state:
        st.session_state[nonce_key] = 0

    with st.expander("🎙 Talk to Thara", expanded=False):
        st.caption("Record a question, review the local transcription, then send it.")
        audio = st.audio_input(
            "Record your voice message",
            key=f"voice_recording_{key}_{st.session_state[nonce_key]}",
        )
        if audio is not None and st.button("Transcribe recording", key=f"transcribe_{key}"):
            st.session_state[error_key] = None
            try:
                with st.spinner("Transcribing locally..."):
                    st.session_state[transcript_key] = transcribe_audio(audio.getvalue())
            except VoiceInputError as error:
                st.session_state[error_key] = str(error)
            st.rerun()

        if st.session_state.get(error_key):
            st.error(st.session_state[error_key])

        if transcript_key in st.session_state:
            with st.form(f"voice_send_form_{key}"):
                transcript = st.text_area(
                    "Review or edit the transcript",
                    value=st.session_state[transcript_key],
                    key=f"voice_transcript_edit_{key}_{st.session_state[nonce_key]}",
                )
                submitted = st.form_submit_button("Send voice message")
            if submitted and transcript.strip():
                with st.spinner("Thara is thinking..."):
                    send_to_thara(transcript.strip())
                del st.session_state[transcript_key]
                st.session_state[nonce_key] += 1
                st.rerun()
