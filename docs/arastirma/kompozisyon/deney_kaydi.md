# Deney kaydı

Komutlar, yapılandırmalar, seed'ler, model revizyonları ve çıktı konumları. Örnek bazlı çıktılar yalnız yerel `data/composition/runs/` altında (git'e girmez).

| Tarih | Kimlik | Komut | Model/sha | İstem | Seed | Çıktı | Not |
|---|---|---|---|---|---|---|---|
| 2026-12-07 | örneklem v1 | `.venv/Scripts/python -m src.composition.sample` | – | – | 42 | `data/composition/sample.json` | 50 çizim (15 dev / 35 eval) |
| 2026-12-07 | B1 dev 15 | `HF_HOME=data/composition/hf_cache HF_HUB_OFFLINE=1 .venv-vlm/Scripts/python -m src.composition.pilot --model smolvlm2 --mode B --prompt v2` | HuggingFaceTB/SmolVLM2-2.2B-Instruct @ be92141c8d0ceb98596a923c308ac2bbb4a7c466 (bf16) | v2 | 42 | `data/composition/runs/smolvlm2_B_v2/` + `summary_smolvlm2_B_v2.json` (yerel) | Önceki girişimler: (1) Windows sayfalama dosyası hatası (os error 1455) yükleme sırasında, (2) transformers Hub kernel çözümü çevrimdışı hata → `use_kernels=False`; ardından 2 çizimlik duman testi, sonra tam koşu. Şema uyumu 0/15 |
| 2026-12-07 | B2 dev 15 | `... pilot --model qwen3vl4b --mode B --prompt v2` | Qwen/Qwen3-VL-4B-Instruct @ ebb281ec70b05090aa6165b016eac8ec08e71b17, bnb nf4 + bf16 compute | v2 | 42 | `data/composition/runs/qwen3vl4b_B_v2/` (yerel) | Şema uyumu 8/15; medyan 30,2 sn; tepe VRAM 3,52 GB |
| 2026-12-07 | C dev 15 | `... pilot --model qwen3vl4b --mode C --prompt v2` | aynı | v2 + `hybrid_prompt` | 42 | `data/composition/runs/qwen3vl4b_C_v2/` (yerel) | Şema uyumu 9/15; medyan 28,7 sn; tepe VRAM 3,59 GB |
| 2026-12-07 | tutarlılık | `.venv-vlm/Scripts/python -m src.composition.consistency <koşu adı>` | – | – | – | stdout | İnsan referansı değil |
| 2026-12-07 | insan referanslı değerlendirme dev 15 | `.venv/Scripts/python -m src.composition.evaluate` | – | – | 42 (bootstrap) | `data/composition/degerlendirme_dev15.json` (yerel) | Anotatör a1, 15/15 tamam; katı/gevşek/şema-uyumlu alt küme; sonuç `05_sonuclar.md` §3 |
