import sys

print("➡️ ধাপ ১: স্ক্রিপ্ট শুরু হয়েছে")

try:
    import asyncio
    print("➡️ ধাপ ২: asyncio ইম্পোর্ট সফল")
    import edge_tts
    print("➡️ ধাপ ৩: edge_tts ইম্পোর্ট সফল")
    from pathlib import Path
    print("➡️ ধাপ ৪: Path ইম্পোর্ট সফল")
except Exception as e:
    print(f"❌ ইম্পোর্ট এরর: {e}")
    sys.exit(1)

print("➡️ ধাপ ৫: ফাংশন ডিফাইন করা হচ্ছে...")

async def test_voice():
    print("➡️ ধাপ ৬: async ফাংশনের ভেতরে প্রবেশ করা হয়েছে")
    try:
        text = "স্বাগতম"
        print("➡️ ধাপ ৭: Communicate অবজেক্ট তৈরি করা হচ্ছে...")
        communicate = edge_tts.Communicate(
            text=text, 
            voice="bn-BD-NabanitaNeural"
        )
        print("➡️ ধাপ ৮: save() ফাংশন কল করা হচ্ছে (এখানে একটু সময় লাগতে পারে)...")
        await communicate.save("test_output.mp3")
        print("➡️ ধাপ ৯: save() সফলভাবে সম্পন্ন হয়েছে!")
        
        if Path("test_output.mp3").exists():
            print(f"✅ সাকসেস! ফাইল তৈরি হয়েছে: test_output.mp3")
        else:
            print("❌ ফাইল তৈরি হয়নি।")
            
    except Exception as e:
        print(f"❌ ASYNC এরর: {e}")
        import traceback
        traceback.print_exc()

print("➡️ ধাপ ১০: asyncio.run() কল করা হচ্ছে...")

try:
    asyncio.run(test_voice())
    print("➡️ ধাপ ১১: asyncio.run() সফলভাবে শেষ হয়েছে।")
except Exception as e:
    print(f"❌ RUN এরর: {e}")

print("➡️ ধাপ ১২: স্ক্রিপ্ট সম্পূর্ণভাবে শেষ।")