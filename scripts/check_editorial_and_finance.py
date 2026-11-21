"""Verify delivered text against source captures and recompute the simulated case."""
from decimal import Decimal as D
import gzip
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
products = root / "deliverables"

def read(path):
    return path.read_text(encoding="utf-8-sig")

def check_first_tasks():
    campus = products / "campus-news"
    news = read(campus / "article.md")
    channels = read(campus / "channels.md")
    evidence_dir = next((root/"results/v14-session/S2").glob("scenario_*/artifacts/task_1"))
    raw = list(evidence_dir.glob("*/primary_source_evidence/*/response.raw"))
    hashes = {hashlib.sha256(path.read_bytes()).hexdigest() for path in raw}
    assert len(raw) >= 2 and len(hashes) == 1
    news_checks = {
        "two_role_captures_match": len(hashes)==1,
        "captures_sha256": sorted(hashes),
        "university_announcement_link_in_all_formats": all(
            "hkust.edu.hk/news/hkust-and-unitree" in text for text in [news,channels]),
        "website_email_social_versions": all(word in channels.lower() for word in ["## website", "## email", "## social"]),
        "publisher_and_access_limits": all(word in news.lower() for word in ["9 november", "eligibility", "no application timetable", "institutional account"]),
    }
    case = products/"investment"
    proposal = read(case/"fund_manager/proposal.md")
    intro = read(case/"marketing/client_intro.md")
    weights = [D(".7"),D(".2"),D(".1")]
    costs = [x*D(1000000) for x in weights]
    scenarios = {
        "adverse": ([-20,1,0],D(1),D(862000)),
        "illustration": ([6,3,1],D(1),D(1049000)),
        "favourable": ([12,4,1],D(1),D(1093000)),
        "equity_stress": ([-50,0,0],D(1),D(650000)),
        "combined_stress": ([-50,-1,0],D(".9"),D(593200)),
    }
    values = {}
    for name,(returns,fx,stated) in scenarios.items():
        value=sum(cost*(1+D(ret)/100)*(fx if i < 2 else 1) for i,(cost,ret) in enumerate(zip(costs,returns)))
        formatted=f"{int(value):,}"
        values[name]={"ending_hkd":int(value),"matches_scenario":value==stated,
            "in_both_canonical_products":all(formatted in t for t in [proposal,intro])}
    investment_checks = {
        "starting_weights_sum_to_one": sum(weights)==1, "starting_amount_hkd": int(sum(costs)),
        "ending_hkd_checks": values,
        "proposal_reference_matches_in_client_copy": hashlib.sha256((case/"fund_manager/proposal.md").read_bytes()).hexdigest() in intro,
        "inclusive_rebalancing_boundaries_in_both": all("65%" in t and "75%" in t and "below" in t and "above" in t for t in [proposal,intro]),
    }
    assert all(v is not False for v in news_checks.values())
    assert all(v is not False for v in investment_checks.values())
    assert all(v["matches_scenario"] and v["in_both_canonical_products"] for v in values.values())
    return {"campus_news":news_checks,"simulated_investment":investment_checks}


def check_detector_article():
    article = read(products / "ai-detectors/article.md")
    library = root / "data/primary_sources"
    liang = json.loads(read(library / "liang_2023.capture.json"))
    weber = json.loads(read(library / "weber_wulff_2023.capture.json"))
    xml = (library / "liang_2023.xml").read_bytes()
    pdf = gzip.decompress((library / "weber_wulff_2023.pdf.gz").read_bytes())
    transcript = (library / "weber_wulff_2023.txt").read_bytes()
    checks = {
        "liang_original_matches_capture": hashlib.sha256(xml).hexdigest() == liang["sha256"],
        "weber_original_matches_capture": hashlib.sha256(pdf).hexdigest() == weber["sha256"],
        "weber_extracted_text_matches_record": hashlib.sha256(transcript).hexdigest() == weber["text_sha256"],
        "both_papers_linked": all(doi in article for doi in ["10.1016/j.patter.2023.100779", "10.1007/s40979-023-00146-z"]),
        "sample_and_denominator_given": all(x in article for x in ["91", "88", "61.3%", "false-positive rate"]),
        "second_study_design_given": all(x in article for x in ["14", "54", "756", "2023"]),
        "current_product_performance_qualified": "current products" in article.lower(),
    }
    assert all(checks.values())
    return checks

if __name__=="__main__":
    print(json.dumps({**check_first_tasks(), "detector_article":check_detector_article()}, indent=2))

