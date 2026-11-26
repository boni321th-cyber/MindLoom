print("➡️ ধাপ ১: স্ক্রিপ্ট শুরু")

try:
    import matplotlib
    print(f"➡️ ধাপ ২: Matplotlib ভার্সন: {matplotlib.__version__}")
except Exception as e:
    print(f"❌ Matplotlib ইম্পোর্ট এরর: {e}")
    exit()

try:
    import numpy as np
    print(f"➡️ ধাপ ৩: NumPy ভার্সন: {np.__version__}")
except Exception as e:
    print(f"❌ NumPy ইম্পোর্ট এরর: {e}")
    exit()

try:
    import matplotlib.pyplot as plt
    
    # খুব সাধারণ গ্রাফ তৈরি
    print("➡️ ধাপ ৪: গ্রাফ তৈরি করা হচ্ছে...")
    
    x = [1, 2, 3, 4, 5]
    y = [1, 4, 9, 16, 25]
    
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(x, y, 'b-', linewidth=2)
    ax.set_title("Test Plot")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.grid(True, alpha=0.3)
    
    # ফাইল হিসেবে সেভ
    output_path = "test_plot.png"
    plt.savefig(output_path, dpi=100, bbox_inches='tight')
    plt.close()
    
    from pathlib import Path
    if Path(output_path).exists():
        size = Path(output_path).stat().st_size
        print(f"✅ সফল! গ্রাফ তৈরি হয়েছে: {output_path}")
        print(f"📊 ফাইল সাইজ: {size} bytes")
    else:
        print("❌ ফাইল তৈরি হয়নি")
        
except Exception as e:
    print(f"❌ গ্রাফ তৈরিতে এরর: {e}")
    import traceback
    traceback.print_exc()

print("➡️ ধাপ ৫: স্ক্রিপ্ট শেষ")