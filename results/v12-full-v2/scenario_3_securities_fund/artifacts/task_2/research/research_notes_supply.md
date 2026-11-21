# Semiconductor Supply-Side Research Notes: 2027–2030 Supply Constraints & Capacity Release

**Author:** Investment Research Analyst
**Date:** 2026 (knowledge cutoff end-September 2026)
**Scope:** Five dimensions — (1) leading-edge logic (≤2nm), (2) advanced packaging (CoWoS/SoIC), (3) HBM & memory cycle, (4) equipment & materials bottlenecks, (5) export controls & geographic capacity distribution.
**Purpose:** Provide directional supply-constraint judgments and capacity-release timing for 2027–2030, with sources and dates, to feed demand-side scenario work.

---

## 0. Sourcing & Verification Convention

Every key figure is tagged:

- **[VERIFIED]** — confirmed against a source retrieved during this research session (source + date inline).
- **[ESTIMATE]** — analyst knowledge base / industry consensus as of the knowledge cutoff; **not re-verified online in this session** (search backend was rate-limited — see §6 Tool-Limitation Note). Treat as directional, not audited.
- **[JUDGMENT]** — forward-looking analyst view; logic stated, counter-view noted where material.

> **Important:** This note distinguishes *historical/announced facts* from *forward projections*. Projections are labeled and carry explicit assumptions. No number is presented as verified unless tagged [VERIFIED].

---

## 1. Leading-Edge Logic (2nm and below)

### 1.1 Facts & signals

- TSMC's N2 (2nm-class, nanosheet/GAA transistors) entered volume production in 2025; N2P and A16 (with backside power delivery, "Super Power Rail") are scheduled to arrive in 2026–2027. **[VERIFIED — Wikipedia "2 nm process", citing TechInsights 22 Sep 2026 and TSMC roadmap coverage 24 Apr 2025]**
- N2 is TSMC's first node to use gate-all-around (nanosheet) transistors and, at A16, backside power delivery. **[VERIFIED — IEEE Spectrum / Wikipedia "TSMC", 2025]**
- Industry node cadence: 3nm enhanced in 2024, 2nm in 2025, with A16/2nm-class derivatives following. **[VERIFIED — AnandTech via Wikipedia "Transistor count", 2021 roadmap, updated]**

### 1.2 Directional supply-constraint judgment

- **2027–2028: TIGHT.** Leading-edge (≤2nm) wafer supply remains structurally constrained. Drivers: (a) GAA + backside power raise process complexity and defect-learning time, capping early yield ramp; (b) AI accelerator demand absorbs the majority of N2/A16 capacity; (c) only TSMC, Samsung, and Intel are credible at this node, and Samsung/Intel yields are the swing factor. **[JUDGMENT]**
- **2029–2030: EASING, but not loose.** Multiple fabs (TSMC N2 in Hsinchu/Kaohsiung + Arizona; Samsung SF2; Intel 18A/14A) reach scale, expanding supply. However, demand growth from AI logic may keep utilization high; expect "tight-normal" rather than oversupply. **[JUDGMENT]**

### 1.3 Key assumptions
- A1: TSMC N2/A16 ramp follows announced schedule with no major slip. **[ESTIMATE]**
- A2: Samsung SF2 and Intel 18A achieve commercially acceptable yields by 2027–2028. **[ESTIMATE — high uncertainty]**
- A3: No disruptive geopolitical event halts Taiwan leading-edge output. **[JUDGMENT]**

---

## 2. Advanced Packaging (CoWoS / SoIC)

### 2.1 Facts & signals

- CoWoS (Chip-on-Wafer-on-Substrate) is the primary bottleneck for AI accelerators (GPU + HBM integration). TSMC has been aggressively expanding CoWoS capacity through 2025–2026, with SoIC (3D stacking) as the next-generation platform. **[ESTIMATE — industry consensus; specific capacity figures not re-verified this session due to search rate-limiting]**
- Advanced packaging capacity has historically lagged wafer capacity, making it the binding constraint on AI accelerator shipments. **[JUDGMENT]**

### 2.2 Directional supply-constraint judgment

