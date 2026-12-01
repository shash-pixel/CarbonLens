# CarbonLens Scientific Methodology & Hybrid Environmental Estimation Architecture

**Version:** 2.1 (Hybrid Estimation Upgrade)  
**Status:** Defensible Environmental Accounting Specification  
**Philosophy:** *"Measure what is observable. Estimate what is defensible. Disclose what is unknown."*

---

## 1. Executive Summary & Hybrid Architecture

CarbonLens provides research-backed environmental footprint estimation and analytics for Large Language Model (LLM) inference. To deliver actionable environmental intelligence without sacrificing scientific integrity, CarbonLens implements a **Hybrid Environmental Estimation Decision Engine**:

```
                       ┌───────────────────────────────┐
                       │ Request Telemetry Collected   │
                       │ (Input/Output Tokens, Latency)│
                       └──────────────┬────────────────┘
                                      │
                       Does model profile exist in registry?
                                      │
                      ├── No ─────────┴───────── Yes ──┐
                      ▼                                ▼
          ┌───────────────────────┐         Is profile empirical or proxy?
          │ PATH C: UNAVAILABLE   │                    │
          │ Unobservable hardware │         ├── Empirical ─────── Proxy ─┐
          │ No proxy profile      │         ▼                            ▼
          └───────────────────────┘  ┌──────────────────┐   ┌────────────────────────┐
                                     │ PATH A:          │   │ PATH B:                │
                                     │ Empirical        │   │ Research-Based Proxy   │
                                     │ Calibrated Model │   │ Analytical Transformer │
                                     │ (e.g., H100)     │   │ Model (e.g., Gemini)   │
                                     └────────┬─────────┘   └───────────┬────────────┘
                                              │                         │
                                              └────────────┬────────────┘
                                                           ▼
                                            Are tokens reported & valid?
                                                           │
                                            ├── No ────────┴──────── Yes ─┐
                                            ▼                             ▼
                                   ┌────────────────┐         Are Carbon & Water
                                   │ UNAVAILABLE    │         factors present?
                                   └────────────────┘                     │
                                                           ├── No ────────┴──────── Yes ─┐
                                                           ▼                             ▼
                                                ┌──────────────────┐            ┌─────────────────┐
                                                │ PARTIAL          │            │ FULL ESTIMATE   │
                                                │ Energy only      │            │ (Energy, Carbon,│
                                                └──────────────────┘            │  Water Bounded) │
                                                                                └─────────────────┘
```

---

## 2. Estimation Pathways

### PATH A: Empirical / Calibrated Estimation
* **Applicability:** Open-weights architectures evaluated on verified, physically instrumented accelerator hardware (e.g., `meta-llama/Llama-3-8B-Instruct` on NVIDIA H100 SXM5 80GB HBM3).
* **Provenance:** Derived from peer-reviewed experimental literature (Vartziotis et al., 2026; MLPerf Inference v4.0).
* **Badge:** `EMPIRICAL / CALIBRATED ESTIMATE`

### PATH B: Research-Based Proxy Estimation
* **Applicability:** Hosted proprietary API models (e.g., `gemini-3.5-flash-lite`, `gemini-2.5-flash`, `gemini-1.5-flash`, `gemini-1.5-pro`) where provider-side execution telemetry is unexposed.
* **Methodology:** Implements an independently validated, peer-reviewed token-phase analytical transformer model. Energy is separated into prompt prefill ($C_{\text{in}}$) and autoregressive token decoding ($C_{\text{out}}$), factoring in FP8/INT8 quantized inference and server baseline idle capacity amortized per query.
* **Badge:** `RESEARCH-BASED PROXY ESTIMATE`
* **Mandatory Disclosure:**
  > *"Research-based proxy estimate — not directly measured by Google. The actual serving accelerators, cluster routing, dynamic batching, and electricity sourcing behind the Gemini API are not observable through developer endpoints."*

### PATH C: Unavailable Fallback
* **Applicability:** Models with no empirical hardware measurements and no defensible proxy profile, or requests where token usage was not reported by the API.
* **Integrity Rule:** Missing environmental metrics are recorded as `NULL` and displayed as unavailable. CarbonLens **never outputs $0\text{ Wh}$ or silently substitutes Google's benchmark**.

---

## 3. Mathematical Formulations

### 3.1 Phase-Aware Dynamic Energy Model
Total electrical energy $E_{\text{request}}$ is computed from actual provider-reported tokens:

$$E_{\text{request}} = (T_{\text{in}} \cdot C_{\text{in}}) + (T_{\text{out}} \cdot C_{\text{out}}) + E_{\text{overhead}}$$

