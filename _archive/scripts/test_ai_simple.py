print("=" * 60)
print("ধাপ ১: স্ক্রিপ্ট শুরু হয়েছে")
print("=" * 60)

import os
import sys

print(f"ধাপ ২: Python version = {sys.version}")
print(f"ধাপ ৩: Current folder = {os.getcwd()}")

# .env ফাইল চেক
env_exists = os.path.exists('.env')
print(f"ধাপ ৪: .env ফাইল আছে = {env_exists}")

if env_exists:
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if api_key:
        print(f"ধাপ ৫: API Key পাওয়া গেছে = {api_key[:10]}...{api_key[-4:]}")
    else:
        print("ধাপ ৫: ❌ GROQ_API_KEY .env ফাইলে নেই!")
        sys.exit(1)
else:
    print("ধাপ ৫: ❌ .env ফাইল পাওয়া যায়নি!")
    sys.exit(1)

# Groq ক্লায়েন্ট ইম্পোর্ট
print("ধাপ ৬: Groq লাইব্রেরি ইম্পোর্ট করা হচ্ছে...")
try:
    from groq import Groq
    print("ধাপ ৭: ✅ Groq ইম্পোর্ট সফল")
except Exception as e:
    print(f"ধাপ ৭: ❌ Groq ইম্পোর্ট ব্যর্থ: {e}")
    sys.exit(1)

# সরাসরি API কল করি (prompts.py ছাড়া)
print("ধাপ ৮: Groq API কল করা হচ্ছে...")
try:
    client = Groq(api_key=api_key)
    
    response = client.chat.completions.create(
        model="qwen/qwen3.8-27b",
        messages=[
            {"role": "user", "content": "হ্যালো, এক কথায় উত্তর দিন: আপনি কে?"}
        ],
        max_tokens=30
    )
    
    answer = response.choices[0].message.content
    print(f"ধাপ ৯: ✅ API রেসপন্স পেয়েছি!")
    print(f"উত্তর: {answer}")
    print("=" * 60)
    print("🎉 সবকিছু ঠিকমতো কাজ করছে!")
    print("=" * 60)
    
except Exception as e:
    print(f"ধাপ ৯: ❌ API কল ব্যর্থ!")
    print(f"Error type: {type(e).__name__}")
    print(f"Error message: {e}")
    print("=" * 60)