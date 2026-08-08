import hashlib

import streamlit as st

from utils.groq_util import ask_ai
from utils.history import clear_history, load_history, save_history
from utils.pdf_reader import extract_pdf_text
from utils.tts_utils import text_to_speech


st.set_page_config(page_title="AI Study Assistant", page_icon="book", layout="wide")

for key, default in {
    "chat_history": load_history(),
    "document_text": "",
    "document_id": None,
    "latest_audio": None,
    "latest_audio_message": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def add_message(role: str, message: str) -> None:
    st.session_state.chat_history.append({"role": role, "message": message})
    save_history(st.session_state.chat_history)


def get_answer(instruction: str, create_audio: bool) -> None:
    context = st.session_state.document_text
    if not context:
        st.warning("Upload a readable PDF before using this feature.")
        return

    with st.spinner("Preparing your study material..."):
        answer = ask_ai(instruction, context)
    add_message("assistant", answer)

    if create_audio and not answer.startswith(("Groq is not configured", "Unable to get an AI response")):
        try:
            with st.spinner("Creating audio response..."):
                st.session_state.latest_audio = text_to_speech(answer)
            st.session_state.latest_audio_message = answer
        except Exception as error:
            st.session_state.latest_audio = None
            st.warning(f"Could not create audio: {error}")


with st.sidebar:
    st.title("AI Study Assistant")
    st.subheader("Upload Notes")
    uploaded_pdf = st.file_uploader("Choose a PDF", type=["pdf"])

    if uploaded_pdf is not None:
        file_bytes = uploaded_pdf.getvalue()
        document_id = hashlib.sha256(file_bytes).hexdigest()
        if document_id != st.session_state.document_id:
            try:
                with st.spinner("Reading PDF..."):
                    text = extract_pdf_text(file_bytes)
            except Exception as error:
                text = ""
                st.error(f"Could not read this PDF: {error}")

            if text:
                st.session_state.document_text = text
                st.session_state.document_id = document_id
                st.success(f"Loaded {uploaded_pdf.name}")
            else:
                st.session_state.document_text = ""
                st.session_state.document_id = None
                st.error("No readable text was found in this PDF.")

    st.divider()
    create_audio = st.toggle("Create audio for new AI responses", value=False)
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.chat_history = []
        st.session_state.latest_audio = None
        st.session_state.latest_audio_message = None
        clear_history()
        st.success("Chat history cleared.")

    st.info("Upload a text-based PDF, then ask a question or generate study material.")


st.title("AI Study Assistant")
st.write("Ask questions about your notes, generate a summary, quiz, or flashcards.")

if st.session_state.document_text:
    st.success("PDF ready for questions.")
else:
    st.warning("Please upload a PDF to begin.")

question = st.text_area(
    "Ask a question about your notes",
    height=120,
    placeholder="Example: Explain the concept of Machine Learning...",
)

ask_col, explain_col, summary_col, quiz_col, flashcard_col = st.columns(5)
ask_button = ask_col.button("Ask Question", use_container_width=True)
explain_button = explain_col.button("Explain PDF in Voice", use_container_width=True)
summary_button = summary_col.button("Summarize", use_container_width=True)
quiz_button = quiz_col.button("Generate Quiz", use_container_width=True)
flashcard_button = flashcard_col.button("Flashcards", use_container_width=True)

if ask_button:
    if not question.strip():
        st.warning("Please enter a question.")
    else:
        add_message("user", question.strip())
        get_answer(
            "Answer the student's question using the supplied notes. If the notes do not "
            "contain the answer, say so clearly, then give a brief helpful explanation.\n\n"
            f"Question: {question.strip()}",
            create_audio,
        )

if explain_button:
    get_answer(
        "Explain these notes as if you are teaching a student aloud. Use simple language, "
        "short paragraphs, and cover the main ideas, important definitions, and a brief recap. "
        "Keep the explanation under 900 words so it is comfortable to listen to.",
        True,
    )

if summary_button:
    get_answer(
        "Create a clear study summary of these notes. Use concise headings and bullet points, "
        "and finish with the most important takeaways.",
        create_audio,
    )

if quiz_button:
    get_answer(
        "Create 10 multiple-choice questions from these notes. For each, provide four options, "
        "identify the correct answer, and give a one-sentence explanation.",
        create_audio,
    )

if flashcard_button:
    get_answer(
        "Create 12 concise flashcards from these notes in this format: 'Front: ...' followed by "
        "'Back: ...'. Focus on definitions, key facts, and concepts.",
        create_audio,
    )

st.divider()
st.subheader("Chat History")
if not st.session_state.chat_history:
    st.info("No conversation yet.")
else:
    for chat in st.session_state.chat_history:
        with st.chat_message(chat["role"]):
            st.write(chat["message"])
            if (
                chat["role"] == "assistant"
                and chat["message"] == st.session_state.latest_audio_message
                and st.session_state.latest_audio
            ):
                st.audio(st.session_state.latest_audio, format="audio/mpeg")
