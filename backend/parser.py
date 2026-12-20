"""Deterministic IMD cold-weather parser with evidence-linked action items."""
from __future__ import annotations
import re
from datetime import date
from typing import Any

REGIONS = ("Uttar Pradesh", "Bihar", "Uttarakhand", "Haryana Chandigarh & Delhi", "Himachal Pradesh", "Punjab", "West Uttar Pradesh", "East Uttar Pradesh")
HI = {
 "Be careful while driving or outing through any transport.": "किसी भी वाहन से यात्रा करते समय सावधानी बरतें।",
 "Use fog lights during driving.": "वाहन चलाते समय फॉग लाइट का उपयोग करें।",
 "Be in touch with airlines, railways and state transport for schedule of your journey.": "यात्रा के समय-सारणी के लिए एयरलाइंस, रेलवे और राज्य परिवहन के संपर्क में रहें।",
 "To keep ready Maintenance Team.": "रखरखाव टीम को तैयार रखें।",
 "Human Health: To avoid outing until unless emergency and to cover the face.": "आपात स्थिति न होने पर बाहर निकलने से बचें और चेहरे को ढककर रखें।",
 "To avoid outing until unless emergency and to cover the face.": "आपात स्थिति को छोड़कर बाहर जाने से बचें और चेहरे को ढकें।",
 "Wear several layers of loose fitting, light weight; warm woollen clothing.": "ढीले, हल्के और गर्म ऊनी कपड़ों की कई परतें पहनें।",
 "Cover your head, neck, hands and toes adequately as majority of heat loss occurs through these body parts.": "सिर, गर्दन, हाथों और पैरों की उंगलियों को अच्छी तरह ढकें, क्योंकि शरीर की अधिकांश ऊष्मा इन्हीं अंगों से निकलती है।",
 "Keep dry, if wet, change cloths immediately to prevent loss of body heat. Wear insulated/waterproof shoes.": "शरीर को सूखा रखें; गीले होने पर शरीर की ऊष्मा कम होने से बचाने के लिए तुरंत कपड़े बदलें। इंसुलेटेड/वॉटरप्रूफ जूते पहनें।",
 "Maintain ventilation while using Heaters to avoid inhaling toxic fumes.": "हीटर चलाते समय जहरीले धुएं से बचने के लिए वेंटिलेशन बनाए रखें।",
 "Extreme care needed for vulnerable people.": "कमजोर/असुरक्षित लोगों का विशेष ध्यान रखें।",
 "Seek medical attention as soon as possible for someone suffering from frostbite/ Hypothermia.": "फ्रॉस्टबाइट/हाइपोथर्मिया से पीड़ित व्यक्ति को जल्द से जल्द चिकित्सा सहायता दिलाएं।",
}

def _sentences(text: str) -> list[str]:
    text = re.sub(r"[ \t]+", " ", text.replace("\r", ""))
    text = re.sub(r"(?<!\n)\n(?!(?:\s*[❖•➢]|\s*$))", " ", text)
    return [p.strip(" \n\t❖•➢") for p in re.split(r"(?<=[.!?])\s+|\n+", text) if p.strip(" \n\t❖•➢")]

def parse_bulletin(text: str, bulletin_date: str | None = None) -> dict[str, Any]:
    day = bulletin_date or date.today().isoformat()
    sentences = _sentences(text)
    warnings: dict[tuple[str,str,str],dict[str,str]] = {}
    for sentence in sentences:
        low = sentence.lower()
        fog = "fog" in low and any(x in low for x in ("dense", "very dense"))
        cold = "cold day" in low
        if not fog and not cold: continue
        for region in REGIONS:
            if region.lower() not in low: continue
            hazards=[]
            if fog:
                if "dense" in low: hazards.append(("dense_fog", "dense"))
                if "very dense" in low: hazards.append(("dense_fog", "very_dense"))
            if cold:
                hazards.append(("cold_day", "severe" if "severe cold day" in low else "cold_day"))
            for hazard,severity in hazards:
                key=(region,hazard,severity)
                warnings.setdefault(key,{"date":day,"region":region,"hazard":hazard,"severity":severity,"source_sentence":sentence})
    warning_list=list(warnings.values())
    # Scan each explicit Action suggested section independently; attach only to
    # relevant hazard class. Bullets (rather than prose paraphrases) are quotes.
    actions=[]; section=None
    for raw in text.splitlines():
        line=raw.strip()
        if re.match(r"Action suggested\s*:",line,re.I):
            section="fog" if len(actions)==0 else "cold"
            continue
        if not line:
            continue
        if section and re.match(r"(?:❖\s*)?(Impact expected|Agromet advisories|Legends)",line,re.I): section=None
        if not section: continue
        m=re.match(r"[❖•➢-]\s*(.+)",line)
        if not m: continue
        quote=m.group(1).strip()
        if quote.endswith(":"): continue
        if quote not in text: continue
        relevant="dense_fog" if section=="fog" else "cold_day"
        if not any(w["hazard"]==relevant for w in warning_list): continue
        if relevant=="cold_day" and not any(k in quote.lower() for k in ("layers of loose", "cover your head", "keep dry", "ventilation while using heaters", "extreme care", "seek medical attention")): continue
        actions.append({"hazard":relevant,"source_sentence":quote,"text":quote,"text_hi":HI.get(quote,""),"role":"Night-Shelter Caretaker"})
    # Exact quote check against raw extracted text.
    actions=[a for a in actions if a["source_sentence"] in text]
    regions=[]
    for region in dict.fromkeys(w["region"] for w in warning_list):
        active=[w for w in warning_list if w["region"]==region]
        hazards=[]
        for w in active:
            if not any(h["hazard"]==w["hazard"] and h["severity"]==w["severity"] for h in hazards):
                hazards.append({"hazard":w["hazard"],"severity":w["severity"],"source_sentence":w["source_sentence"]})
        matched=[]
        for a in actions:
            if any(w["hazard"]==a["hazard"] for w in active): matched.append(a)
        regions.append({"region":region,"hazards":hazards,"actions":matched})
    return {"date":day,"regions":regions,"warnings":warning_list,"actions":actions}
