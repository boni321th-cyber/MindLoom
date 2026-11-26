import pathlib
p = pathlib.Path("src/engines/voice_engine.py")
s = p.read_text(encoding="utf-8")

NEW_BLOCK = (
    "    # Words the voice mispronounces -> spelling it reads correctly\n"
    "    PRONUNCIATION = {\n"
    "        '\u09ac\u09bf\u09df\u09cb\u0997': '\u09ac\u09bf\u0993\u0997',\n"
    "        '\u09ac\u09bf\u09af\u09bc\u09cb\u0997': '\u09ac\u09bf\u0993\u0997',\n"
    "    }\n\n"
    "    def prepare_text(self, text):\n"
    "        text = text.strip()\n"
    "        for old, new in self.PRONUNCIATION.items():\n"
    "            text = text.replace(old, new)\n"
    "        return text\n\n"
)

edits = [
    ("'bengali': 'bn-BD-NabanitaNeural'", "'bengali': 'bn-IN-TanishaaNeural'"),
    ("    def generate_voice(self, text: str, lang: str = 'bengali') -> Path:",
     NEW_BLOCK + "    def generate_voice(self, text: str, lang: str = 'bengali') -> Path:"),
    ("""cache_key = hashlib.md5(f"{text.strip()}|{self.rate}|{clean_lang}".encode('utf-8')).hexdigest()""",
     """text = self.prepare_text(text)
        cache_key = hashlib.md5(f"{text}|{self.rate}|{clean_lang}|{self.voices.get(clean_lang, '')}".encode('utf-8')).hexdigest()"""),
]
for old, new in edits:
    c = s.count(old)
    print("matches:", c)
    if c == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