Where:
* $T_{\text{in}}$: Provider-reported prompt tokens (input).
* $T_{\text{out}}$: Provider-reported completion tokens (output).
* $C_{\text{in}}$: Calibrated or proxy prefill energy coefficient ($\text{Wh/token}$).
* $C_{\text{out}}$: Calibrated or proxy decoding energy coefficient ($\text{Wh/token}$).
* $E_{\text{overhead}}$: Fixed per-query setup and baseline idle capacity allocation ($\text{Wh}$).

Parametric uncertainty is propagated across low, central, and high bounds:
* $E_{\text{low}} = (T_{\text{in}} \cdot C_{\text{in,low}}) + (T_{\text{out}} \cdot C_{\text{out,low}}) + E_{\text{overhead,low}}$
* $E_{\text{central}} = (T_{\text{in}} \cdot C_{\text{in,central}}) + (T_{\text{out}} \cdot C_{\text{out,central}}) + E_{\text{overhead,central}}$
* $E_{\text{high}} = (T_{\text{in}} \cdot C_{\text{in,high}}) + (T_{\text{out}} \cdot C_{\text{out,high}}) + E_{\text{overhead,high}}$

### 3.2 Operational Greenhouse Gas Emissions (Scope 2)
$$\text{Emissions (g CO}_2\text{e)} = \left(\frac{E_{\text{request}} (\text{Wh})}{1000}\right) \times \text{PUE}_{\text{effective}} \times I_{\text{grid}} (\text{g CO}_2\text{e/kWh})$$

* **PUE Double-Counting Prevention:** If the energy boundary already accounts for data center facility overhead, $\text{PUE}_{\text{effective}} = 1.00$. Otherwise, facility PUE ($\approx 1.10$) is applied.
* **Grid Emission Factor:** Default $436.0\text{ g CO}_2\text{e/kWh}$ (IEA Global Average Electricity Intensity, 2023).

### 3.3 Consumptive Water Footprint
$$\text{Water (mL)} = \left(\frac{E_{\text{request}} (\text{Wh})}{1000}\right) \times \text{WUE (L/kWh)} \times 1000 = E_{\text{request}} (\text{Wh}) \times \text{WUE (L/kWh)}$$

* Accounts for on-site evaporative cooling tower losses plus off-site thermoelectric generation cooling consumption.
* Default $\text{WUE} = 1.08\text{ L/kWh}$ (US Data Center Average, Shehabi et al., 2016).

---

## 4. Benchmark Comparison Protocol & Boundary Safeguards

CarbonLens centrally retains Google's published median Gemini Apps text-prompt benchmark (May 2025 analysis, Elsworth et al., arXiv:2508.15734):
* **Energy Reference:** $0.24\text{ Wh}$
* **Emissions Reference:** $0.03\text{ g CO}_2\text{e}$
* **Consumptive Water Reference:** $0.26\text{ mL}$

When an empirical or proxy estimate is generated, CarbonLens computes:

$$\Delta\% = \left(\frac{\text{Value}_{\text{estimated}} - \text{Value}_{\text{reference}}}{\text{Value}_{\text{reference}}}\right) \times 100$$

$$\text{Absolute Difference} = \text{Value}_{\text{estimated}} - \text{Value}_{\text{reference}}$$

### Boundary Compatibility Notice:
Google's benchmark evaluates a full-stack serving system (TPU accelerators, host CPU, DRAM, provisioned idle capacity, and fleet PUE ~1.10) for a consumer median query. Developer API requests using proxy models operate with different system boundaries. The UI displays an explicit warning clarifying that benchmark comparisons are **contextual reference points, not equivalent validation scores**.

---

## 5. Research Sources & Licensing Disclosures

1. **Elsworth et al. (2025), Google Research:** *Measuring the Environmental Impact of Delivering AI at Google Scale.* arXiv:2508.15734.
2. **Horswill et al. (2026), Greenpixie:** *Greenpixie's AI Token Methodology.* arXiv:2609.33965.  
   *(Notice: Greenpixie's paper is licensed under CC BY-NC-ND 4.0. CarbonLens does not copy, reproduce, or extract Greenpixie's proprietary regression coefficients. Independent mathematical formulations are utilized).*
3. **Vartziotis et al. (2026):** *From Tokens to Watt-hours: Analytical Energy Estimation for LLM Inference on Modern GPUs.* arXiv:2607.26571.
4. **Patterson et al. (2021):** *Carbon Emissions and Large Neural Network Training.* arXiv:2104.10350.
5. **Shehabi et al. (2016):** *United States Data Center Energy Usage Report.* LBNL-1005775.
6. **International Energy Agency (2023):** *Emissions Factors 2023 Database.* IEA, Paris.
