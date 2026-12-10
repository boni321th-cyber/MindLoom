"""School-level music theory lesson engine; no audio playback or copyrighted compositions."""
def music_lesson(topic, level="beginner"):
    t=(topic or "").lower()
    if not any(k in t for k in ("স্বর","তাল","ছন্দ","সঙ্গীত","সংগীত","music","rhythm","note","scale")):
        return None
    title="সংগীতের স্বর, তাল ও ছন্দ"
    parts=[
      ("স্বর","সুরের নির্দিষ্ট উচ্চতাকে স্বর বলা হয়; স্বরের বিন্যাসে সুরের কাঠামো তৈরি হয়।"),
      ("তাল","সময়ের নিয়মিত মাত্রাবিন্যাস সংগীতে তাল তৈরি করে।"),
      ("লয়","গানের গতি ধীর, মধ্য বা দ্রুত হতে পারে; একে লয়ের ধরন বলা হয়।"),
      ("ছন্দ","ধ্বনি ও বিরতির নিয়মিত বিন্যাস সংগীতের ছন্দকে গঠন করে।"),
    ]
    steps=[{"say":"আজ আমরা সংগীতের কয়েকটি মৌলিক ধারণা জানব।","text":title}]
    steps += [{"say":h+" বুঝে নিই।","text":h+"\n"+d} for h,d in parts]
    steps.append({"say":"স্বর, তাল, লয় ও ছন্দের পার্থক্য মনে রাখি।","text":"\n".join(h+": "+d for h,d in parts)})
    return {"title":title,"steps":steps,"_model":"MusicTheoryEngine","_level":level}
