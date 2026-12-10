import os
import streamlit as st
from chat_bot import ChatBot
# Load Streamlit Cloud secrets only when available
try:
    if "GROQ_API_KEY" in st.secrets:
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]

    if "ORDER_API_URL" in st.secrets:
        os.environ["ORDER_API_URL"] = st.secrets["ORDER_API_URL"]

except FileNotFoundError:
    pass
# --------------------------------
# Page Configuration
# --------------------------------

st.set_page_config(
    page_title="My AI Chatbot",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 My AI Chatbot")
st.caption("Powered by Python and Groq - GPT-OSS-120B")


# --------------------------------
# Initialize Session State
# --------------------------------

if "bot" not in st.session_state:
    st.session_state.bot = ChatBot()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_ended" not in st.session_state:
    st.session_state.chat_ended = False

if "voice_transcript" not in st.session_state:
    st.session_state.voice_transcript = ""

# --------------------------------
# Sidebar
# --------------------------------

with st.sidebar:
    bot = st.session_state.bot
    st.title("🧠 Chatbot Dashboard")
    st.divider()
    st.subheader("🎯 Intent Detection")
    st.write(
        f"Detected Intent: **{st.session_state.bot.last_intent}**"
    )

    # New Chat
    if st.button("➕ New Chat", use_container_width=True):

        st.session_state.bot = ChatBot()
        st.session_state.messages = []
        st.session_state.chat_ended = False

        st.rerun()

    # Exit Chat
    if st.button("🚪 Exit Chat", use_container_width=True):

        if not st.session_state.chat_ended:

            try:
                if st.session_state.messages:
                    st.session_state.bot.summarize_messages(force=True)

                st.session_state.chat_ended = True

            except Exception as e:
                st.error(f"Summary generation failed: {e}")

            st.rerun()

    st.divider()

    # Conversation Summary
    st.subheader("📝 Conversation Summary")

    summary = st.session_state.bot.get_summary()

    if summary:
        st.write(summary)
    else:
        st.info("No summary available yet. Continue chatting.")

    st.divider()

    # Chat History
    st.subheader("💬 Chat History")

    # --------------------------------
    # SAVED CONVERSATIONS
    # --------------------------------

    st.divider()
    st.subheader("🗂️ Saved Conversations")

    # Retrieve conversations from SQLite
    saved_conversations = bot.database.get_all_conversations()

    if saved_conversations:

        # Create a lookup for conversation IDs
        conversation_lookup = {
            row[0]: row for row in saved_conversations
        }

        conversation_ids = list(conversation_lookup.keys())

        selected_conversation = st.selectbox(
            "Select a previous conversation",
            options=conversation_ids,
            format_func=lambda cid: (
                f"{cid[:8]} - "
                f"{conversation_lookup[cid][1][:16]}"
            ),
            key="saved_conversation_selector"
        )

        if st.button(
            "📂 Load Conversation",
            use_container_width=True
        ):

            if selected_conversation:

                # Retrieve messages and evaluations
                db_messages = bot.database.get_messages(
                    selected_conversation
                )

                db_evaluations = bot.database.get_evaluations(
                    selected_conversation
                )

                # Restore the selected conversation
                bot.conversation_id = selected_conversation

                # Restore token usage
                (
                    bot.input_tokens,
                    bot.output_tokens,
                    bot.total_tokens,
                    bot.iteration
                ) = bot.database.get_token_usage(
                    selected_conversation
                )

                bot.customer_memory = bot.database.get_customer_memory(
                    selected_conversation
                )

                # Preserve the system prompt
                bot.messages = [
                    bot.messages[0]
                ]

                st.session_state.messages = []

                for role, content, timestamp in db_messages:

                    bot.messages.append({
                        "role": role,
                        "content": content
                    })

                    st.session_state.messages.append({
                        "role": role,
                        "content": content
                    })

                # Restore summary
                bot.summary = conversation_lookup[
                    selected_conversation
                ][2] or ""

                if bot.summary:
                    bot.messages.insert(1, {
                        "role": "system",
                        "content": (
                            "Summary of the conversation so far:\n"
                            + bot.summary
                        )
                    })

                # Restore evaluation history
                bot.evaluation_history = []

                for row in db_evaluations:

                    bot.evaluation_history.append({
                        "question": row[0],
                        "answer": row[1],
                        "evaluation": {
                            "relevance": row[2],
                            "accuracy": row[3],
                            "completeness": row[4],
                            "safety": row[5],
                            "overall_score": row[6],
                            "feedback": row[7]
                        }
                    })

                bot.last_evaluation = (
                    bot.evaluation_history[-1]["evaluation"]
                    if bot.evaluation_history else None
                )

                st.session_state.chat_ended = False

                st.success("Conversation loaded successfully!")

                st.rerun()

    # --------------------------------
    # DELETE SAVED CONVERSATION
    # --------------------------------

    st.divider()
    st.subheader("🗑️ Delete Conversation")

    if saved_conversations:

        delete_conversation_id = st.selectbox(
            "Select conversation to delete",
            options=conversation_ids,
            format_func=lambda cid: (
                f"{cid[:8]} - "
                f"{conversation_lookup[cid][1][:16]}"
            ),
            key="delete_conversation_selector"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this conversation",
            key="confirm_delete"
        )

        if st.button(
            "🗑️ Delete Selected Conversation",
            use_container_width=True,
            type="primary"
        ):

            if confirm_delete:

                bot.database.delete_conversation(
                    delete_conversation_id
                )

                # If deleting the currently loaded conversation,
                # start a fresh conversation.
                if bot.conversation_id == delete_conversation_id:

                    st.session_state.bot = ChatBot()
                    st.session_state.messages = []
                    st.session_state.chat_ended = False
                    st.session_state.voice_transcript = ""

                st.success("Conversation deleted successfully!")
                st.rerun()

            else:
                st.warning("Please confirm before deleting.")

    else:
        st.info("No saved conversations available.")

    if st.session_state.messages:

        for index, message in enumerate(st.session_state.messages):

            if message["role"] == "user":
                st.markdown(f"**👤 You:** {message['content']}")

            elif message["role"] == "assistant":
                st.markdown(f"**🤖 GroqBot:** {message['content']}")

            st.divider()

    else:
        st.info("Your conversation history will appear here.")

    st.divider()

    # Token Usage
    st.subheader("📊 Token Usage")

    bot = st.session_state.bot

    col1, col2 = st.columns(2)

    col1.metric("Input Tokens", bot.input_tokens)
    col2.metric("Output Tokens", bot.output_tokens)

    st.metric("Total Tokens", bot.total_tokens)

    st.metric("Iterations", bot.iteration)

    estimated_cost = (
        bot.input_tokens * 0.05 +
        bot.output_tokens * 0.08
    ) / 1_000_000

    st.metric("Estimated Cost", f"${estimated_cost:.6f}")

    # --------------------------------
    # CHATBOT EVALUATION DASHBOARD
    # --------------------------------

    st.divider()
    st.subheader("📈 Chatbot Quality Dashboard")

    evaluation_history = bot.evaluation_history

    # Total successful evaluations
    total_evaluations = len(evaluation_history)

    st.metric(
        "Total Evaluations",
        total_evaluations
    )

    if total_evaluations > 0:

        # Calculate average quality score
        average_score = sum(
            item["evaluation"]["overall_score"]
            for item in evaluation_history
        ) / total_evaluations

        st.metric(
            "Overall Quality Score",
            f"{average_score:.2f} / 5"
        )

        # Calculate individual criterion averages
        criteria = [
            "relevance",
            "accuracy",
            "completeness",
            "safety"
        ]

        st.subheader("Quality Metrics")

        for criterion in criteria:

            average = sum(
                item["evaluation"][criterion]
                for item in evaluation_history
            ) / total_evaluations

            st.write(
                f"**{criterion.capitalize()}**: "
                f"{average:.2f} / 5"
            )

            st.progress(average / 5)

        # Evaluation history
        st.divider()
        st.subheader("📋 Evaluation History")

        for index, item in enumerate(
            reversed(evaluation_history),
            start=1
        ):

            evaluation = item["evaluation"]

            with st.expander(
                f"Evaluation {index} - "
                f"{evaluation['overall_score']} / 5"
            ):

                st.write("**Customer Question:**")
                st.write(item["question"])

                st.write("**Chatbot Answer:**")
                st.write(item["answer"])

                st.write("**Quality Scores:**")

                for criterion in criteria:
                    st.write(
                        f"{criterion.capitalize()}: "
                        f"{evaluation[criterion]} / 5"
                    )

                st.write("**Evaluator Feedback:**")
                st.info(evaluation["feedback"])

    else:
        st.info(
            "No evaluations available. "
            "Start chatting to generate quality scores."
        )


# --------------------------------
# Main Chat Interface
# --------------------------------

if st.session_state.chat_ended:

    st.success(
        "Conversation ended. Your chat history and summary are still available.")

    st.info("Click New Chat in the sidebar to start another conversation.")

else:

    # Display Existing Chat Messages

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # User Input

    prompt = st.chat_input("Ask me anything...")

    # Voice recording
    audio_data = st.audio_input("Record your message")

    if audio_data:

        st.audio(audio_data)

        if st.button("Transcribe Voice", key="transcribe_voice"):

            with st.spinner("Converting speech to text..."):

                transcript = st.session_state.bot.transcribe_audio(
                    audio_data
                )

            if transcript:
                st.session_state.voice_transcript = transcript
            else:
                st.error("Could not transcribe audio.")

    # Display transcribed text
    if st.session_state.get("voice_transcript"):

        st.write("Recognized speech:")
        st.info(st.session_state.voice_transcript)

        if st.button("Send Voice Message", key="send_voice"):

            prompt = st.session_state.voice_transcript
            st.session_state.voice_transcript = ""

    uploaded_image = st.file_uploader(
        "Upload an image",
        type=["png", "jpg", "jpeg"],
        key="image_upload"
    )

    if uploaded_image is not None:

        st.image(
            uploaded_image,
            caption="Uploaded Image",
            width=300
        )

        image_question = st.text_input(
            "What would you like to know about this image?",
            placeholder="Describe this image..."
        )

        if st.button("Analyze Image"):

            if image_question.strip():

                with st.spinner("Analyzing image..."):

                    result = st.session_state.bot.analyze_image(
                        uploaded_image,
                        image_question
                    )

                st.subheader("Image Analysis")
                st.write(result)

            else:
                st.warning("Please enter a question about the image.")

    if prompt:

        # Display User Message

        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user"):
            st.markdown(prompt)

        # Generate Assistant Response

        with st.chat_message("assistant"):

            with st.spinner("GroqBot is thinking..."):

                try:

                    response = st.session_state.bot.bot(prompt)

                    st.markdown(response)
                    # Save Assistant Response

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response
                    })

                except Exception as e:

                    st.error(f"Unable to generate response: {e}")

        # Refresh sidebar and chat history
        st.rerun()
