# Estimating School Grade from Children's Drawings: Interpretable Measures, Ordinal CNNs, Trace-Neutral Inputs and Calibrated Intervals, with an Exploratory Local-VLM Composition Pilot

*Research report prepared for manuscript submission (draft). Authors and affiliations: to be completed by the authors.*
*Most numbers below are mapped to their source files in `paper_facts.md` (IDs in square brackets, e.g. [C-C2_ham]); the remaining figures are quoted from the cited project documents (`docs/*.md`) and are marked as documented in `paper_facts.md`. No new experiments were run for this report; all results come from experiments already completed in this repository (branch `kido-development`).*

---

## 1. Abstract

Children's drawings change with schooling, but in the sources we checked it is not well characterised how much of that change a model can recover from the image alone, or how much of the recoverable signal comes from the drawing rather than from scanning or school artefacts. Using the public KIDO dataset (10,860 drawings by 5,430 students in grades 1–8; each student contributed one "happy" and one "sad" drawing), we estimate the school grade of a drawing as an ordinal problem under a leakage-controlled protocol: five-fold cross-validation grouped by school section on 9,228 development drawings. Classical models on 26 interpretable image measures modestly improve on an always-median baseline (out-of-fold MAE 1.547 vs 1.733 grades; paired ΔMAE −0.19, CI excludes 0). A ConvNeXt-Tiny with a CORAL-like ordinal head reaches MAE 1.068 (QWK 0.690, ±1-grade accuracy 0.733) and beats a classification head by 0.077 grades (three training seeds; 1.070 ± 0.008 vs 1.147 ± 0.011). Raw CNN inputs also contain paper, edge and scan traces; whitening them degrades accuracy (MAE +0.129; the trace-neutral CNN still beats the classical models by about 0.36 grades), which we treat as a possible indication of reliance on non-drawing cues, not as proof. Soft voting, and three neighbour-tolerant training objectives, did not satisfy our pre-specified improvement rule. Ordinal temperature scaling reduces calibration error (ECE 0.218 → 0.101) without changing predictions, and yields 80% intervals that cover 0.835 of cases at an average width of 3.7 grades. A frozen final model, inspected once on the official test split as a gross-failure check (not an independent generalisation test, because 98.7% of test drawings come from sections also seen in training), gave MAE 1.036. Finally, an exploratory pilot of local vision-language models (VLMs) for structured composition summaries, run on only 15 drawings with one annotator and a prompt tuned on those same drawings, achieved first-attempt schema validity of 15/15 with constrained decoding but a hallucination rate of 0.44, far above our pre-set threshold of 0.20. Constrained decoding changed format validity, not content metrics. The grade estimate is a descriptive, peer-referenced similarity measure; it is not a developmental or clinical indicator.

**Keywords:** children's drawings; grade-level estimation; ordinal regression; calibration; shortcut learning; vision-language models; KIDO.

---

## 2. Introduction and Related Work

**Motivation.** A decision-support tool for specialists who review children's drawings needs measurements that are interpretable and benchmarked against peers of the same schooling. Knowing how strongly the visual content of a drawing predicts the child's grade is useful for two reasons: it quantifies how much "age-typical" information a model can read from the image, and it is a controlled setting in which to test whether a convolutional model leans on artefacts (paper tone, scan edges, school-specific scanning conditions) instead of drawing content. The project this report comes from is a descriptive tool: it neither diagnoses nor scores risk, and the grade estimate is never interpreted as a child's developmental age or delay.

**Dataset.** KIDO is a publicly released dataset of children's drawings paired with written reflections and with emotion (happiness/sadness), education-level (primary/secondary) and gender metadata; its authors report emotion-classification F1 of up to 79.03% from drawings with CNN and Vision Transformer models [1]. We did not use the emotion labels, the reflection texts, or any emotion model in the work reported here; only the grade (from the file name), the image, and the official partitions.

**Children's drawings and development.** Large-scale evidence shows that drawing production and the recognisability of children's line drawings change across childhood: Long et al. analysed more than 37,000 drawings of 48 visual concepts by children aged 2–10 and found that category-diagnostic information increases with age [2]. This motivates grade-level (age-proxy) signal in drawings, but it also warns that the signal is partly about *what is drawn* and partly about *how well* it is drawn. To the best of our knowledge, and within a limited literature search (web search of titles and abstracts; no systematic review), we did not find prior work that estimates school grade on KIDO, evaluates it under section-grouped cross-validation, or examines trace-neutral inputs for this task. We therefore make no priority claim beyond this scope.

**Ordinal learning and calibration.** Grade is an ordered label. CORAL-style heads decompose an ordinal label into cumulative binary tasks with rank-consistent outputs and were introduced for age estimation from faces [4]. We use a CORAL-like head (seven cumulative logits with monotone post-processing; it is "like" CORAL, not an exact implementation). Modern networks are typically over-confident; temperature scaling is a single-parameter post-hoc calibration that often corrects this [5]. Because grade is ordinal, we adapt it to cumulative threshold logits (Section 4.5).

**Backbone and optimiser.** We use ConvNeXt-Tiny [3] with AdamW [6]. Classical models and metrics are from scikit-learn [7]; agreement between ordinal predictions is summarised with quadratic weighted kappa (QWK) [8]. One of the 26 measures (colourfulness) follows the Hasler–Süsstrunk metric [9].