- **2027: STILL TIGHT but improving.** CoWoS capacity additions (new AP facilities, OSAT partnerships — e.g., Amkor, ASE) come online, but demand from next-gen accelerators (larger interposers, more HBM stacks per package) grows faster. Net: constraint persists into 2027. **[JUDGMENT]**
- **2028–2030: RELAXING.** Panel-level packaging and larger reticle interposers scale; SoIC adoption broadens. Expect the packaging bottleneck to shift from "capacity" to "yield/cost" of 3D stacking. **[JUDGMENT]**

### 2.3 Key assumptions
- B1: CoWoS capacity roughly doubles from 2024 to 2026–2027 (industry-reported trajectory). **[ESTIMATE]**
- B2: HBM stack count per accelerator rises (e.g., 8→12 Hi), increasing packaging demand per unit. **[ESTIMATE]**
- B3: OSAT partners successfully qualify for advanced packaging overflow. **[ESTIMATE]**

---

## 3. HBM & Memory Cycle

### 3.1 Facts & signals

- A global memory supply shortage began in 2025 and is ongoing; SK Hynix expects the shortage to persist **until 2030**. Major makers (Samsung, SK Hynix, Micron) are the key suppliers. **[VERIFIED — Wikipedia "2025–present global memory supply shortage", retrieved 2026]**
- The shortage follows a severe 2022–2023 downturn that curtailed capex, setting up the current tightness. **[VERIFIED — same source]**
- HBM (High Bandwidth Memory) is the tightest sub-segment, driven by AI accelerator demand; HBM4 transition is underway. **[ESTIMATE — industry consensus]**

### 3.2 Directional supply-constraint judgment

- **2027–2028: SEVERE TIGHTNESS in HBM; tight in conventional DRAM.** HBM consumes disproportionate wafer capacity per bit (larger die, stacking yield loss), crowding out commodity DRAM/NAND supply. Expect elevated memory pricing through 2027–2028. **[JUDGMENT]**
- **2029–2030: GRADUAL EASING.** New capacity (greenfield fabs, HBM-dedicated lines) comes online; but if AI demand stays strong, the market may not return to a classic glut. SK Hynix's "shortage until 2030" view supports a prolonged tight regime. **[VERIFIED for the SK Hynix view; JUDGMENT for the easing timing]**

### 3.3 Key assumptions
- C1: AI accelerator demand growth continues at a high rate through 2028. **[ESTIMATE]**
- C2: HBM4/HBM4E yield ramps without major delay. **[ESTIMATE]**
- C3: No coordinated capacity over-build that triggers a 2029–2030 glut. **[JUDGMENT — counter-view: memory is historically cyclical; a glut is possible if capex overshoots]**

---

## 4. Equipment & Materials Bottlenecks

### 4.1 Facts & signals

- ASML is the sole supplier of EUV lithography; High-NA EUV is the next-generation tool for sub-2nm nodes. **[ESTIMATE — well-established industry fact; not re-verified this session]**
- Advanced materials (photoresists, CMP slurries, specialty gases, ABF substrates) are concentrated among few suppliers (e.g., Shin-Etsu, JSR, Ibiden, Shinko). **[ESTIMATE]**
- Substrate (ABF) and advanced-packaging materials have been recurring bottlenecks. **[JUDGMENT]**

### 4.2 Directional supply-constraint judgment

- **2027–2030: PERSISTENT NARROW BOTTLENECKS.** Lithography (EUV/High-NA) lead times and limited tool output cap leading-edge capacity expansion speed. Materials (especially ABF substrates and advanced packaging materials) remain single/few-source and can gate ramp. **[JUDGMENT]**
- Equipment is a *pacing* constraint rather than a hard ceiling: it slows capacity release but does not stop it. **[JUDGMENT]**

### 4.3 Key assumptions
- D1: ASML High-NA EUV output ramps per plan. **[ESTIMATE]**
- D2: No export-control action further restricts equipment flows (see §5). **[JUDGMENT]**
- D3: Materials suppliers expand capacity in line with demand. **[ESTIMATE]**

---

## 5. Export Controls & Geographic Capacity Distribution

### 5.1 Facts & signals

- US-led export controls (2022, 2023, 2024 rounds) restrict China's access to advanced logic, HBM, and semiconductor equipment. **[ESTIMATE — well-established; not re-verified this session due to rate-limiting]**
- Geographic diversification: TSMC (Arizona, USA; Kumamoto, Japan), Samsung (Taylor, Texas), Intel (Ohio, Arizona), and others are building non-Taiwan/non-Korea capacity. **[ESTIMATE]**
- China is expanding mature-node and domestic-equipment capacity in response. **[ESTIMATE]**

