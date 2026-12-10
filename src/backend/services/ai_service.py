import os
import json
import hashlib
import logging

# Safe .env loader (Works with or without python-dotenv library)
def _load_env_fallback():
    for candidate in [".env", os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")]:
        if os.path.exists(candidate):
            try:
                with open(candidate, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            k, v = k.strip(), v.strip().strip("'").strip('"')
                            if k and k not in os.environ:
                                os.environ[k] = v
            except Exception:
                pass

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    _load_env_fallback()


logger = logging.getLogger(__name__)


class AIEngine:
    """
    MindLoom Lesson Generator strictly following the pedagogical rules:
    1. Each step contains exactly one 'say' and one 'draw'.
    2. 'say' is strictly 1-2 sentences, spoken slowly and clearly by a teacher.
    3. 'draw' type is currently 'text' (general writing/equations).
    """
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY", "")
        self.models = [
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "qwen/qwen3.8-27b",
        ]
        self.client = None
        if self.api_key:
            try:
                from groq import Groq
                self.client = Groq(api_key=self.api_key)
            except Exception as e:
                print(f"[AIEngine Init Warning] {e}")

    def _level_rules(self, level: str) -> str:
        common = (
            "TEACHING RULES FOR EVERY STEP: before any calculation or action, say WHY you are doing it, "
            "not only what you do. Name the idea in plain words. The last step must give the student one "
            "practice question to try (still exactly one say and one draw). "
        )
        levels = {
            "beginner": (
                "STUDENT LEVEL: complete beginner with no prior knowledge. Define every term in plain words the first "
                "time it appears. Start with a simple everyday example or comparison before the formal method. "
                "One small idea per step. Use 7 to 10 steps. Finish with a one-line recap, then the practice question."
            ),
            "intermediate": (
                "STUDENT LEVEL: intermediate, knows the basics. Skip basic definitions. Explain the reasoning behind "
                "each key step in one sentence and point out one common mistake students make. Use 5 to 7 steps."
            ),
            "advanced": (
                "STUDENT LEVEL: advanced, strong background. Be concise. Focus on the underlying principle, why the "
                "method works, an alternative method, and edge cases. Use 4 to 6 steps. End with a challenge question."
            ),
        }
        return common + levels.get(level, levels["beginner"])

    def generate_lesson(self, subject: str, topic: str, voice_lang: str = "Bengali", level: str = "beginner") -> dict:
        subject = subject.strip().lower()
        level_rules = self._level_rules(level)
        topic = topic.strip() or "y = x² - 3x + 2"

        # 1. Groq AI Generation
        if self.client:
            prompt = f"""
You are an expert teacher. Create a step-by-step teaching lesson.
STRICT RULES:
1. Each step MUST contain exactly one "say" and one "draw".
2. "say" MUST be maximum 1-2 sentences, spoken slowly and clearly as a teacher.
3. "draw" MUST be an object. Normally "type": "text" with "content": "text to write on blackboard". ONLY for a step that shows the graph of a function of x, use "type": "graph" with "expression" (Python syntax, variable x, for example x**2 - 3*x + 2), numbers "xmin" and "xmax", and a short "content" caption. Use at most 2 graph steps in a lesson, and only when the topic is about a function or its graph.
4. Language of "say": {voice_lang}.
{level_rules}
Subject: {subject}
Topic: {topic}

Return strictly valid JSON matching this schema:
{{
  "title": "Lesson Title",
  "steps": [
    {{
      "say": "১-২ বাক্যে শিক্ষকের বক্তব্য।",
      "draw": {{
        "type": "text",
        "content": "বোর্ডে যা লেখা হবে"
      }}
    }}
  ]
}}
"""
            for model_name in self.models:
                try:
                    response = self.client.chat.completions.create(
                        model=model_name,
                        messages=[
                            {"role": "system", "content": "You are a Bangladeshi school teacher. Write every say value in Bengali script, warm conversational spoken style like a teacher talking to one student (short sentences, small connecting words such as আচ্ছা, দেখো, তাহলে), using Bengali digits, and phrase maths the way a teacher says it aloud so a text-to-speech voice reads it correctly. The draw content is the text written on the board. Output strictly valid JSON following the exact rules."},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.2,
                        max_completion_tokens=(900 if "qwen" in model_name else 2500),
                        response_format={"type": "json_object"}
                    )
                    content = response.choices[0].message.content
                    lesson = json.loads(content)
                    if "steps" in lesson and len(lesson["steps"]) > 0:
                        # Validate that each step has 'say' and 'draw'
                        valid = True
                        for s in lesson["steps"]:
                            if "say" not in s or "draw" not in s:
                                valid = False
                                break
                        if valid:
                            lesson['_model'] = model_name; return lesson
                except Exception as e:
                    logger.warning("AI provider attempt failed for model %s (%s)", model_name, type(e).__name__)
                    continue

        # 2. Strict Offline Pedagogical Fallback
        fb = self._get_fallback_lesson(subject, topic, voice_lang); fb['_model'] = 'fallback'; return fb

    def _get_fallback_lesson(self, subject: str, topic: str, voice_lang: str) -> dict:
        is_bn = ("bengali" in voice_lang.lower() or "বাংলা" in voice_lang.lower())

        if subject == "math" or any(sym in topic for sym in ["=", "x²", "^2", "+", "-"]):
            return {
                "title": "দ্বিঘাত সমীকরণ সমাধান" if is_bn else "Solving Quadratic Equations",
                "steps": [
                    {
                        "say": "আজ আমরা এই দ্বিঘাত সমীকরণটি সমাধান করব। সমীকরণটি বোর্ডে লক্ষ্য করো।" if is_bn else "Today we will solve this quadratic equation. Look at the equation on the board.",
                        "draw": {
                            "type": "text",
                            "content": f"{topic}"
                        }
                    },
                    {
                        "say": "এখানে x স্কয়ারের সহগ a হলো এক, x এর সহগ b হলো মাইনাস তিন, এবং ধ্রুবক c হলো দুই।" if is_bn else "Here the coefficient a is 1, coefficient b is negative 3, and constant c is 2.",
                        "draw": {
                            "type": "text",
                            "content": "a = 1,  b = -3,  c = 2"
                        }
                    },
                    {
                        "say": "এখন আমরা নিশ্চায়কের মান বের করব। এর মান এক, যা শূন্যের চেয়ে বড়।" if is_bn else "Now we calculate the discriminant. Its value is 1, which is greater than zero.",
                        "draw": {
                            "type": "text",
                            "content": "D = b² - 4ac = (-3)² - 4(1)(2) = 1"
                        }
                    },
                    {
                        "say": "যেহেতু নিশ্চায়ক ধনাত্মক, তাই সমীকরণটির সমাধান হবে x সমান এক এবং x সমান দুই।" if is_bn else "Since the discriminant is positive, the solutions are x equals 1 and x equals 2.",
                        "draw": {
                            "type": "text",
                            "content": "x = 1,  x = 2"
                        }
                    }
                ]
            }
        elif subject == "science":
            return {
                "title": "পানির রাসায়নিক সংকেত ও গঠন" if is_bn else "Chemical Formula of Water",
                "steps": [
                    {
                        "say": "পানির রাসায়নিক সংকেত হলো এইচ টু ও। এটি দুটি হাইড্রোজেন ও একটি অক্সিজেন পরমাণু দিয়ে গঠিত।" if is_bn else "The chemical formula of water is H2O, composed of hydrogen and oxygen.",
                        "draw": {
                            "type": "text",
                            "content": "পানির সংকেত: H₂O"
                        }
                    },
                    {
                        "say": "স্বাভাবিক চাপে পানির স্ফুটনাঙ্ক একশত ডিগ্রি সেলসিয়াস এবং হিমাঙ্ক শূন্য ডিগ্রি সেলসিয়াস।" if is_bn else "At normal pressure, water boils at 100 degrees Celsius and freezes at 0 degrees Celsius.",
                        "draw": {
                            "type": "text",
                            "content": "স্ফুটনাঙ্ক = ১০০°C\nহিমাঙ্ক = ০°C"
                        }
                    }
                ]
            }
        elif subject == "history":
            return {
                "title": "১৯৭১ সালের স্বাধীনতা সংগ্রাম" if is_bn else "The Liberation War of 1971",
                "steps": [
                    {
                        "say": "১৯৭১ সালের সাতই মার্চ বঙ্গবন্ধু শেখ মুজিবুর রহমান স্বাধীনতার ঐতিহাসিক ডাক দেন।" if is_bn else "On March 7, 1971, Bangabandhu gave the historic call for independence.",
                        "draw": {
                            "type": "text",
                            "content": "৭ই মার্চ ১৯৭১: ঐতিহাসিক ভাষণ"
                        }
                    },
                    {
                        "say": "দীর্ঘ নয় মাস রক্তক্ষয়ী যুদ্ধের পর ষোলোই ডিসেম্বর বাংলাদেশ চূড়ান্ত বিজয় লাভ করে।" if is_bn else "After nine months of war, Bangladesh achieved victory on December 16, 1971.",
                        "draw": {
                            "type": "text",
                            "content": "১৬ই ডিসেম্বর ১৯৭১: বিজয় দিবস"
                        }
                    }
                ]
            }
        else:
            return {
                "title": f"{subject.title()}: {topic}",
                "steps": [
                    {
                        "say": f"আজকে আমাদের আলোচ্য বিষয় হলো {topic}। বিষয়টি মনোযোগ দিয়ে দেখো।" if is_bn else f"Today our topic is {topic}. Please pay attention.",
                        "draw": {
                            "type": "text",
                            "content": f"{topic}"
                        }
                    }
                ]
            }
