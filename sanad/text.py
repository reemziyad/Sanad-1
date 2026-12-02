"""Text helpers shared by retrieval and extraction (from Day 3, Lab 3.1)."""
import re

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def normalise(text: str) -> str:
    """Fold the Arabic spellings people mix up, so search matches them.

    Removes diacritics and tatweel, unifies alef forms, taa marbuta and alef maqsura,
    turns Arabic-Indic digits into Western digits and lower-cases Latin letters.
    """
    text = re.sub(r"[ً-ْـ]", "", text)
    text = re.sub("[أإآ]", "ا", text)
    text = text.replace("ة", "ه").replace("ى", "ي")
    return text.translate(AR_DIGITS).lower()


STOP = set("""
a an the is are was were be to of in on at for and or i my me we you it this that what which who how do does
can should could would there here with from by as please if then when where whom any some your our
في من الى إلى على عن ما ماذا كيف هل او أو و ثم اذا إذا لو انا أنا هو هي هذا هذه ذلك التي الذي وش ايش شو مين
""".split())

ARABIC_PREFIXES = ("وال", "بال", "فال", "كال", "لل", "ال", "ل", "و", "ب")
SYNONYMS = {  # spoken and formal words that mean the same thing here
    "اكلم": "اتصل", "كلم": "اتصل", "اتصال": "اتصل", "دق": "اتصل", "phone": "call", "dial": "call", "ring": "call",
    "اطلب": "طلب", "request": "request", "ambulance": "ambulance", "فزعه": "طوارئ", "طارئه": "طوارئ",
    "emergencies": "emergency", "حوادث": "حادث", "accidents": "accident", "numbers": "number",
}


def _stem(w: str) -> str:
    """A light Arabic prefix strip (ال، وال، بال، لل) so 'الحريق' and 'حريق' match."""
    w = SYNONYMS.get(w, w)
    if re.fullmatch(r"[\u0600-\u06FF]+", w):
        for p in ARABIC_PREFIXES:
            if w.startswith(p) and len(w) - len(p) >= (3 if len(p) > 1 else 4):
                return SYNONYMS.get(w[len(p):], w[len(p):])
    return w


def tokens(text: str, normalise_arabic: bool = True) -> list[str]:
    t = normalise(text) if normalise_arabic else text.lower()
    words = re.findall(r"\w+", t)
    out = [w for w in words if w not in STOP]
    return [_stem(w) for w in out] if normalise_arabic else out



def is_arabic(text: str) -> bool:
    ar = len(re.findall(r"[؀-ۿ]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    return ar >= latin