**Vision-language models for scene description.** Object hallucination in large vision-language models is a documented problem and is commonly measured with polling-style probes [13]. We evaluate two small open models that fit an 8 GB GPU: Qwen3-VL-4B [10] (4-bit NormalFloat quantisation [12]) and SmolVLM2-2.2B (the SmolVLM family [11]). We could not find a peer-reviewed benchmark of VLM description accuracy against human reference on children's drawings; this absence is a limitation of our search, not evidence that none exists.

**Contributions (scoped to what is supported by the results; the grade-level work is the primary contribution and the composition pilot is secondary and exploratory).** (i) A leakage-aware protocol and negative controls for grade estimation on KIDO. (ii) A quantified comparison of interpretable measures vs. CNNs, classification vs. ordinal heads, raw vs. trace-neutral inputs, soft voting, three-seed stability and neighbour-tolerant objectives, with explicit pre-specified decision rules. (iii) Ordinal temperature scaling with interval reporting. (iv) A negative-result-forward exploratory pilot on local VLM composition summaries, with a hallucination threshold that was *not* met.

---

## 3. Dataset and Preprocessing

**Composition.** KIDO contains 10,860 drawings by 5,430 students; every student has exactly two drawings (one happy, one sad) and belongs to one grade, 1–8 [D1]. Grade is read from the second part of the file name (e.g. `101-3B-…` → grade 3); the letter is the section. There are 32 schools and 492 school sections (median 10 students per section); a section determines the grade [D1]. Grade 1–4 correspond to the dataset's primary level and 5–8 to secondary. Images are 512×362 RGB scans; there is no EXIF metadata. Drawings per grade (train/val/test) are in [D2]; the largest class (grade 3) is 17.8% and the smallest (grade 1) 6.9%.

**Partitions.** We use the official train and test folders. The *development pool* is the official train plus validation (val drawn from train by student), 9,228 drawings from 4,614 students; the official test split (1,632 drawings) was held out [D3]. Model selection used only out-of-fold (OOF) predictions on the pool. Test is reported separately (Section 6.7).

