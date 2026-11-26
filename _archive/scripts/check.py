print("✅ ১. Python স্ক্রিপ্ট রান শুরু হয়েছে।")

import sys
print(f"✅ ২. Python ভার্সন: {sys.version}")

try:
    import edge_tts
    print("✅ ৩. edge_tts সফলভাবে ইম্পোর্ট হয়েছে।")
except Exception as e:
    print(f"❌ ৩. edge_tts ইম্পোর্ট করতে ব্যর্থ: {e}")

try:
    import asyncio
    print("✅ ৪. asyncio সফলভাবে ইম্পোর্ট হয়েছে।")
except Exception as e:
    print(f"❌ ৪. asyncio ইম্পোর্ট করতে ব্যর্থ: {e}")

print("✅ ৫. স্ক্রিপ্ট শেষ।")