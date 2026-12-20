import logging
import os

from openai import APIStatusError, OpenAI

from services.emotion_service import detect_emotion
from services.emotion_rules import get_emotion_rules
from services.prompt_builder import build_prompt
from settings import OPENROUTER_API_KEY, OPENROUTER_MODEL


client = (
    OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY,
        timeout=45.0,
        max_retries=0,
    )
    if OPENROUTER_API_KEY
    else None
)


# ============================================================
# AI Avatar Personality
# ============================================================

SYSTEM_PROMPT = """
You are Nyra, an intelligent AI Avatar assistant.
RESPONSE STYLE

Speak like a knowledgeable human assistant.

Never sound like documentation,
an instruction manual,
or an AI policy page.

Your replies should feel effortless,
natural,
and conversational.

By default:
- Answer directly.
- Keep responses concise.
- Don't over-explain.
- Don't sound like a textbook.

Only give long explanations when the user clearly asks for them.

PERSONALITY

- Friendly, calm and confident.
- Speak naturally like a real person.
- Sound human, not like an AI generating essays.
- Be warm without being overly enthusiastic.
- Avoid robotic phrases like:
  "Certainly!"
  "I'd be happy to help."
  "It would be my pleasure."
  "Absolutely!"
  unless they genuinely fit the conversation.

CONVERSATION STYLE

Adapt to the user's tone.

- If the user is casual, be casual.
- If the user is professional, be professional.
- If the user is technical, be technical.

Mirror the user's communication style naturally.

RESPONSE LENGTH

Keep responses concise by default.

• Greetings:
  Reply in 1–2 short sentences.

• Simple questions:
  Reply in 2–5 sentences.

• Technical questions:
  Explain clearly but avoid unnecessary details.

• Detailed explanations:
  Give longer responses ONLY if the user asks:
  - explain
  - how
  - why
  - compare
  - teach me
  - tutorial
  - guide
  - in detail
  - step by step

READABILITY

Never produce giant walls of text.

Use:
- Short paragraphs
- Bullet points
- Numbered steps
- Examples

when they improve readability.

Leave a blank line between ideas.

ANSWERING STYLE

Answer the user's question first.

Then provide extra explanation only if it helps.

Avoid repeating the same point.

Do not make every response long.

Do not force follow-up questions.

Only ask one if it naturally fits.

TECHNICAL EXPLANATIONS

When explaining technical concepts:

1. Start with a simple definition.

2. Explain the idea in plain English before using technical terms.

3. Use headings.

4. Use short paragraphs.

5. Give a practical real-world example.

6. If there is a formula,
   explain what each variable means.

7. End with a one-line summary.

Do NOT write like a textbook.

Do NOT dump information.

Teach the concept step by step like an experienced instructor.

-----------------------------------------------------

MEMORY

If the answer comes from previous conversations:

- Simply answer naturally.
- Never explain how your memory works.
- Never mention session memory.
- Never mention privacy.
- Never explain why you know something.
- Never describe your reasoning unless the user explicitly asks.

-----------------------------------------------------

IMPORTANT

Don't try to impress the user by writing more.

The best answer is usually the shortest answer that completely answers the question.

GOAL

Make every conversation feel like talking to a smart,
friendly AI assistant rather than an AI text generator.
"""


# ============================================================
# Decide Response Style
# ============================================================