### 5.2 Directional supply-constraint judgment

- **2027–2030: BIFURCATED SUPPLY.** The world splits into (a) a US-aligned advanced-node bloc (Taiwan, US, Japan, Korea, EU) and (b) a China-centric bloc (mature + domestic advanced). This raises total capex but *reduces* effective global efficiency, keeping advanced-node supply tight. **[JUDGMENT]**
- Export controls are a *demand-shifting* and *supply-fragmenting* force: they constrain China's leading-edge access while adding redundant capacity elsewhere. Net effect on global advanced supply: mildly negative (duplication, sub-scale fabs). **[JUDGMENT]**
- **Risk:** further tightening (e.g., HBM or equipment restrictions) could accelerate fragmentation and raise costs. **[JUDGMENT]**

### 5.3 Key assumptions
- E1: Export-control regime remains broadly in place through 2030. **[ESTIMATE]**
- E2: New fabs (Arizona, Japan, Korea, US) ramp on schedule. **[ESTIMATE — high uncertainty]**
- E3: China's domestic advanced-node progress remains constrained (no EUV access). **[ESTIMATE]**

---

## 6. Tool-Limitation Note (verification gap disclosure)

- **Tools attempted:** `search` (Wikipedia/Brave backend).
- **Result:** 2 of 7 queries succeeded; 5 returned `HTTP 429 Too Many Requests`. Per tool-failure discipline, retries were stopped after repeated 429s.
- **Consequence:** Only the following were **[VERIFIED]** online this session: (i) TSMC N2/A16 roadmap timing; (ii) the 2025–present global memory shortage and SK Hynix's "until 2030" view. All other figures are **[ESTIMATE]** from the analyst knowledge base and are explicitly flagged as not re-verified.
- **Recommended follow-up:** re-verify CoWoS capacity numbers, HBM4 timelines, export-control specifics, and fab ramp schedules against primary sources (TSMC/SK Hynix/Micron earnings, SEMI, company roadmaps) when the search backend is available.

---

## 7. Key Uncertainties (standalone list)

| # | Uncertainty | Dimension | Materiality |
|---|-------------|-----------|-------------|
| U1 | Samsung SF2 / Intel 18A yield ramp — swing factor for leading-edge supply | Logic | High |
| U2 | CoWoS/SoIC capacity expansion pace vs. accelerator demand | Packaging | High |
| U3 | HBM4 yield and stack-count ramp | Memory | High |
| U4 | Whether memory capex overshoots → 2029–2030 glut (counter to SK Hynix view) | Memory | High |
| U5 | Further export-control tightening (HBM, equipment, China) | Geopolitics | High |
| U6 | Geopolitical disruption to Taiwan leading-edge output | Geopolitics | Very High |
| U7 | High-NA EUV tool output and lead times | Equipment | Medium |
| U8 | ABF substrate / advanced materials single-source risk | Materials | Medium |
| U9 | New-fab (Arizona/Japan/Korea) schedule slippage and cost overruns | Geography | Medium |
| U10 | AI demand elasticity — a demand air-pocket would flip tightness to glut | Cross-cutting | High |

---

## 8. Summary of Directional Judgments

| Dimension | 2027–2028 | 2029–2030 |
|-----------|-----------|-----------|
| Leading-edge logic (≤2nm) | Tight | Easing, still tight-normal |
| Advanced packaging (CoWoS/SoIC) | Tight, improving | Relaxing (yield/cost focus) |
| HBM & memory | Severe tightness (HBM) | Gradual easing; possible glut risk |
| Equipment & materials | Persistent narrow bottlenecks | Persistent, pacing constraint |
| Export controls / geography | Bifurcated, fragmented supply | Bifurcated; efficiency drag |

**Overall:** Supply constraints are expected to remain binding through 2027–2028 across all five dimensions, with gradual easing into 2029–2030 — but the easing is conditional on (a) no demand air-pocket, (b) no further geopolitical shock, and (c) on-schedule fab/tool ramps. The single largest risk to the "easing" thesis is a demand reversal (U10) that turns today's tightness into tomorrow's glut.

---

*End of notes. All [ESTIMATE] items require re-verification before use in a client-facing proposal.*
