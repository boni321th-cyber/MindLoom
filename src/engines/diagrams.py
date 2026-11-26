# ছবির ছাঁচ: নতুন বিষয় মানে এখানে নতুন একটা ছাঁচ
DIAGRAMS = {
    "photosynthesis": {
        "title": "সালোকসংশ্লেষণ", "layout": "free",
        "nodes": [
            {"id": "sun", "label": "সূর্যের আলো", "icon": "sun", "x": 95, "y": 95, "color": "#f9a825"},
            {"id": "h2o", "label": "পানি (H₂O)", "icon": "drop", "x": 95, "y": 250, "color": "#1e88e5"},
            {"id": "co2", "label": "কার্বন ডাই-অক্সাইড", "icon": "bubble", "text": "CO₂", "bc": "#78909c", "x": 95, "y": 405, "color": "#607d8b"},
            {"id": "leaf", "label": "পাতার ক্লোরোপ্লাস্ট", "sub": "(ক্লোরোফিল আছে)", "icon": "leaf", "x": 400, "y": 250, "color": "#43a047", "big": True},
            {"id": "glu", "label": "গ্লুকোজ (খাদ্য)", "icon": "hex", "x": 705, "y": 140, "color": "#fb8c00"},
            {"id": "o2", "label": "অক্সিজেন", "icon": "bubble", "text": "O₂", "bc": "#e53935", "x": 705, "y": 360, "color": "#e53935"},
        ],
        "edges": [
            {"from": "sun", "to": "leaf", "label": "আলোর শক্তি", "step": 1},
            {"from": "h2o", "to": "leaf", "label": "মূল থেকে", "step": 2},
            {"from": "co2", "to": "leaf", "label": "পত্ররন্ধ্র দিয়ে", "step": 3},
            {"from": "leaf", "to": "glu", "label": "তৈরি হয়", "step": 4},
            {"from": "leaf", "to": "o2", "label": "বেরিয়ে যায়", "step": 5},
        ],
    },
    "watercycle": {
        "title": "জলচক্র", "layout": "cycle",
        "nodes": [
            {"id": "sea", "label": "সমুদ্র ও জলাশয়", "icon": "sea", "color": "#0288d1"},
            {"id": "vap", "label": "জলীয় বাষ্প", "icon": "vapor", "color": "#78909c"},
            {"id": "cld", "label": "মেঘ", "icon": "cloud", "color": "#546e7a"},
            {"id": "rain", "label": "বৃষ্টি ও তুষার", "icon": "rain", "color": "#1565c0"},
            {"id": "riv", "label": "নদী ও ভূগর্ভের পানি", "icon": "river", "color": "#00838f"},
        ],
        "edges": [
            {"from": "sea", "to": "vap", "label": "বাষ্পীভবন", "step": 1},
            {"from": "vap", "to": "cld", "label": "ঘনীভবন", "step": 2},
            {"from": "cld", "to": "rain", "label": "বৃষ্টিপাত", "step": 3},
            {"from": "rain", "to": "riv", "label": "প্রবাহ", "step": 4},
            {"from": "riv", "to": "sea", "label": "সমুদ্রে ফেরে", "step": 5},
        ],
    },
}
