"""
MindLoom Subjects Package
=========================

প্রতিটি বিষয়ের (গণিত, ইতিহাস, বাংলা ইত্যাদি) আলাদা মডিউল।
এই প্যাকেজটি সব বিষয়ের ইঞ্জিনগুলোকে এক জায়গায় এক্সপোর্ট করে।

Design Pattern: Plugin Architecture
- প্রতিটি বিষয় একটি স্বাধীন প্লাগিন
- নতুন বিষয় যোগ করা সহজ (শুধু নতুন ফোল্ডার তৈরি করলেই হবে)
"""

from pathlib import Path

# সব বিষয়ের তালিকা (ভবিষ্যতে এখানে যোগ হবে)
AVAILABLE_SUBJECTS = [
    "math",
    # "history",      # Phase 2
    # "bangla",       # Phase 3
    # "english",      # Phase 3
    # "physics",      # Phase 4
    # "chemistry",    # Phase 4
    # "biology",      # Phase 4
]

__all__ = ["AVAILABLE_SUBJECTS"]