**Leakage structure.** Because partitions are student-based, 98.7% of test drawings (99.6% of validation drawings) come from sections that also appear in training [D3]. Drawings from the same section may share day, teacher, paper batch and scanner. School and education level are nearly confounded (in the project's data audit, schools coded 1xx host only grades 1–4 and schools coded 2xx only grades 5–8; `docs/plan_sinif_duzeyi.md` §1), and train–test school overlap is 100%. Consequently, (a) our primary protocol groups *whole sections* in cross-validation (P-section), (b) the official test is optimistic, and (c) none of our estimates establishes generalisation to unseen schools.

**Preprocessing.** CNN inputs are padded with white to a square and resized to 320 px, with ImageNet normalisation; training augmentation is horizontal flip and ±5° rotation; no augmentation at evaluation. Two input conditions were compared: *raw* and *trace-neutral*. Trace-neutral input uses the project's drawing mask to whiten everything except the drawing (mask dilated by 3 px; 4-px border whitened; paper tone balanced), so that paper colour, edge shadows and scan lines are removed while strokes and colours remain. Fidelity checks: the mean Spearman agreement of the 26 measures between raw and neutral images was 0.997 (minimum 0.98); a trace-only probe's MAE rose from 1.451 (QWK 0.28) to 1.586 (QWK 0.09) after neutralisation [C-neutral-check]. Known loss: very pale colours may fall outside the mask and be whitened.

**The 26 interpretable measures.** Computed from the drawing mask by image processing only: 13 composition measures (fill, centre of mass, bounding box, quadrant/region fill, …), 8 colour measures (number of distinct colours, saturation, dark-tone share, warm/cool ratio, colourfulness [9], …) and 5 line/structure measures (edge density, total line length from the skeleton, line thickness, component count, …) [D5].

**Ethics and data handling.** Drawings and any student-level outputs are not redistributed and are never uploaded to external services; only aggregated numbers appear here. Nothing in this work interprets drawings psychologically.

---

## 4. Methodology

![Fig. 1](figures/fig1_architecture_grade.svg)

### 4.1 Approach B: classical models on 26 measures
Always-median and always-mode baselines; multinomial logistic regression; ridge regression; HistGradientBoosting (HGB) classification and regression; ordinal logistic and ordinal HGB variants [7]. Hyper-parameters were fixed and not tuned, deliberately. Trace features (edge strips, paper colour) were *excluded* from the model inputs and used only in diagnostic probes (Section 5.3). Regression outputs are rounded to the nearest grade; probabilistic models predict the median of their class distribution.

### 4.2 Approach C: CNNs
ConvNeXt-Tiny (ImageNet weights) [3], 320 px, AdamW [6] (learning rate 1e-4, weight decay 1e-4), cosine schedule, batch 16 × 2 accumulation, fp16, 6 epochs with the last epoch used (the epoch count was fixed in advance; held-out metrics were not used to select epochs). **C1**: eight-way softmax with label smoothing 0.1. **C2**: seven cumulative binary logits ($P(y>k)=\sigma(z_k)$, CORAL-like), probabilities made monotone and differenced. The grade prediction is the median of the predicted distribution for both heads.

### 4.3 Soft voting (D1)
D1a averages the class distributions of C1 and C2; D1b adds the ordinal HGB distribution. Weights are equal (no weight search). The regression models are not combined because they do not output class probabilities.

### 4.4 Neighbour-tolerant objectives
Three candidates trained from scratch with the C2 architecture (seed 42): Gaussian-smoothed ordinal soft labels with σ = 0.75 (e1s075) and σ = 1.0 (e1s100), and a squared-CDF loss plus 0.1·cross-entropy (e2).

### 4.5 Ordinal temperature scaling
For C2, a single scalar $T$ divides all cumulative threshold logits before the sigmoid. Because the sign of each logit is unchanged, the median prediction (and therefore MAE, QWK and ±1 accuracy) is unchanged by construction; only probabilities change. In OOF evaluation, $T$ for fold $f$ is learned from the other four folds (cross-fitting). Reported uncertainty summaries: expected calibration error on the top-class probability (ECE10), NLL, Brier score, the predicted probability mass within ±1 grade of the median vs. its observed frequency, and the empirical coverage of the nominal 80% interval (expanded from the median until mass ≥ 0.80).

### 4.6 Final model
C2 raw, trained once on all 9,228 development drawings (seed 42, 6 epochs), with $T$ = 1.6282 taken from the OOF fit; the configuration and its commit were frozen before training and before the test split was opened (Section 5.5).

### 4.7 Composition-summary pilot (exploratory)

![Fig. 2](figures/fig2_architecture_composition.svg)

*Goal.* A structured JSON description of the visible content of a drawing (figures, objects, scene, colours, 3×3 placement, uncertain items) from local models, strictly without psychological or emotional inference. *Approaches.* **A**: deterministic measures only (hue bins and a 3×3 ink map; no semantic fields). **B**: a VLM alone (B1: SmolVLM2-2.2B, bf16; B2: Qwen3-VL-4B-Instruct, 4-bit NF4 with bf16 compute [10, 12]). **C**: the B2 prompt plus measured facts (colours present, inked regions) from A. Greedy decoding, seed 42, 700 new tokens at most, eager local inference on one 8 GB GPU. *Output.* A closed lexicon (21 object categories, three figure types, indoor/outdoor/unclear scene, ten colour names, a 3×3 grid plus "spans several regions") and a JSON schema. *Constrained decoding.* The schema was enforced during generation with the `lm-format-enforcer` library [14] (core classes used directly, because its transformers integration could not be imported under transformers 5.26).

---

## 5. Experimental Protocol

### 5.1 Grouped cross-validation (primary protocol "P-section")
Five-fold StratifiedGroupKFold with group = school + section (stratified by grade; seed 42), frozen before modelling; additional fold seeds were used for diagnostics. A section is never split across folds (a unit test enforces it). Fold file SHA-256 is recorded [D4]. Out-of-fold predictions cover all 9,228 drawings.

### 5.2 Metrics and uncertainty
Primary: MAE in grades. Secondary: QWK [8], ±1-grade accuracy, ≥3-grade error rate, primary/secondary level-confusion rate, within-level Spearman correlation, and per-level MAE. Calibration: ECE10, NLL, Brier. All confidence intervals are 95% percentile bootstraps that resample *sections* (B = 1000, seed 42); paired differences use the same resampled sections for both models. Within-level metrics are reported because the primary/secondary distinction alone yields most of the gain over a constant. As reference we report a **privileged level-aware median** (it uses the true education level and is therefore not a deployable model).

### 5.3 Negative controls (leakage probes)
(i) Predict grade from *trace-only* features (edge-strip and paper-colour measures) with the same folds. (ii) Predict *school identity* at a fixed grade (grade 3: 13 schools, grade 5) from measures vs. trace features. (iii) Compare protocols: student-grouped, section-grouped (primary), and leave-schools-out.

### 5.4 Pre-specified decision rules
A candidate replaces the reference only if all hold: (1) the paired ΔMAE CI upper bound < 0; (2a) mean ΔMAE ≤ −0.03 grades; (2b) |ΔMAE| exceeds twice the reference's seed-to-seed SD; (3) ΔMAE < 0 for every training seed; (4) ±1 accuracy does not fall by more than 0.005. The rules were written by the authors before the respective results were computed; they are *not* externally registered, and for the neighbour-tolerant experiment the written plan was first committed together with its results, so the ordering cannot be verified from commit history. We report all candidates examined (eight classical model variants, four C configurations, four D1 candidates, three neighbour-tolerant candidates), so selection bias is bounded and visible.

### 5.5 One-time test check
The official test split is opened once, after the final configuration and checkpoint hash were committed, with a pre-specified verdict ("gross pipeline failure detected / not detected": per-metric tolerances against the worst development fold). Because 98.7% of test drawings come from training sections, it cannot support a generalisation claim. It is reported in a separate table and is never mixed with OOF results.

### 5.6 Composition-pilot protocol
From the KIDO training partition we froze a 50-drawing sample (one drawing per student, seed 42; school-disjoint 15 development / 35 evaluation drawings; six drawings per grade plus two extra evaluation drawings for grades 1 and 5, complexity terciles by line length, balanced by task and sex where possible). **Only the 15 development drawings were used; the 35 evaluation drawings and the closed test split were not opened.** One annotator (a member of the project team) labelled the 15 drawings with a local tool that hides all model output; there was no second annotator, so inter-rater agreement is not measurable (a deviation from the protocol, which planned a second annotator and Cohen's κ; the annotator is a project team member and no clinical expertise is assumed). Metrics (defined before annotation): object precision/recall against *certain* reference objects (category-level multiset matching; "uncertain" reference items are neutral; free-text "other" items cannot be matched and are excluded), **hallucination rate** = model objects whose category is absent from the reference / model objects, region agreement (exact and within one 3×3 cell, only for matched single-region items), colour-set Jaccard, scene accuracy (where the reference is not "uncertain"), first-attempt schema validity (JSON Schema), forbidden-content check (emotion/psychology words), median latency and peak VRAM. Author-set thresholds for advancing to larger labelling: schema validity ≥ 0.95, hallucination ≤ 0.20, recall ≥ 0.50, forbidden content 0, peak VRAM ≤ 7 GB, median ≤ 30 s. Prompt v2 and its runs preceded any annotation; **prompt v3 was written after the human-referenced error analysis on the same 15 drawings** and is therefore tuned to them.

---

## 6. Results

### 6.1 Classical models on 26 interpretable measures (OOF)

| Model | MAE (95% CI) | QWK | ±1 |
|---|---|---|---|
| Always-median (grade 4) | 1.733 (1.614–1.856) | −0.08 | 0.476 |
| Logistic (8-class) | 1.586 (1.482–1.695) | 0.10 | 0.517 |
| HGB regression | **1.547** (1.448–1.654) | 0.13 | 0.526 |
| Ordinal HGB | 1.560 (1.464–1.662) | 0.16 | 0.534 |

[B-hep_medyan, B-lojistik, B-hgb_regresyon, B-ordinal_hgb]. All classical models improve on the constant (HGB regression ΔMAE −0.186; CI −0.237 to −0.136 [B-delta]), but their QWK is 0.10–0.16. Predictions concentrate on grades 4–5 and within-level correlation is about 0.1. For reference, the *privileged* level-aware median (true education level supplied) has MAE 0.825 [C-level-median]; restricting the ordinal HGB's predictions to the true level gives 0.881 [`sonuc_C_birincil.csv`, privileged column], so the measures add no within-level information beyond that median.

### 6.2 CNN, ordinal CNN, and raw vs. trace-neutral input (OOF, seed 42)

| Model | MAE (95% CI) | QWK | ±1 | ≥3 error | Spearman (all) |
|---|---|---|---|---|---|
| Ordinal HGB (26 measures) | 1.560 (1.464–1.662) | 0.16 | 0.534 | 0.214 | 0.21 |
| C1 raw (8-way) | 1.159 (1.114–1.204) | 0.623 | 0.695 | 0.096 | 0.68 |
| **C2 raw (ordinal)** | **1.068** (1.031–1.107) | **0.690** | **0.733** | **0.074** | 0.72 |
| C1 neutral | 1.240 (1.196–1.287) | 0.565 | 0.663 | 0.117 | 0.63 |
| C2 neutral | 1.196 (1.159–1.237) | 0.614 | 0.680 | 0.104 | 0.64 |
| *Level-aware median (privileged)* | *0.825 (0.758–0.891)* | *0.816* | *0.857* | *0* | – |

[C-C1_ham, C-C2_ham, C-C1_notr, C-C2_notr, C-level-median; ordinal HGB ≥3 error 0.214 and Spearman 0.21 from `sonuc_C_birincil.csv`].

![Fig. 3](figures/fig3_model_comparison.svg)

Paired differences (95% CI, sections resampled): C2 raw vs ordinal HGB −0.492 (−0.576, −0.413); C2 vs C1 −0.091 (−0.113, −0.069) on raw and −0.043 (−0.064, −0.022) on neutral input [CΔ-…]. Neutralising the input worsened MAE by +0.081 (C1; +0.057, +0.105) and +0.129 (C2; +0.108, +0.150) with QWK −0.058 and −0.076.

![Fig. 4](figures/fig4_raw_vs_neutral.svg)

Most of the CNN gain over classical models is the primary/secondary distinction: the level-confusion rate falls from 0.41 (ordinal HGB) to 0.20 (C2 raw). Within levels, Spearman correlations of C2 raw are 0.45 (primary) and 0.35 (secondary). When the true education level is supplied (a privileged, non-deployable constraint), C2 raw obtains within-level MAE 0.803 vs 0.825 for the level-aware median, a difference we could not distinguish from zero in the three-seed analysis (Section 6.3).

### 6.3 Soft voting and three-seed validation (raw input)

| Model (3 training seeds: 42, 1, 2) | MAE mean ± SD | QWK | ±1 |
|---|---|---|---|
| C1 raw | 1.147 ± 0.0105 | 0.633 | 0.703 |
| C2 raw | **1.070 ± 0.0080** | 0.689 | 0.732 |
| D1a raw (C1+C2) | 1.059 ± 0.0038 | 0.685 | 0.738 |

[S-C1, S-C2, S-D1a]. Seed-42 only: D1a raw 1.063 (1.024–1.105), D1b raw (+ordinal HGB) 1.077 (1.027–1.129), D1a neutral 1.173 (1.131–1.218) [D-…].

![Fig. 5](figures/fig5_seeds.svg)

*Decision rule.* C2 vs C1: ΔMAE −0.091/−0.079/−0.061 for seeds 42/1/2, mean −0.077 (−0.091, −0.062); all rule conditions met, so C2 replaces C1 [Srule-C2-vs-C1]. D1a vs C2: −0.004/−0.007/−0.022, mean −0.011 (−0.019, −0.004): consistently negative but below the pre-specified −0.03 effect size and below 2×SD, so **D1a does not replace C2** [Srule-D1a-vs-C2]. C2 raw minus the privileged level-aware median: −0.017 (−0.071, +0.043), indistinguishable from zero [S-level]. These intervals reflect section resampling and training-seed variation only, not architecture, hyper-parameter or fold-seed variation. An exploratory, not pre-registered observation: averaging the probabilities of C2's three seeds gave MAE 1.037 (QWK 0.703), i.e. −0.033 vs a single C2.

### 6.4 Neighbour-tolerant objectives (OOF, seed 42)

| Candidate | ΔMAE vs C2 raw (95% CI) | ΔQWK | ≥3 error (C2: 0.074) | ECE10 (C2: 0.218) | Rule |
|---|---|---|---|---|---|
| Gaussian σ = 0.75 | +0.011 (−0.006, +0.029) | −0.014 | 0.077 | 0.095 | not met |
| Gaussian σ = 1.0 | −0.001 (−0.019, +0.018) | −0.009 | 0.074 | 0.044 | not met |
| Squared-CDF + 0.1 CE | +0.034 (+0.016, +0.053) | −0.022 | 0.082 | 0.193 | not met (worse) |

[K-e1s075, K-e1s100, K-e2, K-C2]. None improved MAE or reduced the rate of errors of three or more grades; the squared-CDF loss was significantly worse. Gaussian smoothing improved calibration markedly (log-loss 2.11 → 1.68 at σ = 1.0) but lowered QWK slightly. Calibration was not part of the pre-specified success criterion, so it did not justify replacing C2; calibration was addressed post hoc instead (Section 6.5). Single seed; CIs do not include training randomness.

![Fig. 6](figures/fig6_neighbour_tolerant.svg)

### 6.5 Temperature scaling and calibration (OOF, cross-fitted T)

C2 raw, seed 42: ECE10 0.218 → 0.101 (Δ −0.117; CI −0.127, −0.108), NLL 2.111 → 1.951, Brier 0.862 → 0.808; MAE, QWK and ±1 are unchanged by design [T-ece10, T-nll, T-brier]. Fold-wise T was 1.58–1.65, NLL fell in all five folds, and seeds 1 and 2 behaved the same (T 1.655 and 1.624; ΔNLL −0.171 and −0.158) [T-seed1, T-seed2]. For ordinal mass, the predicted probability of being within ±1 grade went from 0.893 to 0.752 against an observed 0.733 (ECE of this quantity 0.160 → 0.027), and the nominal 80% interval covered 0.669 before and 0.835 after scaling, with mean width 2.6 → 3.7 grades [T-pm1]. Calibration is only approximate: top-class probabilities remain over-confident (e.g. predicted ≈ 0.54 vs observed ≈ 0.35), so the reporting layer shows an interval and a coarse confidence band, never per-class probabilities. Bands by calibrated ±1 mass: high (≥ 0.80) 33.6% of drawings with observed ±1 0.802 and MAE 0.93; medium 59.1% with 0.716 and 1.10; low (< 0.60) 7.3% with 0.562 and 1.42 [T-band-…]. The band thresholds were chosen after seeing these OOF data and are exploratory.

![Fig. 7](figures/fig7_calibration.svg)

### 6.6 Leakage diagnostics (OOF)
Trace-only features (edge strip and paper colour) predicted grade better than the 26 drawing measures (MAE 1.454 vs 1.547; QWK 0.28 vs 0.13) [A3-artifact, A3-olcum]; the advantage was confined to the primary/secondary contrast and absent within levels (gain ≤ 0 in each level), which is consistent with trace features reflecting scanning-batch or paper differences that track education level rather than grade within a level (a hypothesis; not tested causally) [documented, `sinif_duzeyi_ab.md`]. At a fixed grade, school identity was predictable from trace features (grade 3: 31.0% vs 18.3% from measures; majority 15.7%) [A3-school]. Under school-held-out evaluation, HGB regression MAE was 1.616 vs 1.547 (section-grouped) and 1.532 (student-grouped) [BP-…], suggesting the section-grouped protocol is only a partial guard against school-level cues. These diagnostics motivated both the raw/neutral comparison and the caution in interpreting CNN gains.

### 6.7 Final model and one-time test check (TEST; reported separately from OOF)

| Metric | Test (n = 1,632; 95% CI) | Development OOF: mean / worst fold |
|---|---|---|
| MAE | 1.036 (0.981–1.092) | 1.072 / 1.164 |
| QWK | 0.713 (0.675–0.745) | 0.680 / 0.625 |
| ±1 accuracy | 0.751 (0.727–0.776) | 0.731 / 0.696 |
| ≥3-grade error | 0.079 (0.064–0.095) | 0.075 / 0.092 |
| MAE primary / secondary | 0.993 / 1.078 | – |

[F-test, F-test2, F-oof-range]. The pre-specified verdict was "gross pipeline failure not detected" [F-verdict]. Test MAE per grade ranges from 0.86 (grade 5) to 1.63 (grade 8), larger at the extremes, as expected for a model whose predictions are pulled toward the middle. After applying the OOF-derived $T$ = 1.628, the test predicted ±1 mass was 0.767 vs observed 0.751, ECE10 fell 0.181 → 0.045, and 80% interval coverage rose 0.697 → 0.848 at width 3.6 [F-cal]. **Interpretation:** the test sits in the same range as development folds, which is what a no-gross-failure check should show; because the test shares sections with training it is optimistic and is not evidence of generalisation, calibration transfer to new schools, or clinical usefulness.

### 6.8 Exploratory composition-summary pilot (n = 15 development drawings, one annotator)

Reference: 46 certain and 1 uncertain objects (7 are free-text "other" and excluded from matching, leaving 39 matchable certain objects) and 33 figures [P-ref].

| Approach | Schema valid | Precision | Recall | Hallucination (95% CI) | Region exact / ±1 cell | Colour Jaccard | Median s / peak VRAM |
|---|---|---|---|---|---|---|---|
| A rule (colour only) | n/a | n/a | n/a | n/a | n/a | 0.391 | – |
| B1 SmolVLM2, prompt v2 | 0/15 | 0.057 | 0.051 | 0.943 (0.75–1.00) | – | 0.073 | 18.4 s / 5.06 GB |
| B2 Qwen3-VL-4B, v2 | 8/15 | 0.422 | 0.897 | 0.470 (0.32–0.60) | 0.385 / 0.846 | 0.223 | 30.2 s / 3.52 GB |
| C hybrid, v2 | 9/15 | 0.463 | 0.974 | 0.439 (0.29–0.58) | 0.586 / 0.828 | 0.310 | 28.7 s / 3.59 GB |
| B, **v3** (tuned) | 12/15 | 0.433 | 0.744 | 0.537 (0.27–0.71) | 0.318 / 0.773 | 0.249 | 22.0 s / 3.68 GB |
| C, **v3** (tuned) | 14/15 | 0.463 | 0.949 | 0.438 (0.23–0.62) | 0.500 / 0.821 | 0.302 | 21.6 s / 3.73 GB |
| B, v3 + constrained decoding | 14/15 | 0.439 | 0.744 | 0.530 (0.27–0.70) | 0.318 / 0.773 | 0.249 | 23.6 s / 3.68 GB |
| C, v3 + constrained decoding | **15/15** | 0.463 | 0.949 | **0.438** (0.23–0.62) | 0.500 / 0.821 | 0.302 | 23.4 s / 3.73 GB |

[P-A, P-smolvlm2_B_v2, P-qwen3vl4b_B_v2, P-qwen3vl4b_C_v2, P-qwen3vl4b_B_v3, P-qwen3vl4b_C_v3, P-qwen3vl4b_B_v3_cd, P-qwen3vl4b_C_v3_cd]. Forbidden (emotion/psychology) vocabulary appeared in 0 outputs in every run. Rows with schema-invalid outputs are scored on the parsed content of all 15 outputs.

![Fig. 8](figures/fig8_composition_pilot.svg)

**Threshold check.** The best configuration (C, v3, constrained decoding) met the schema (1.00 ≥ 0.95), recall (0.95 ≥ 0.50), VRAM (3.7 ≤ 7 GB), latency (23 ≤ 30 s) and forbidden-content criteria, **but not the hallucination criterion: 0.44 vs the required ≤ 0.20.** No approach therefore qualifies for the larger labelling stage under the protocol, and the composition summary is *not* proposed for inclusion in clinical reports. B1 (SmolVLM2) was unusable (recall 0.05). For colour on the common field, the deterministic rule A had a numerically higher Jaccard (0.391) than every VLM variant (no CI computed; n = 15); the apparent advantage of C over B on colour and placement (0.310 vs 0.223; exact region 0.586 vs 0.385) is within overlapping intervals, and C was *given* measured colours and inked regions, so partly copies them; we classify "hybrid > VLM-only" as not demonstrated.

**Errors.** For B2 / C (prompt v2), model objects whose category was absent from the annotation were mostly *written text* (8 / 3), *window/door* (7 / 4), *balloon* (4 / 5), *rain/snow* (4 / 4), plus clouds (7, C) and roads (3, C). The annotator labelled salient objects only, so small details such as windows and doors may be real but unannotated: the hallucination rate is therefore an *upper-leaning* estimate. We did not review individual drawings to separate annotation granularity from true model error.

**Effect of constrained decoding.** Enforcing the JSON schema raised first-attempt validity (C: 14/15 → 15/15; B: 12/15 → 14/15) but left content metrics essentially unchanged (hallucination 0.438 → 0.438 for C and 0.537 → 0.530 for B; recall, region and colour identical or within 0.01) while adding about 1.5–1.8 s per drawing. The single remaining invalid output (B, one drawing) was a length truncation at the 700-token limit during a repetitive "unclear" list. In short, constrained decoding guarantees *format*, not *truth*.

Measure-consistency checks (not accuracy; the colour/region claims of the VLM were compared with pixel measurements) are in the project notes; for C they show 1 of 112 region claims placed in an empty region and 9 of 53 colour claims unsupported by pixels under prompt v2, an unsurprising consequence of providing those facts in the prompt.

---

## 7. Ablation Studies

All ablations are paired and use the same folds; "effect" is the change relative to the stated reference (negative ΔMAE = better).

| Factor | Contrast | Effect on OOF MAE (95% CI) | Verdict |
|---|---|---|---|
| Representation | 26 measures (ordinal HGB) → C2 raw CNN | −0.492 (−0.576, −0.413) | Large gain (raw input includes scan/paper traces) |
| Representation (trace-fair) | 26 measures (ordinal HGB) → C2 trace-neutral CNN | −0.363 (−0.442, −0.291) | Large gain remains without traces |
| Head | C1 softmax → C2 ordinal (raw; 3 seeds) | −0.077 (−0.091, −0.062) | Rule met; C2 adopted |
| Head | C1 → C2 (neutral input; seed 42) | −0.043 (−0.064, −0.022) | Same direction |
| Input | raw → trace-neutral (C1; seed 42) | +0.081 (+0.057, +0.105) | Worse |
| Input | raw → trace-neutral (C2; seed 42) | +0.129 (+0.108, +0.150) | Worse |
| Ensemble | C2 → soft vote C1+C2 (raw; 3 seeds) | −0.011 (−0.019, −0.004) | Below effect-size threshold; not adopted |
| Ensemble | C2 → soft vote + ordinal HGB (raw; seed 42) | +0.009 (−0.016, +0.036) | No gain |
| Objective | C2 → Gaussian soft labels σ = 1.0 | −0.001 (−0.019, +0.018) | No change; better calibration |
| Objective | C2 → squared-CDF + CE | +0.034 (+0.016, +0.053) | Worse |
| Post-hoc | none → temperature scaling | MAE 0; ECE10 −0.117 | Calibration only |
| Measures | all 26 → composition only / colour only / line-structure only | +0.048 / +0.049 / +0.057 | Each group alone is worse |
| Measures | all 26 → drop composition / colour / line-structure | +0.009 (n.s.) / +0.022 / +0.018 | Information is redundant across groups |

[Section 2–6 of `paper_facts.md`; D1b vs C2 ΔMAE +0.009 (−0.016, +0.036) from `sonuc_D1_farklar.csv`.] Within the 26 measures, the permutation importance was highest for total line length (ΔMAE +0.092 ± 0.018), a size-related absolute measure [documented, `sinif_duzeyi_ab.md`].

**Composition-pilot ablations (n = 15; prompt tuned on these drawings).** Prompt v2 → v3: schema validity 9/15 → 14/15 (C) and 8/15 → 12/15 (B) and out-of-lexicon identifiers 5 → 0 (C), but figure counts halved (C: 25 → 13 of 33 reference figures) and B recall fell 0.897 → 0.744; hallucination did not change (C: 0.439 → 0.438; B: 0.470 → 0.537, intervals overlap). Constrained decoding on top of v3: Section 6.8. Because v3 was derived from the same drawings, improvements from v2 to v3 are optimistic and have not been checked on independent drawings.

---

## 8. Discussion and Limitations

**What the results support.** (1) Grade is partly recoverable from a drawing's image: an ordinal CNN lowers MAE from 1.733 (always-median) and 1.547 (best classical model) to 1.068, with mostly neighbouring-grade errors (±2 accuracy 0.926 OOF). (2) An ordinal head is reliably (three seeds) better than a classification head. (3) Soft voting and neighbour-tolerant objectives give no worthwhile improvement under our rules. (4) A single temperature makes ordinal interval statements approximately honest; per-class probabilities remain over-confident. (5) A local 4B VLM with constrained decoding produces valid structured summaries and finds most annotated objects, but invents or over-lists items at a rate that fails our threshold.

**What the results do not support.** (i) *Generalisation to new schools.* Section-grouped CV leaves school-level cues (education level and school are confounded; trace features identify schools); the test split shares 98.7% of its sections with training. (ii) *"The model reads development."* Within a level, the CNN's correlation with grade is modest (Spearman 0.35–0.45) and its advantage over a level-aware median is not distinguishable from zero. Most of the gain is primary vs. secondary. (iii) *Shortcut diagnosis.* The 0.08–0.13 MAE penalty of trace-neutral input is consistent with some reliance on paper, edge or scanning cues, but it is also consistent with the neutralisation removing real drawing information (pale colours, mask errors) and with the input-domain shift. We did not run a causal test (e.g. trace transplantation between drawings). (iv) *Clinical meaning.* A grade estimate is a similarity to peers; it is not a developmental age, a delay indicator or a diagnosis, and no emotion or clinical label is predicted here.

**Limitations.**
- *Data.* One dataset from schools in one locality (per project documentation; **unverified** against the dataset paper, so no geographic claim is made); two drawings per student with emotion-task prompts; mild class imbalance; 512×362 scans only. Student-level dependence is handled by section grouping, not by an independent external set.
- *Statistics.* Single fold seed (42) for most comparisons; CIs reflect section resampling, and training-seed variance was quantified only for C1, C2 and D1a on raw input (neutral input and neighbour-tolerant candidates are single-seed). The decision rules are author-defined and were not externally pre-registered. Multiple candidates were compared; we list them all, but residual selection optimism exists (the OOF numbers used for selection are slightly optimistic for the chosen model).
- *Calibration.* $T$ is a single scalar learned on OOF folds from models trained on 80% of the data and applied to a model trained on 100% of the data; calibration for the top-class probability remains imperfect; the band thresholds were set after viewing the OOF data.
- *Test split.* Opened once; optimistic; not an independent test, and not available again for this task.
- *Composition pilot.* **Exploratory pilot with 15 development drawings, one annotator, no inter-rater agreement, a prompt tuned on those drawings, a single run per configuration (greedy decoding), author-set thresholds, and the 35 evaluation drawings unopened.** The annotation granularity affects hallucination; closed-vocabulary matching excludes free-text "other" objects; CIs are wide (n = 15). Florence-2-style grounding (approach D) was planned but not run; no fine-tuning was performed; larger VLMs and other open models were not evaluated. We found no peer-reviewed benchmark for this specific setting, but our literature search was limited.
- *Scope.* The report integrates the grade estimate optionally, as peer-referenced descriptive information. Composition summaries are not integrated and no final composition model exists.

**Reproducibility.** Code and tests are in the repository (branch `kido-development`); configuration and checkpoint hash of the final model, fold-file hash and the test-result record are committed (`docs/final_model/`); per-experiment documents are `docs/sinif_duzeyi_*.md` and `docs/arastirma/kompozisyon/`. Raw KIDO images, student-level outputs and annotations are not redistributed; the public dataset must be obtained from its authors [1].

---

## 9. Conclusion

On KIDO, school grade is estimable from the scanned drawing image (a contribution of non-drawing cues cannot be excluded) with a mean error of about one grade under a section-grouped protocol, and an ordinal CNN is clearly preferable to interpretable measures alone (also with trace-neutral inputs: ΔMAE −0.36) and to a classification head. Most of the improvement comes from separating primary from secondary drawings; within a level, the model is only modestly informative and is not shown to beat the privileged level-aware median. Trace-neutral inputs reduce accuracy, a signal of possible dependence on non-drawing cues that warrants further, causal, investigation, and the official test cannot answer generalisation questions because it shares sections with training. Soft voting and neighbour-tolerant objectives did not meet our improvement rules, whereas ordinal temperature scaling improves interval calibration at no cost to accuracy. The exploratory composition pilot shows that constrained decoding can make a small local VLM emit valid structured descriptions, but hallucination (0.44) remains more than twice the acceptable threshold; this pipeline is a research note, not a clinical component. Priorities for future work: external or school-held-out evaluation, a second annotator and the unopened 35-drawing set for the composition task, and causal tests of the trace-neutral result.

---

## 10. References

Verification status refers to what we checked while preparing this report: **V** = bibliographic details confirmed from the publisher, arXiv or conference-proceedings record found by web search; abstracts/records only, full texts were not read unless stated.

1. Çiftçi, S., Karcı, H., Karaca, N., Söylemez, B., & Koçakoğlu, H. (2025). Emotion Analysis of Children's Drawings. *IEEE Access*, 13, 159730–159748. doi:10.1109/ACCESS.2025.3606359. (KIDO dataset paper; dataset public release: github.com/serdarciftci/KIDO.) **V** (record and abstract-level facts, including the reported F1 of up to 79.03%, retrieved via the journal listing; full text not read)
2. Long, B., Fan, J. E., Huey, H., Chai, Z., & Frank, M. C. (2024). Parallel developmental changes in children's production and recognition of line drawings of visual concepts. *Nature Communications*, 15, 1191. doi:10.1038/s41467-023-44529-9. **V**
3. Liu, Z., Mao, H., Wu, C.-Y., Feichtenhofer, C., Darrell, T., & Xie, S. (2022). A ConvNet for the 2020s. *CVPR 2022*, 11976–11986. arXiv:2201.03545. **V**
4. Cao, W., Mirjalili, V., & Raschka, S. (2020). Rank consistent ordinal regression for neural networks with application to age estimation. *Pattern Recognition Letters*, 140, 325–331. arXiv:1901.07884. **V** (arXiv record; volume/pages as listed there)
5. Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On calibration of modern neural networks. *ICML 2017*, PMLR 70, 1321–1330. arXiv:1706.04599. **V**
6. Loshchilov, I., & Hutter, F. (2019). Decoupled weight decay regularization. *ICLR 2019*. arXiv:1711.05101. **V**
7. Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830. **V**
8. Cohen, J. (1968). Weighted kappa: Nominal scale agreement with provision for scaled disagreement or partial credit. *Psychological Bulletin*, 70(4), 213–220. doi:10.1037/h0026256. **V**
9. Hasler, D., & Süsstrunk, S. (2003). Measuring colourfulness in natural images. *Proc. SPIE 5007, Human Vision and Electronic Imaging VIII*, 87–95. doi:10.1117/12.477378. **Partially verified** (publication details from the EPFL repository record and secondary references; PDF not opened)
10. Qwen Team. (2025). Qwen3-VL Technical Report. arXiv:2511.21631. **V** (arXiv record)
11. Marafioti, A., et al. (2025). SmolVLM: Redefining small and efficient multimodal models. arXiv:2504.05299. **V** (we used the SmolVLM2-2.2B-Instruct checkpoint; the cited paper describes the SmolVLM family)
12. Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient finetuning of quantized LLMs. *NeurIPS 2023*. arXiv:2305.14314. **V** (cited for the 4-bit NormalFloat (NF4) data type)
13. Li, Y., Du, Y., Zhou, K., Wang, J., Zhao, W. X., & Wen, J.-R. (2023). Evaluating object hallucination in large vision-language models. *EMNLP 2023*, 292–305. doi:10.18653/v1/2023.emnlp-main.20. **V**
14. noamgat. lm-format-enforcer (software, MIT licence, v0.11.3). github.com/noamgat/lm-format-enforcer. **V** (repository and package listing; no associated paper)

**Software versions used in the composition pilot:** torch 2.11.0+cu128, transformers 5.26.0, bitsandbytes 0.50.2, lm-format-enforcer 0.11.3; model revisions Qwen3-VL-4B-Instruct `ebb281ec70b05090aa6165b016eac8ec08e71b17`, SmolVLM2-2.2B-Instruct `be92141c8d0ceb98596a923c308ac2bbb4a7c466`.
