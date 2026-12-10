"""School-level astronomy lesson engine; deterministic and dependency-free."""
def astronomy_lesson(topic, level="beginner"):
    t=(topic or "").lower()
    if not any(k in t for k in ("সৌরজগৎ","গ্রহ","solar system","planet","চাঁদ","moon","সূর্য","sun","eclipse","গ্রহণ")):
        return None
    title="সৌরজগৎ ও গ্রহ"
    parts=[
      ("সূর্য","সূর্য একটি নক্ষত্র; এর আলো ও তাপ সৌরজগতের প্রধান শক্তির উৎস।"),
      ("গ্রহ","গ্রহ সূর্যকে কেন্দ্র করে নির্দিষ্ট কক্ষপথে পরিভ্রমণ করে এবং নিজস্ব আলো তৈরি করে না।"),
      ("পৃথিবী","পৃথিবী সূর্য থেকে তৃতীয় গ্রহ; এর তরল পানি ও উপযোগী পরিবেশ জীবনের জন্য গুরুত্বপূর্ণ।"),
      ("চাঁদ","চাঁদ পৃথিবীর প্রাকৃতিক উপগ্রহ; এটি সূর্যের আলো প্রতিফলিত করে।"),
    ]
    steps=[{"say":"আজ আমরা সৌরজগতের পরিচয় জানব।","text":title}]
    steps += [{"say":h+" সম্পর্কে জানি।","text":h+"\n"+d} for h,d in parts]
    steps.append({"say":"মূল ধারণাগুলো মনে রাখি।","text":"\n".join(h+": "+d for h,d in parts)})
    return {"title":title,"steps":steps,"_model":"AstronomyEngine","_level":level}
