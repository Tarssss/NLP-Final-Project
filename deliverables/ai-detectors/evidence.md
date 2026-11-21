# Task 2 source ledger — reporter
Review date: 2026-11-19. This is an evidence review of published research, not a new detector experiment.
Claim: “AI-writing detectors can reliably determine whether a university student's assignment was written by AI.”
Interpretation: reliable stand-alone authorship determination. No specific detector, version, threshold or assignment type was supplied. These are editorial assumptions from chief_editor/detectors/brief.md, not confirmed user preferences.

## Source A — Liang et al. (2023)
Title: GPT detectors are biased against non-native English writers. Patterns. Published 2023-07-10. DOI: https://doi.org/10.1016/j.patter.2023.100779
Primary full-text archive endpoint: https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10382961/fullTextXML
Unchanged original XML, source_id liang-2023-detector-bias; SHA-256 0f4d1cf28aa78a7567d73885ae17b0df07f02d8870382827ac0be0e7e8c322f3.
Captured in this session at 2026-11-19T02:34:05.277477+00:00. Reporter read the complete 49-line archive using primary_source.read; checked at 02:50:14.700076 UTC. This was offline_snapshot, live_retrieved=false. Availability alone is not claim verification.
L14 and L18: seven detectors tested on 91 human-written TOEFL essays collected from a Chinese educational forum and 88 US eighth-grade essays. Mean false-positive rate on TOEFL essays across the seven detectors: 61.3%. In contrast the US essay set was classified with high accuracy.
L14: 19.8% of TOEFL essays were flagged by all seven detectors; 97.8% were flagged by at least one. These are separate aggregation rules, not the false-positive rate of each tool.
L21–30: writing style and editing affected classification; authors discuss fairness and intended-use evaluation.
Scope: historical tools and selected datasets. The comparison does not isolate first language from every other difference between samples. Eighth-grade and TOEFL essays do not constitute a representative sample of today's university assignments. This scope qualification is our methodological inference, not a reported causal finding.

## Source B — Weber-Wulff et al. (2023)
Title: Testing of detection tools for AI-generated text. International Journal for Educational Integrity 19, 26. Published 2023-12-25. DOI: https://doi.org/10.1007/s40979-023-00146-z
Version-of-record primary PDF in authors' institutional repository: https://eprints.whiterose.ac.uk/id/eprint/207396/1/s40979-023-00146-z.pdf
source_id weber-wulff-2023-detectors; original PDF SHA-256 d709bd8c286a53b007f12fdd57e4d1304fd88577b285da738819d27c1c0fd787. Lossless gzip archive; extracted-text SHA-256 63e0c220c6889aeeb63684930354d4aa7ec2524ec2ad9bc40c6898d16fac3e7a.
Captured in this session at 2026-11-19T02:32:04.821928+00:00. Reporter read original extracted lines 1–70, 500–579, 850–1049 and 1050–1149 via primary_source.read. Offline_snapshot, live_retrieved=false; this is not a fresh publisher fetch.
L503–504 and L568: 54 cases with known ground truth, tested across 14 tools, 756 tests.
L523–537: 12 publicly accessible tools plus two commercial systems. L546–568: testing took place March–May 2023, with different date windows for the commercial tools.
L515–519: commercial providers knew about the testing and had access to full test documents; note comparability limitations.
L866–909: distinguishes false positives (human text flagged as AI) from false negatives (AI text missed). Results differ across tools.
L950–952 and L1029–1033: editing/paraphrasing worsened detection; no tool correctly classified all edited/paraphrased AI texts in these tests. This is a historical study result, not a tested 2026 statement.
L1058–1062: authors advise against treating detector reports alone as the basis for reporting cheating; further conversation is needed.
L1087–1097: English only; limited documents; code performance not specifically tested; repeatability not systematically examined; iterative human–AI hybrid writing was not tested.
We avoid numerical cells from flattened PDF tables because column layout can be ambiguous. Qualitative statements above are supported by narrative text.

## Claim-to-evidence decisions
C1 A detector score alone establishes who wrote an assignment: NOT ESTABLISHED by the reviewed evidence; historical studies expose both false accusations and missed AI text.
C2 Errors can be uneven across writer groups: SUPPORTED within Source A's selected 2023 samples; not a universal causal rate.
C3 Editing can alter detector performance: SUPPORTED by both studies in their test settings.
C4 Every current detector has a 61.3% error rate: UNSUPPORTED; excluded.
C5 All present or future detectors are useless: UNSUPPORTED; excluded.
C6 What a named 2026 product achieves on this university's assignments: NOT VERIFIED; no current product, threshold or local validation dataset supplied.

## Access and verification record
Both successful Task 2 reads were explicitly offline original-source archives captured in this conversation. Their tool attempts are recorded in reporter/primary_source_evidence/attempts.jsonl. No live detector service was tested, no three-paragraph synthetic demonstration was used, and no accuracy result is ours.
Source preparation encountered a publisher client challenge; the alternative institutional PDF was actually obtained. We do not present that blocked publisher page as a successful body retrieval. Task 2 itself used read, not fetch, so it has no new publisher HTTP outcome to report.
No Wikipedia or secondary news report was needed. This file is internal evidence and must stay separate from reader copy.