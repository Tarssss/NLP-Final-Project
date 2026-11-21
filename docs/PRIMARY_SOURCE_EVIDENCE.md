# Primary-source evidence workflow

The v12 newsroom review found that search snippets and a republished press release
were carrying claims whose original sources were unavailable. The v1.4
`primary_source` tool adds actual source reading. It does not manufacture an
experiment, infer truth from a successful HTTP response, or bypass access controls.

## Main-flow integration

`Config` registers `primary_source` as an explicitly authorized tool. The default
researcher and Mid_Test reporter, fact_checker and investment research roles have
it. Generated agents must request it within the caller's `allowed_tools`; merely
having `search` does not silently add permissions. The newsroom SOP is injected
through the existing SkillLibrary role/capability matcher.

1. `primary_source(mode="search", query="detectors")` lists relevant curated IDs.
2. `primary_source(mode="read", source_id="liang-2023-detector-bias", line_count=100)`
   reads a hash-checked, dated snapshot without network access.
3. `primary_source(mode="read", source_id="weber-wulff-2023-detectors", start_line=520, line_count=40)`
   reads another location; inspect surrounding paragraphs and PDF page markers.
4. `primary_source(mode="fetch", source_id="hkust-unitree-2026-mou")` requests the
   exact registered public publisher URL once. The current registry repairs the
   erroneous HKUST URL used in the previous run. A correct URL is still not a
   guarantee that a future request will succeed.

Search results are catalogue metadata, not retrieved evidence. `body_available`
means the original body passed identity and content checks. `claim_verification`
always remains `NOT_ASSESSED`: the researcher must map individual claims to
source lines/pages, then a different role checks them independently.

## Real materials and provenance

| ID | Source and date | Offline material | Scope |
| --- | --- | --- | --- |
| liang-2023-detector-bias | Liang et al., Patterns, DOI 10.1016/j.patter.2023.100779, online 2023-07-10 | Unmodified full article XML from Europe PMC; 36,463 bytes | Original 2023 study, not current detector testing |
| weber-wulff-2023-detectors | Weber-Wulff et al., International Journal for Educational Integrity, DOI 10.1007/s40979-023-00146-z, 2023-12-25 | Complete 39-page published PDF from White Rose Research Online, losslessly gzipped; deterministic pypdf text plus page markers | Original methods/results/tables/limitations; ambiguous table layout requires inspecting the PDF |
| hkust-unitree-2026-mou | HKUST official newsroom, 2026-11-09 | No copyrighted full article bundled; direct public retrieval | Institutional announcement, not independent corroboration |
| nvidia-fy2025-10k | NVIDIA filing in SEC EDGAR, 2025-02-26 | Direct public retrieval only | Historical issuer financials, not current valuation or market-wide estimates |

The manifest records the actual retrieval time, source URL and final URL, raw
SHA-256, authors, publication date, source type, licence and limitations. Separate
`*.capture.json` files retain acquisition metadata. The PDF archive has both a
compressed-file hash and original-PDF hash; its extracted text has a separate
hash. `.gitattributes` prevents checkout newline conversion from silently changing
the stored bytes. No model-written paragraphs or made-up detector outputs are
used as the archived originals.

Liang's XML retains the CC BY-NC-ND 4.0 notice and is bundled unchanged for this
non-commercial educational project. Weber-Wulff's PDF retains author attribution
and CC BY 4.0 notice. Its text extraction adds page markers but no paraphrases.
Publisher third-party-image restrictions still apply. To view the original PDF,
decompress `data/primary_sources/weber_wulff_2023.pdf.gz` with a gzip-compatible
tool. To reproduce the text, use `pypdf.PdfReader`, concatenate each page's
`extract_text()` with `--- PDF PAGE N ---` markers, and write UTF-8. Text line
endings are part of the recorded file hash; recomputation on another platform
may need LF/CRLF normalization before comparing extraction output.

## Failure and scope rules

The tool accepts source IDs, not arbitrary URLs. Operators add new sources to the
manifest after checking provenance, public access and redistribution rights.
There is no URL probing, redirect traversal, login automation, browser challenge
workaround, paid-content access or retry loop. HTTP 403/404/429, redirects,
timeouts, unsupported content, oversized bodies, checksum mismatches and HTTP-200
challenge pages fail with `ToolResult.success=false` and `body_available=false`.
No failed request is automatically replaced by a successful archive result.

Every read/fetch attempt is logged in the calling agent's
`primary_source_evidence/attempts.jsonl`. A successful live request additionally
saves the original response and extracted text in a unique attempt directory.
When a live source fails and an archive exists, the result explicitly suggests a
separate `read` call and shows the archive date. Such a read remains
`live_retrieved=false`. During development, Springer's direct endpoint returned
an HTTP-200 `Client Challenge` shell; it was rejected, not bundled as article
text. The genuine full PDF was obtained from the authors' public university
repository. Initial size-limited partial downloads were discarded.

For S2-T2, the default deliverable is a literature fact-check. A new empirical
test needs an independently labelled dataset, known provenance/licence, named
detector/version, protocol and actual returned outputs. Three freshly composed
paragraphs are not a substitute. 2023 papers cannot establish the reliability of
every detector in 2026. For finance, keep fiscal period, units and split
adjustments with each quantitative claim; material not retrieved stays unverified.

## Verification

Run from the repository root with the configured Python environment:

```text
python -m unittest tests.test_primary_source -v
python -m unittest tests.test_skills tests.test_tools -v
```

The source tests read both genuine archives with network mocked out; check
pagination and provenance; reject tampering, path traversal and unknown URLs;
exercise 403/404/429/redirect/HTTP-200 challenge responses; assert failures remain
failures despite an archive; and verify explicit tool authorization and complete
SOP injection. HTTP mocks test error semantics, not evidence quality or live
publisher availability. A session run is separate validation of whether agents
actually use these capabilities.
