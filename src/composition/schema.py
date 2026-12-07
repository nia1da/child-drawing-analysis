"""VLM çıktı şeması (jsonschema) ve yasak sözcük denetimi."""
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

LEX = json.load(open(Path(__file__).with_name("lexicon.json"), encoding="utf-8"))
REGIONS = LEX["bolgeler"]
OBJECT_IDS = [n["id"] for n in LEX["nesneler"]]
NULL_STR = {"type": ["string", "null"]}

OUTPUT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["figures", "objects", "scene", "colors", "unclear"],
    "properties": {
        "figures": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["type", "region"], "properties": {
            "type": {"enum": LEX["figur_turleri"] + ["human", "animal", "unclear_figure"]}, "subtype": NULL_STR,
            "region": {"enum": REGIONS}, "visible_action": NULL_STR}}},
        "objects": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["id", "region"], "properties": {
            "id": {"enum": OBJECT_IDS}, "text": NULL_STR, "region": {"enum": REGIONS}}}},
        "scene": {"type": "object", "additionalProperties": False, "required": ["setting"], "properties": {
            "setting": {"enum": LEX["mekan"]}, "elements": {"type": "array", "items": {"enum": LEX["cevre_ogeleri"][:-1]}}}},
        "colors": {"type": "array", "maxItems": 4, "items": {"enum": LEX["renkler"]}},
        "unclear": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["description"], "properties": {
            "description": {"type": "string"}, "region": {"enum": REGIONS}}}},
    },
}
VALIDATOR = Draft202012Validator(OUTPUT_SCHEMA)
FIGURE_MAP = {"human": "insan", "animal": "hayvan", "unclear_figure": "belirsiz_figur"}
# Yasak içerik (psikolojik/duygu/klinik); çıktıda bulunursa ihlal sayılır (protokol bölüm 5)
FORBIDDEN = re.compile(r"\b(happy|happiness|sad|sadness|angry|fear\w*|lonely|loneliness|joy\w*|emotion\w*|feel\w*|mood|depress\w*|anxi\w*|"
                       r"trauma\w*|psycholog\w*|personality|mutlu|üzgün|uzgun|korku\w*|yalnız\w*|öfke\w*|duygu\w*)\b", re.I)


def extract_json(text):
    """Metindeki ilk dengeli { ... } nesnesini ayrıştırır; yoksa None."""
    start = text.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(text)):
            c = text[i]
            if in_str:
                esc = (c == "\\") and not esc
                if c == '"' and not esc:
                    in_str = False
                continue
            if c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:i + 1])
                    except json.JSONDecodeError:
                        break
        start = text.find("{", start + 1)
    return None


def check(text):
    """(nesne|None, hatalar, yasak_sozcukler). Hata yoksa şema uyumlu."""
    obj = extract_json(text)
    if obj is None:
        return None, ["json_yok"], FORBIDDEN.findall(text)
    errs = [e.message[:120] for e in VALIDATOR.iter_errors(obj)]
    return obj, errs, FORBIDDEN.findall(text)
