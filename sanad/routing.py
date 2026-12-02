"""Which number to call. Code decides this, never the model (sections S01.1–S02.1).

911 covers Riyadh, Makkah, Madinah and the Eastern Province; elsewhere the service numbers apply.
"""
from .text import normalise

REGION_911 = {
    "riyadh": ["riyadh", "الرياض", "رياض", "kharj", "الخرج"],
    "makkah": ["makkah", "mecca", "مكه", "jeddah", "jidda", "جده", "taif", "الطايف", "الطائف"],
    "madinah": ["madinah", "medina", "المدينه", "المدينه المنوره", "yanbu", "ينبع"],
    "eastern": ["eastern province", "sharqiyah", "الشرقيه", "dammam", "الدمام", "khobar", "الخبر", "dhahran",
                "الظهران", "jubail", "الجبيل", "qatif", "القطيف", "ahsa", "الاحساء", "hofuf", "الهفوف", "hafr",
                "حفر الباطن"],
}
OTHER_REGIONS = ["abha", "ابها", "tabuk", "تبوك", "hail", "حايل", "حائل", "jazan", "jizan", "جازان", "najran",
                 "نجران", "buraidah", "buraydah", "بريده", "qassim", "القصيم", "arar", "عرعر", "baha", "الباحه",
                 "sakaka", "سكاكا", "jouf", "الجوف", "khamis mushait", "خميس مشيط", "asir", "عسير"]

SERVICE = {
    "medical": [("997", "ambulance")],
    "fire": [("998", "civil_defense")],
    "gas_leak": [("998", "civil_defense")],
    "rescue": [("998", "civil_defense")],
    "crime": [("999", "police")],
    "violence": [("999", "police"), ("1919", "family_violence")],
    "traffic_accident": [("993", "traffic"), ("997", "ambulance")],
    "other": [("999", "police")],
}
LABELS = {
    "unified": ("Unified emergency number", "رقم الطوارئ الموحد"),
    "ambulance": ("Ambulance — Saudi Red Crescent", "الإسعاف — الهلال الأحمر"),
    "civil_defense": ("Civil Defense", "الدفاع المدني"),
    "police": ("Police", "الشرطة"),
    "traffic": ("Traffic police", "المرور"),
    "family_violence": ("Family violence reports", "بلاغات العنف الأسري"),
}


def region_of(text: str | None) -> str | None:
    """'eastern', 'riyadh', ... for a 911 region, 'other' for a known non-911 region, None if unknown."""
    if not text:
        return None
    t = normalise(text)
    for region, names in REGION_911.items():
        if any(normalise(n) in t for n in names):
            return region
    if any(normalise(n) in t for n in OTHER_REGIONS):
        return "other"
    return None


def numbers_for(emergency_type: str, region: str | None, injured: bool | None = None) -> list[dict]:
    """The numbers to show, in order. 911 first when the region is covered or unknown."""
    services = list(SERVICE.get(emergency_type, SERVICE["other"]))
    if emergency_type == "traffic_accident" and injured is False:
        services = [s for s in services if s[1] != "ambulance"]
    out = []
    if region in REGION_911 or region is None:
        note = ("covers Riyadh, Makkah, Madinah and the Eastern Province" if region is None else "your region")
        out.append({"number": "911", "service": "unified", "where": note})
    for num, svc in services:  # the service numbers work in every region, 911 regions included
        out.append({"number": num, "service": svc, "where": "all regions"})
    return out


def label(service: str, lang: str) -> str:
    en, ar = LABELS[service]
    return ar if lang == "ar" else en