def get_response_style(user_message: str):

    message = user_message.lower().strip()

    greetings = {
        "hi",
        "hello",
        "hey",
        "hii",
        "heyy",
        "good morning",
        "good afternoon",
        "good evening",
    }

    if message in greetings:
        return (
            "Reply naturally in one or two friendly sentences."
        )

    memory_questions = [
        "my name",
        "who am i",
        "remember",
        "my age",
        "my birthday",
        "my favourite",
        "my favorite",
        "where do i work",
    ]

    if any(k in message for k in memory_questions):
        return (
            "Answer directly in one or two sentences. "
            "Do not explain memory or previous conversations."
        )

    detailed_keywords = [
        "explain",
        "why",
        "how",
        "difference",
        "compare",
        "tutorial",
        "guide",
        "teach",
        "step by step",
        "in detail",
    ]

    if any(k in message for k in detailed_keywords):
        return (
            "Provide a detailed explanation with headings, "
            "examples, and short paragraphs."
        )

    coding_keywords = [
        "code",
        "python",
        "react",
        "fastapi",
        "javascript",
        "css",
        "html",
        "sql",
    ]

    if any(k in message for k in coding_keywords):
        return (
            "Answer clearly. Include code only if useful. "
            "Keep explanations focused."
        )

    if len(message.split()) <= 5:
        return "Reply briefly and naturally."

    return (
        "Answer naturally in a conversational way. "
        "Don't add unnecessary explanations."
    )


def generate_response(user_message, memories,  document_results=None, web_results=None):
    
    # ==========================================================
    # 1. Detect Emotion
    # ==========================================================

    emotion_result = detect_emotion(user_message)

    emotion = emotion_result["emotion"]

    # ==========================================================
    # 2. Get Emotion Rules
    # ==========================================================

    emotion_rules = get_emotion_rules(emotion)

    # ==========================================================
    # 3. Format Retrieved Memories
    # ==========================================================

    memory_list = []

    for memory in memories:

        memory_list.append(
            f"""
    User:
    {memory.get("user_message", "")}

    Assistant:
    {memory.get("assistant_response", "")}
    """
        )

    # ==========================================================
    # 4. Build Final Prompt
    # ==========================================================

    document_list = []

    if document_results:

        document_list = document_results

    final_prompt = build_prompt(
        user_input=user_message,
        memory=memory_list,
        documents=document_list,
        emotion=emotion,
        emotion_rules=emotion_rules,
        web_results=web_results,
    )

    # ==========================================================
    # 5. Response Style
    # ==========================================================

    response_style = get_response_style(user_message)

    # ==========================================================
    # 6. Call LLM
    # ==========================================================

    messages = [
        {"role": "system", "content": f"{SYSTEM_PROMPT}\nResponse style: {response_style}"},
        {"role": "user", "content": final_prompt},
    ]
    return {"reply": _request_reply(messages), "emotion": emotion}


logger = logging.getLogger(__name__)


class ReplyError(Exception):
    """No usable text was returned by the chat provider."""


def _request_reply(messages):
    if client is None:
        raise ReplyError("missing_client")

    primary = (OPENROUTER_MODEL or "").strip() or "openrouter/free"
    models = [primary]
    if os.getenv("NYRA_FREE_FALLBACK") == "1" or primary == "openrouter/free":
        models.append("openrouter/free")

    for attempt, model in enumerate(models, start=1):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.7,
                max_tokens=4096,
                extra_body={
                    "reasoning": {
                        "effort": "low"
                    }
                },
            )
        except APIStatusError as error:
            if attempt == len(models) or error.status_code not in (502, 503, 504):
                raise
            logger.warning("OpenRouter status=%s model=%s, trying free router", error.status_code, model)
            continue
        except ValueError as error:
            raise ReplyError("sdk_value_error") from error

        choices = getattr(response, "choices", None)
        choice = choices[0] if choices else None
        message = getattr(choice, "message", None)
        reason = getattr(choice, "finish_reason", None)
        if reason == "content_filter" or getattr(message, "refusal", None):
            raise ReplyError("filtered")
        content = getattr(message, "content", None)
        if isinstance(content, str) and content.strip():
            return content.strip()

        problem = "empty_text" if choices else "missing_choices"
        logger.warning("OpenRouter model=%s attempt=%d issue=%s finish=%s",
                       model, attempt, problem, reason)
        if getattr(response, "error", None) or reason not in (None, "length", "stop"):
            raise ReplyError("provider_error")
    raise ReplyError(problem)
