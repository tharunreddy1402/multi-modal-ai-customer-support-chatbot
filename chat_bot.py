import dotenv
import os
import re
import uuid
import requests
import tiktoken
import base64
from evaluation import ChatbotEvaluator
from database import ChatbotDatabase
from groq import Groq
from rag import KnowledgeBase
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    convert_to_messages
)


dotenv.load_dotenv()


class ChatBot:

    def __init__(self):

        self.llm = ChatGroq(
            model="openai/gpt-oss-120b",
            groq_api_key=os.getenv("GROQ_API_KEY"),
            temperature=0.7
        )

        self.vision_client = Groq(
            api_key=os.getenv("GROQ_API_KEY")
        )

        self.knowledge_base = KnowledgeBase()

# Initialize database first
        self.database = ChatbotDatabase()

        # Create a new conversation ID
        self.conversation_id = str(uuid.uuid4())

        # Create conversation in SQLite
        self.database.create_conversation(
            self.conversation_id
        )
        # Initialize conversation history
        self.messages = [
            {
                "role": "system",
                "content":
                '''You are a helpful assistant.
                Your name is GroqBot.
                Introduce yourself at the beginning.'''
            }
        ]

        # Initialize token counter
        self.total_tokens = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.iteration = 0

        # Conversation summarization
        self.summary_interval = 5
        self.recent_message_count = 6
        self.summary = ""

        # Customer memory
        self.customer_memory = ""

        # Intent detection
        self.last_intent = "general"

        # Chatbot evaluation
        self.evaluator = ChatbotEvaluator(self.llm)
        self.last_evaluation = None
        self.evaluation_history = []

    def summarize_messages(self, force=False):

        # Generate summary every 5 iterations unless forced
        if not force and self.iteration % self.summary_interval != 0:
            return

        try:

            # Exclude existing system messages
            other_messages = [
                m for m in self.messages
                if m["role"] != "system"
            ]

            if not other_messages:
                return

            # Regular summary: summarize older messages
            if force:
                messages_to_summarize = other_messages
                recent_messages = []
            else:
                messages_to_summarize = other_messages[
                    :-self.recent_message_count
                ]

                recent_messages = other_messages[
                    -self.recent_message_count:
                ]

            if not messages_to_summarize:
                return

            # Include previous summary for continuity
            summary_prompt = f"""
            Previous conversation summary:
            {self.summary}

            Summarize the following conversation.
            Capture important questions, answers, context
            and key information.

            Conversation:
            {messages_to_summarize}
            """

            response = self.llm.invoke([
                SystemMessage(
                    content="You are a conversation summarization assistant."
                ),
                HumanMessage(content=summary_prompt)
            ])

            self.summary = response.content
            self.database.save_summary(
                self.conversation_id,
                self.summary
            )
            # Extract important customer details
            memory_prompt = f"""
            Extract important customer information from this conversation.

            Focus on:
            - Order IDs
            - Product names
            - Customer issues
            - Important preferences
            - Relevant details needed for future responses

            Previous customer memory:
            {self.customer_memory}

            Conversation summary:
            {self.summary}

            Return only important facts. Do not invent information.
            """

            memory_response = self.llm.invoke([
                SystemMessage(
                    content="You are a customer information memory assistant."
                ),
                HumanMessage(content=memory_prompt)
            ])

            self.customer_memory = memory_response.content
            self.database.save_customer_memory(
                self.conversation_id,
                self.customer_memory
            )

            # Keep the original system instruction
            system_messages = [
                m for m in self.messages
                if m["role"] == "system"
                and not m["content"].startswith(
                    "Summary of the conversation so far:"
                )
            ]

            # Update internal conversation context
            summary_message = {
                "role": "system",
                "content": (
                    "Summary of the conversation so far:\n"
                    + self.summary
                )
            }

            self.messages = [
                *system_messages,
                summary_message,
                *recent_messages
            ]

            print("Conversation summary updated successfully.")

        except Exception as e:

            # A summary failure should not destroy the chat
            print(f"Summary generation error: {e}")

    def update_customer_memory(self, user_message, assistant_response):

        try:
            memory_prompt = f"""
            You maintain memory for a customer support chatbot.

            Previous customer memory:
            {self.customer_memory}

            Latest customer message:
            {user_message}

            Latest assistant response:
            {assistant_response}

            Extract and retain useful customer details:
            - Order IDs
            - Product names
            - Customer issues
            - Relevant preferences
            - Important details needed for future questions

            Return the COMPLETE updated customer memory.
            Preserve useful information from previous memory.
            Do not invent facts.
            If there are no useful details, retain previous memory.
            """

            response = self.llm.invoke([
                SystemMessage(
                    content="You are a customer memory management assistant."
                ),
                HumanMessage(content=memory_prompt)
            ])

            self.customer_memory = response.content.strip()
            self.database.save_customer_memory(
                self.conversation_id,
                self.customer_memory
            )

            print("Customer memory updated successfully.")

        except Exception as e:
            print(f"Customer memory update error: {e}")

    def get_summary(self):
        for message in self.messages:
            if (
                message["role"] == "system"
                and message["content"].startswith(
                    "Summary of the conversation so far:"
                )
            ):
                return message["content"].replace(
                    "Summary of the conversation so far:\n",
                    "",
                    1
                )
        return ""

    def classify_intent(self, message):
        classifier_prompt = """
        You are an intent classification assistant for a customer
        support chatbot.

        Classify the customer's message into exactly ONE category:

        greeting
        order_inquiry
        return_request
        payment_issue
        technical_support
        product_inquiry
        general

        Rules:
        - greeting: hello, hi, good morning, etc.
        - order_inquiry: order status, delivery, tracking.
        - return_request: returns, refunds, exchanges.
        - payment_issue: failed payments, billing, transactions.
        - technical_support: login, password, application errors.
        - product_inquiry: product details, features, pricing.
        - general: anything that doesn't fit the categories.

        Return ONLY the category name.
        """

        response = self.llm.invoke([
            SystemMessage(content=classifier_prompt),
            HumanMessage(content=message)
        ])

        intent = response.content.strip().lower()

        allowed_intents = {
            "greeting",
            "order_inquiry",
            "return_request",
            "payment_issue",
            "technical_support",
            "product_inquiry",
            "general"
        }

        # Extract the category if the model adds extra text.
        match = re.search(
            r"\b(" + "|".join(allowed_intents) + r")\b",
            intent
        )

        if match:
            return match.group(1)

        return "general"

    def generate_routed_response(self, intent, context):

        route_instructions = {

            "greeting": """
            Respond warmly and professionally.
            Introduce yourself if this is the beginning of the conversation.
            """,

            "order_inquiry": """
            The customer needs help with an order.
            Ask for their order ID if it is not provided.
            Do not invent order status or delivery information.
            """,

            "return_request": """
            The customer needs help with a return, refund or exchange.
            Ask for the relevant order ID and reason.
            Do not claim that a refund or return has been processed.
            """,

            "payment_issue": """
            The customer has a payment-related issue.
            Ask what happened and whether the transaction was successful.
            Never request passwords, OTPs or full card details.
            Do not claim to have processed a payment.
            """,

            "technical_support": """
            The customer needs technical assistance.
            Provide clear, step-by-step troubleshooting instructions.
            Ask for the error message if necessary.
            """,

            "product_inquiry": """
            The customer wants product information.
            Answer using available conversation context.
            Do not invent product specifications or prices.
            Ask which product they mean if unclear.
            """,

            "general": """
            Answer the customer's question helpfully and professionally.
            """
        }

        instructions = route_instructions.get(
            intent,
            route_instructions["general"]
        )

        rag_prompt = f"""
        You are a professional customer support AI assistant.

        CUSTOMER INTENT:
        {intent}

        ROUTING INSTRUCTIONS:
        {instructions}

        RETRIEVED KNOWLEDGE BASE INFORMATION:
        {context}

        RULES:
        1. Use retrieved knowledge when relevant to the customer's question.
        2. Use PREVIOUS CUSTOMER MEMORY to understand earlier messages
        and follow-up questions.
        3. Use conversation history to maintain continuity.
        4. Treat LIVE ORDER API INFORMATION as the authoritative
        source for order status.
        5. Never invent company policies, prices, order statuses or facts.
        6. If information is unavailable, clearly inform the customer.
        7. Ask a relevant follow-up question when necessary.
        8. Never request passwords, OTPs or complete card details.
        9. Never claim an action was completed unless it actually happened.
        10. Respond professionally and clearly."""

        conversation = convert_to_messages(self.messages)

        response = self.llm.invoke(
            [
                SystemMessage(content=rag_prompt)
            ] + conversation
        )

        return response

    def retrieve_context(self, query, intent):

        category = self.select_knowledge_category(intent)

        if category is None:
            return ""

        documents = self.knowledge_base.search(
            query,
            category=category,
            k=3
        )

        if not documents:
            return ""

        context = []

        for doc in documents:
            context.append(
                f"Source: {doc.metadata.get('source', 'Unknown')}\n"
                f"Content: {doc.page_content}"
            )

        return "\n\n".join(context)

    def get_live_order_status(self, order_id):

        try:
            api_base_url = os.getenv(
                "ORDER_API_URL",
                "http://127.0.0.1:8000"
            ).rstrip("/")

            response = requests.get(
                f"{api_base_url}/orders/{order_id}",
                timeout=10
            )
            if response.status_code == 404:
                return "Order not found. Please verify your order ID."

            response.raise_for_status()

            return response.json()

        except requests.RequestException as e:
            return f"Order service is currently unavailable: {e}"

    def extract_order_id(self, message):
        # First, search the latest customer message
        match = re.search(r"\bORD\d+\b", message.upper())

        if match:
            return match.group(0)

        # If not found, search saved customer memory
        match = re.search(
            r"\bORD\d+\b",
            self.customer_memory.upper()
        )

        if match:
            return match.group(0)

        return None

    def analyze_image(self, uploaded_image, question):

        try:
            # Step 1: Read uploaded image
            image_bytes = uploaded_image.getvalue()

            # Step 2: Convert image to Base64
            base64_image = base64.b64encode(
                image_bytes
            ).decode("utf-8")

            # Step 3: Get image format
            image_type = uploaded_image.type or "image/jpeg"

            # Step 4: Send image and question to vision model
            response = self.vision_client.chat.completions.create(
                model="qwen/qwen3.8-27b",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": question
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": (
                                        f"data:{image_type};base64,"
                                        f"{base64_image}"
                                    )
                                }
                            }
                        ]
                    }
                ],
                max_completion_tokens=1024
            )

            # Step 5: Return image analysis
            return response.choices[0].message.content

        except Exception as e:
            return f"Image analysis failed: {str(e)}"

    def transcribe_audio(self, uploaded_audio):

        try:
            # Step 1: Read uploaded audio
            audio_bytes = uploaded_audio.getvalue()

            # Step 2: Send audio to Groq Whisper
            transcription = self.vision_client.audio.transcriptions.create(
                file=(
                    uploaded_audio.name,
                    audio_bytes,
                    uploaded_audio.type or "audio/wav"
                ),
                model="whisper-large-v3-turbo",
                response_format="json"
            )

            # Step 3: Return transcribed text
            return transcription.text

        except Exception as e:
            print(f"Audio transcription error: {e}")
            return None

    def bot(self, message):

        self.messages.append({
            "role": "user",
            "content": message
        })
        user_message_saved = False
        assistant_message_added = False

        try:
            # Step 1: Classify customer intent
            intent = self.classify_intent(message)
            self.last_intent = intent

            live_context = ""

            if intent == "order_inquiry":
                order_id = self.extract_order_id(message)

                if order_id:
                    live_context = str(
                        self.get_live_order_status(order_id)
                    )
                else:
                    live_context = "Ask the customer for their order ID."

            # Step 2: Retrieve relevant knowledge
            context = self.retrieve_context(message, intent)

            if live_context:
                context += (
                    "\n\nLIVE ORDER API INFORMATION:\n"
                    + live_context
                )

            # Step 3: Add customer memory
            if self.customer_memory:
                context += (
                    "\n\nPREVIOUS CUSTOMER MEMORY:\n"
                    + self.customer_memory
                )

            # Step 4: Generate chatbot response ONCE
            response = self.generate_routed_response(
                intent,
                context
            )

            response_text = response.content

            # Step 5: Save assistant response
            self.messages.append({
                "role": "assistant",
                "content": response_text
            })
            assistant_message_added = True

            self.database.save_message_pair(
                self.conversation_id,
                message,
                response_text
            )

            user_message_saved = True
            # Step 6: Evaluate chatbot response
            print("\nStarting chatbot evaluation...")

            try:
                evaluation = self.evaluator.evaluate_response(
                    question=message,
                    answer=response_text,
                    context=context
                )

                self.last_evaluation = evaluation

                self.evaluation_history.append({
                    "question": message,
                    "answer": response_text,
                    "evaluation": evaluation
                })

                self.database.save_evaluation(
                    self.conversation_id,
                    message,
                    response_text,
                    evaluation
                )

                print("\nChatbot Evaluation:")
                print(evaluation)

            except Exception as e:
                print(f"\nEvaluation failed: {e}")
                self.last_evaluation = None

            # Step 7: Update customer memory
            self.update_customer_memory(
                message,
                response_text
            )

            # Step 8: Track response token usage
            usage = response.usage_metadata or {}

            input_tokens = usage.get("input_tokens", 0)
            output_tokens = usage.get("output_tokens", 0)

            self.input_tokens += input_tokens
            self.output_tokens += output_tokens

            self.total_tokens += usage.get(
                "total_tokens",
                input_tokens + output_tokens
            )

            self.iteration += 1

            # Save token usage to SQLite
            self.database.save_token_usage(
                self.conversation_id,
                self.input_tokens,
                self.output_tokens,
                self.total_tokens,
                self.iteration
            )

            # Step 9: Update conversation summary
            self.summarize_messages()

            return response_text

        except Exception:
            # Remove an unsaved assistant response from memory
            if assistant_message_added and not user_message_saved:
                self.messages.pop()

            # Preserve the user's message if the response failed
            if not user_message_saved:
                try:
                    self.database.save_message(
                        self.conversation_id,
                        "user",
                        message
                    )
                except Exception as db_error:
                    print(f"Database save failed: {db_error}")

            raise

    def chat(self):
        encoding = tiktoken.get_encoding("cl100k_base")
        while True:
            user_input = input(
                "Ask me a question:(type 'q' to exit) ").strip().lower()

            if user_input == 'q':
                print("Exiting the chat. Goodbye!")
                break
            # print(len(encoding.encode(user_input)))
            response = self.bot(user_input)
            print(response)

    def select_knowledge_category(self, intent):

        routing = {
            "order_inquiry": "faq",
            "return_request": "faq",
            "payment_issue": "faq",
            "product_inquiry": "products",
            "technical_support": "policies",
            "greeting": None,
            "general": "faq"
        }

        return routing.get(intent, "faq")

    def report(self):
        for message in self.messages:
            print(message)
        print(f"Total tokens used: {self.total_tokens}")
        print(
            f'$ {(self.input_tokens * 0.05 + self.output_tokens * 0.08) / 1000000}')


def main():
    bot = ChatBot()
    bot.chat()
    bot.report()


if __name__ == "__main__":
    main()
