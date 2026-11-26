"""
MindLoom Central AI Engine (Pedagogy Brain)
Groq API ব্যবহার করে - বিভিন্ন বিষয়ের জন্য বিভিন্ন মডেল।
(Relative Import ফিক্স সহ)
"""

import os
import sys
import json
import re
from pathlib import Path
from dotenv import load_dotenv

# প্রজেক্টের রুট পাথ সিস্টেমে যোগ করা (Direct run এর জন্য)
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent
sys.path.insert(0, str(project_root))

try:
    from groq import Groq
except ImportError:
    print("❌ Groq লাইব্রেরি পাওয়া যায়নি। 'pip install groq' রান করুন।")
    sys.exit(1)

# .env ফাইল থেকে API Key লোড করি
load_dotenv()

# আপনার Groq অ্যাকাউন্টে থাকা মডেলগুলোর ভিত্তিতে ম্যাপিং
SUBJECT_MODELS = {
    "math": "qwen/qwen3.8-27b",
    "physics": "qwen/qwen3.8-27b",
    "chemistry": "qwen/qwen3.8-27b",
    "biology": "qwen/qwen3.8-27b",
    "bangla": "qwen/qwen3.8-27b",
    "english": "openai/gpt-oss-120b",
    "history": "qwen/qwen3.8-27b",
    "civics": "qwen/qwen3.8-27b",
    "geography": "qwen/qwen3.8-27b",
    "economics": "qwen/qwen3.8-27b",
    "computer": "openai/gpt-oss-120b",
    "music": "qwen/qwen3.8-27b",
    "default": "qwen/qwen3.8-27b"
}

class AIEngine:
    """সেন্ট্রাল AI Brain"""
    
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key or api_key == "your_groq_api_key_here":
            raise ValueError("❌ GROQ_API_KEY সেট করা হয়নি। .env ফাইল চেক করুন।")
        
        self.client = Groq(api_key=api_key)
    
    def get_model_for_subject(self, subject: str) -> str:
        return SUBJECT_MODELS.get(subject.lower(), SUBJECT_MODELS["default"])
    
    def ask(self, subject: str, topic: str, instruction: str, 
            expected_format: str = "json", temperature: float = 0.3) -> dict:
        
        # Safe import for prompts
        try:
            from src.core.prompts import get_system_prompt
        except ImportError:
            from prompts import get_system_prompt
            
        system_prompt = get_system_prompt(subject)
        model = self.get_model_for_subject(subject)
        
        user_message = f"বিষয়: {subject}\nটপিক: {topic}\n\nনির্দেশ:\n{instruction}\n\n{self._format_instruction(expected_format)}"
        
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                temperature=temperature,
                max_tokens=4000
            )
            
            content = response.choices[0].message.content
            print(f"✅ [{subject.upper()}] মডেল '{model}' ব্যবহার করে উত্তর দেওয়া হয়েছে।")
            
            if expected_format == "json":
                return self._parse_json(content)
            else:
                return {"text": content}
                
        except Exception as e:
            print(f"❌ AI Engine Error: {e}")
            return {"error": str(e)}
    
    def _format_instruction(self, expected_format: str) -> str:
        if expected_format == "json":
            return "আপনাকে অবশ্যই শুধুমাত্র একটি valid JSON object রিটার্ন করতে হবে। কোনো অতিরিক্ত টেক্সট, markdown, বা ব্যাখ্যা যোগ করবেন না। শুধু JSON।"
        return ""
    
    def _parse_json(self, content: str) -> dict:
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            clean = re.sub(r'^```json\s*|\s*```$', '', content.strip(), flags=re.MULTILINE)
            clean = re.sub(r'^```\s*|\s*```$', '', clean.strip(), flags=re.MULTILINE)
            try:
                return json.loads(clean)
            except json.JSONDecodeError as e:
                print(f"❌ JSON Parse Error: {e}")
                return {"error": "JSON parse failed", "raw": content}

    def test_connection(self) -> bool:
        try:
            response = self.client.chat.completions.create(
                model=SUBJECT_MODELS["default"],
                messages=[{"role": "user", "content": "হ্যালো, এক কথায় উত্তর দিন: আপনি কে?"}],
                max_tokens=30
            )
            print(f"✅ Groq সংযোগ সফল! রেসপন্স: {response.choices[0].message.content}")
            return True
        except Exception as e:
            print(f"❌ Groq সংযোগ ব্যর্থ: {e}")
            return False

def get_ai_engine() -> AIEngine:
    return AIEngine()

# ==========================================
# মেইন ব্লক (এখন ১০০% কাজ করবে)
# ==========================================
if __name__ == "__main__":
    print("🚀 ai_engine.py স্ক্রিপ্ট শুরু হয়েছে...")
    print("=" * 60)
    try:
        engine = get_ai_engine()
        
        if not engine.test_connection():
            print("❌ সংযোগ ব্যর্থ")
            sys.exit(1)
        
        print("\n🔢 গণিতের টেস্ট (qwen/qwen3.8-27b ব্যবহার হবে):")
        print("-" * 60)
        
        result = engine.ask(
            subject="math",
            topic="দ্বিঘাত সমীকরণ",
            instruction="y = x² - 3x + 2 সমীকরণটি ধাপে ধাপে সমাধান করুন। JSON ফরম্যাটে রিটার্ন করুন: {'equation_readable': '...', 'steps': [{'x': 0.0, 'y': 2.0, 'explanation_bn': '...'}]}",
            expected_format="json"
        )
        
        if "error" in result:
            print(f"❌ এরর: {result['error']}")
        else:
            print("\n✅ সফলভাবে জেনারেট হয়েছে:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            
        print("=" * 60)
        print("🎉 AI Engine সম্পূর্ণ প্রস্তুত!")
        
    except Exception as e:
        print(f"❌ Test Error: {e}")
        import traceback
        traceback.print_exc()