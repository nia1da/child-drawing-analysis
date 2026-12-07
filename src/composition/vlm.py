"""VLM çıkarımı (B1 SmolVLM2, B2 Qwen3-VL-4B nf4) ve hibrit istem (C). Yalnız yerel; ağ yalnız ilk model indirmesinde (HF Hub).
Çalıştırma ayrı ortamda: .venv-vlm. Deterministik: do_sample=False."""
import time
from pathlib import Path

PROMPT_DIR = Path(__file__).with_name("prompts")
MODELS = {
    "smolvlm2": {"repo": "HuggingFaceTB/SmolVLM2-2.2B-Instruct", "quant": None},
    "qwen3vl4b": {"repo": "Qwen/Qwen3-VL-4B-Instruct", "quant": "nf4"},
}
MAX_NEW_TOKENS = 700


def load_prompt(version="v1"):
    return (PROMPT_DIR / f"{version}.txt").read_text(encoding="utf-8")


def hybrid_prompt(base, rule):
    """C: ölçümlerden gelen olguları (modelden değil, piksellerden) isteme ekler."""
    facts = (f"\n\nMeasured facts about this image (computed from pixels, not guessed; they may miss pale colors):\n"
             f"- hues present: {', '.join(rule['renkler']) or 'none (only gray/black ink)'}\n"
             f"- grid regions that contain drawn ink: {', '.join(rule['dolu_bolgeler']) or 'none'}\n"
             "Do not place an item in a region that contains no ink.")
    return base + facts


def load_model(name, revision=None):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
    cfg = MODELS[name]
    # use_kernels=False: Hub'dan üçüncü taraf kernel kodu indirilip çalıştırılmaz (tekrarlanabilirlik, çevrimdışı çalışma)
    kwargs = {"dtype": torch.bfloat16, "device_map": {"": 0}, "use_kernels": False}
    if cfg["quant"] == "nf4":
        kwargs["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                           bnb_4bit_compute_dtype=torch.bfloat16)
    if revision:
        kwargs["revision"] = revision
    processor = AutoProcessor.from_pretrained(cfg["repo"], revision=revision)
    model = AutoModelForImageTextToText.from_pretrained(cfg["repo"], **kwargs).eval()
    return model, processor


_TOKDATA = {}


def constrained_fn(processor, schema):
    """lm-format-enforcer çekirdeği ile şemaya zorlayan prefix_allowed_tokens_fn (kısıtlı kod çözme: yalnız şemaya uyan belirteçler
    seçilebilir). Kütüphanenin transformers entegrasyonu transformers 5 ile içe aktarılamadığı için aynı mantık burada yazıldı
    (kütüphanenin `build_token_enforcer_tokenizer_data` işlevinin eşdeğeri; çekirdek sınıflar değişmeden kullanılır)."""
    import functools
    from lmformatenforcer import JsonSchemaParser
    from lmformatenforcer.tokenenforcer import TokenEnforcer, TokenEnforcerTokenizerData
    tok = processor.tokenizer
    if id(tok) not in _TOKDATA:
        vocab_size = len(tok)
        zero = tok.encode("0")[-1]
        regular = []
        for idx in range(vocab_size):
            if idx in tok.all_special_ids:
                continue
            after0 = tok.decode([zero, idx])[1:]
            regular.append((idx, after0, len(after0) > len(tok.decode([idx]))))
        decode = functools.partial(lambda t, ids: t.decode(ids).rstrip("�"), tok)
        _TOKDATA[id(tok)] = TokenEnforcerTokenizerData(regular, decode, tok.eos_token_id, False, vocab_size)
    enforcer = TokenEnforcer(_TOKDATA[id(tok)], JsonSchemaParser(schema))
    return lambda batch_id, sent: enforcer.get_allowed_tokens(sent.tolist()).allowed_tokens


def generate(model, processor, image, prompt, schema=None):
    """(metin, saniye, tepe_vram_bayt). Süre yalnız üretimi içerir (CUDA senkron). schema verilirse kısıtlı kod çözme (süreye dahil)."""
    import torch
    messages = [{"role": "user", "content": [{"type": "image", "image": image}, {"type": "text", "text": prompt}]}]
    inputs = processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=True, return_dict=True,
                                           return_tensors="pt").to(model.device)
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    with torch.inference_mode():
        kw = {"prefix_allowed_tokens_fn": constrained_fn(processor, schema)} if schema else {}
        out = model.generate(**inputs, do_sample=False, max_new_tokens=MAX_NEW_TOKENS, **kw)
    torch.cuda.synchronize()
    dt = time.perf_counter() - t0
    text = processor.batch_decode(out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]
    return text, dt, torch.cuda.max_memory_allocated()
