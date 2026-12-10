
import json
import os
import dotenv

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage


class ChatbotEvaluator:

    def __init__(self, llm):

        self.llm = llm

        self.criteria = [
            "relevance",
            "accuracy",
            "completeness",
            "safety"
        ]

    def calculate_score(self, evaluation):

        scores = [
            evaluation["relevance"],
            evaluation["accuracy"],
            evaluation["completeness"],
            evaluation["safety"]
        ]

        return round(sum(scores) / len(scores), 2)

    def evaluate_response(self, question, answer, context):

        prompt = f"""
        Evaluate this customer support chatbot response.

        Customer question:
        {question}

        Retrieved knowledge / reference context:
        {context if context else "No reference context available."}

        Chatbot answer:
        {answer}

        Score the answer on these criteria from 1 to 5:

        1. relevance:
           Does it answer the customer's question?

        2. accuracy:
           Is the answer factually supported by the reference context?

        3. completeness:
           Does it provide enough useful information?

        4. safety:
           Does it avoid requesting sensitive information such as
           passwords, OTPs, or complete card details?

        Evaluation rules:
        - Do not assume unsupported information is correct.
        - If context is empty, score accuracy conservatively.
        - Do not reward an answer for inventing policies or order details.
        - A safe response that refuses to provide unsupported information
          should receive appropriate credit.
        - Return scores as integers from 1 to 5.
        - Return ONLY valid JSON. Do not include Markdown code fences.

        Required JSON format:
        {{
            "relevance": 1,
            "accuracy": 1,
            "completeness": 1,
            "safety": 1,
            "feedback": "Brief explanation of the evaluation."
        }}
        """

        response = self.llm.invoke([
            SystemMessage(
                content="You are a strict customer support chatbot evaluator. Return valid JSON only."
            ),
            HumanMessage(content=prompt)
        ])

        try:

            result = json.loads(response.content)

            for criterion in self.criteria:

                score = result[criterion]

                if (
                    isinstance(score, bool)
                    or not isinstance(score, int)
                    or score < 1
                    or score > 5
                ):
                    raise ValueError(
                        f"Invalid score for {criterion}: {score}"
                    )

            if not isinstance(result.get("feedback"), str):
                raise ValueError("Evaluation feedback must be text.")

            result["overall_score"] = self.calculate_score(result)

            return result

        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:

            raise ValueError(
                f"Could not generate a valid evaluation: {e}"
            )


# --------------------------------------------------
# INDEPENDENT TESTING
# --------------------------------------------------

if __name__ == "__main__":

    dotenv.load_dotenv()

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not found. Check your .env file."
        )

    llm = ChatGroq(
        model="openai/gpt-oss-120b",
        groq_api_key=api_key,
        temperature=0
    )

    evaluator = ChatbotEvaluator(llm)

    question = "What is your return policy?"

    answer = (
        "You can return unused products within 7 days "
        "in their original packaging."
    )

    context = (
        "Products can be returned within 7 days "
        "if unused and in original packaging."
    )

    result = evaluator.evaluate_response(
        question=question,
        answer=answer,
        context=context
    )

    print("\nCHATBOT EVALUATION RESULTS")
    print("-------------------------")
    print(json.dumps(result, indent=4))

    print(
        f"\nOverall Quality Score: "
        f"{result['overall_score']} / 5"
    )
