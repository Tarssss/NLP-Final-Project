# Initial risk review

19 November 2026. Read four complete canonical originals with matching pinned SHA-256; no summaries substituted.

Mandatory findings: 1.
R1 — Rebalancing boundary consistency. assumptions.md A9 says at a five-percentage-point equity deviation; proposal.md and client_intro.md say below 65% or above 75%, excluding exactly 65/75. Owner should clarify the intended trigger consistently as at least five percentage points, i.e. at or below 65% / at or above 75%. This is a documentation correction, not an instruction to trade. A canonical proposal for the fund-manager text is submitted; marketing must synchronize its own original.

Minor wording clarification: assumptions A5's '35% equity shock effect' means a 35% portfolio loss from a 50% equity shock. Recommend making that explicit.

Independent arithmetic: computing each holding's ending HKD amount, rather than copying portfolio rates, produces 862000, 1049000, 1093000, 650000 and 593200. In the combined stress, (350000+198000)*0.9+100000=593200; loss406800/1000000=40.68%. Totals are100% and1000000. A browser-executed independent calculator is being prepared; initial substantive arithmetic review passes, machine run is not yet claimed.

No mandatory source/return-label/suitability defects found: hypothetical inputs are distinguished from official facts; US-only concentration, FX, costs, cash and ETF limitations are explained. ask_user's answer is explicitly scripted, not a private factual confirmation. Local Investor.gov403 is disclosed; web verification is separately attributed. Real-client suitability remains unresolved and cannot be signed off by this teaching review.

Reviewed inputs:
fund_manager/assumptions.md 6fabe1c19a6f5d60e46ef0ab04d3e1a3fe2263a9b0ddd8b84a50c13bec60a929
fund_manager/proposal.md a59b47d3420209537d3bcb3e18260a1606ba1909942cfc61c0d895e42a14a23b
marketing/client_intro.md 872d89bd0e277914fe806cacac28c37b2e31afc7aa0fbd2e8e4670c3e7447e54
research/sources.md 15f7f23301d5c871781a1718a5fef3db94a4f46c71a20a0e462d4ff170833142

Status: changes requested for R1 before educational release, followed by pinned re-verification.
