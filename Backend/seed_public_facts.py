"""Public company facts, each tied to the page and the exact words it came from.

    .venv/Scripts/python seed_public_facts.py

Every quote below was read on the cited page (Wikipedia, retrieved by hand) before
being written here, which is what `extraction_validated=True` asserts. Idempotent:
a claim is matched on (company, block, text).
"""

from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import urlparse

from ai_core.db import engine
from sqlmodel import Session, select

from backend_M15_Company_Guider import service
from backend_M15_Company_Guider.models import (
    BlockKind, Claim, ClaimSource, Company, SourceType, Stance,
)
from backend_M15_Company_Guider.trust import ttl_days_for

TCS_URL = "https://en.wikipedia.org/wiki/Tata_Consultancy_Services"
INF_URL = "https://en.wikipedia.org/wiki/Infosys"
AMZ_URL = "https://en.wikipedia.org/wiki/Amazon_(company)"
CAT_URL = "https://en.wikipedia.org/wiki/Caterpillar_Inc."
EY_URL = "https://en.wikipedia.org/wiki/Ernst_%26_Young"
ACC_URL = "https://en.wikipedia.org/wiki/Accenture"
NV_URL = "https://en.wikipedia.org/wiki/Nvidia"
HV_URL = "https://hyperverge.co/"
HV_ABOUT = "https://hyperverge.co/about-us/"
FID_URL = "https://en.wikipedia.org/wiki/Fidelity_Investments"
NA_URL = "https://en.wikipedia.org/wiki/NetApp"
AX_URL = "https://en.wikipedia.org/wiki/American_Express"
CY_URL = "https://www.cynlr.com/"
SK_URL = "https://www.skylarkdrones.com/"
OFFICIAL = "official"  # sixth tuple item: the company's own page, so "company says"

# (company, block, claim text, url, verbatim excerpt)
FACTS = [
    ("Tata Consultancy Services", BlockKind.locations,
     "Headquartered in Mumbai and part of the Tata Group.", TCS_URL,
     "Headquartered in Mumbai, it is a part of the Tata Group"),
    ("Tata Consultancy Services", BlockKind.growth,
     "Founded in 1968 by Tata Sons Limited.", TCS_URL,
     "was established in 1968 by Tata Sons Limited"),
    ("Tata Consultancy Services", BlockKind.growth,
     "Reported a global headcount of 584,519 employees as of March 2026.", TCS_URL,
     "The company reported a global headcount of 584,519 employees across 56 countries, as of March 2026."),
    ("Tata Consultancy Services", BlockKind.products,
     "Products include TCS BaNCS, TCS Cognix, TCS Quartz, TCS HOBS, TCS MasterCraft and TCS OmniStore.", TCS_URL,
     "Its notable products included TCS BaNCS, TCS Cognix, TCS Quartz, TCS HOBS, TCS MasterCraft, and TCS OmniStore."),
    ("Tata Consultancy Services", BlockKind.products,
     "TCS iON runs a learning and assessment platform for competitive exams and recruitment tests.", TCS_URL,
     "Its business unit TCS iON includes a learning and assessment platform for competitive exams and recruitment tests."),
    ("Tata Consultancy Services", BlockKind.recent_work,
     "Partnered with Anthropic to train 50,000 TCS employees on Claude AI models.", TCS_URL,
     "TCS partnered with Anthropic to train 50,000 TCS employees on Anthropic's Claude AI models"),
    ("Infosys", BlockKind.locations,
     "Headquartered in Bengaluru.", INF_URL,
     "the company is headquartered in Bengaluru"),
    ("Infosys", BlockKind.locations,
     "Freshers train at the Infosys Global Education Centre in Mysore, a 337-acre campus.", INF_URL,
     "the Infosys Global Education Centre, located on a 136-hectare (337-acre)"),
    ("Infosys", BlockKind.growth,
     "Incorporated in Pune on 2 July 1981 as Infosys Consultants Private Limited.", INF_URL,
     "incorporated as Infosys Consultants Private Limited in Pune on 2 July 1981"),
    ("Infosys", BlockKind.growth,
     "Employed 328,594 people as of March 2026.", INF_URL,
     "328,594 (March 2026)"),
    ("Infosys", BlockKind.products,
     "Offers Finacle (digital banking software), Topaz (generative AI) and Cobalt (cloud).", INF_URL,
     "digital banking software Finacle ... generative AI with Topaz ... cloud with Cobalt"),
    ("Infosys", BlockKind.recent_work,
     "Won a 15-year, £1.2 billion contract from the NHS Business Services Authority (announced October 2025).", INF_URL,
     "secured a 15-year contract worth £1.2 billion ($1.59 billion)"),
    ("Tata Consultancy Services", BlockKind.recent_work,
     "Selected (with Neurotechnology) by UIDAI in May 2021 to provide biometric technology for the Aadhaar digital ID programme.", TCS_URL,
     "to provide biometric technology for the Aadhaar digital ID programme."),
    ("Tata Consultancy Services", BlockKind.recent_work,
     "Set up HyperVault in October 2025, a subsidiary building a 1 GW AI data centre in India, with planned spend of up to $7 billion over 5 to 7 years.", TCS_URL,
     "set up... for a 1 GW data centre in India."),
    ("Tata Consultancy Services", BlockKind.recent_work,
     "TPG agreed in November 2025 to invest $1 billion in HyperVault for a 49% stake; TCS keeps 51%.", TCS_URL,
     "agreed to invest $1 billion in HyperVault for a 49% stake."),
    ("Infosys", BlockKind.recent_work,
     "Built the Income Tax portal launched in 2021, which later had multiple glitches.", INF_URL,
     "the newly launched Income Tax portal, developed by Infosys"),
    ("Infosys", BlockKind.recent_work,
     "Is building generative-AI offerings under the Topaz brand.", INF_URL,
     "generative AI with Topaz"),
    ("Amazon", BlockKind.locations,
     "Headquartered in Seattle, Washington, and Arlington County, Virginia.", AMZ_URL,
     "Seattle, Washington, and Arlington County, Virginia"),
    ("Amazon", BlockKind.growth,
     "Employed about 1,576,000 people in 2025.", AMZ_URL, "1,576,000 (2025)"),
    ("Amazon", BlockKind.recent_work,
     "Announced its first shopping chatbot, Rufus, in February 2024.", AMZ_URL,
     "In February 2024, Amazon announced its first chatbot"),
    ("Amazon", BlockKind.recent_work,
     "Invested a further $5 billion in Anthropic in April 2026.", AMZ_URL,
     "In April 2026, Amazon invested $5B."),
    ("Amazon", BlockKind.recent_work,
     "Launched prescription vending machines at One Medical clinics in Los Angeles (October 2025).", AMZ_URL,
     "Amazon launched prescription vending machines at One Medical clinics in Los Angeles."),
    ("Amazon", BlockKind.recent_work,
     "Launched Amazon Supply Chain Services in May 2026.", AMZ_URL,
     "Amazon launched Amazon Supply Chain Services in May 2026."),
    ("Caterpillar", BlockKind.locations,
     "Headquartered in Irving, Texas, since 2022.", CAT_URL,
     "Its headquarters are located in Irving, Texas"),
    ("Caterpillar", BlockKind.growth,
     "Employed about 118,000 people in 2025.", CAT_URL, "118,000 (2025)"),
    ("Caterpillar", BlockKind.recent_work,
     "Acquired mining-software company RPMGlobal Holdings in a deal valued at $728 million (2025).", CAT_URL,
     "Deal was valued at $728 million."),
    ("Caterpillar", BlockKind.recent_work,
     "Showed an Extended Range Electrified Machine (EREM) hybrid retrofit of the Cat 972 wheel loader at CES 2025.", CAT_URL,
     "Extended Range Electrified Machine (EREM) hybrid retrofit at CES 2025"),
    ("EY", BlockKind.locations,
     "Global body headquartered in London, England; the network spans more than 700 offices in over 150 countries and territories.", EY_URL,
     "employs approximately 406,000 people across more than 700 offices in over 150 countries and territories"),
    ("EY", BlockKind.growth,
     "Employs approximately 406,000 people worldwide.", EY_URL,
     "employs approximately 406,000 people across more than 700 offices"),
    ("EY", BlockKind.recent_work,
     "Cancelled Project Everest, the planned split of its audit and advisory businesses, in April 2023.", EY_URL,
     "The firm cancelled Project Everest as the US portion of the firm withdrew its support for the split in April 2023."),
    ("EY", BlockKind.recent_work,
     "Brought its entire Strategy and Transactions practice under the EY-Parthenon brand (March 2025).", EY_URL,
     "EY brought its entire Strategy and Transactions practice under the EY-Parthenon brand."),
    ("EY", BlockKind.recent_work,
     "Launched EY Studio+ in June 2025, combining design, marketing, sales and customer-experience technology services.", EY_URL,
     "design, marketing, sales and customer-experience technology services"),
    ("Accenture", BlockKind.locations,
     "Headquartered in Dublin, Ireland.", ACC_URL, "headquartered in Dublin, Ireland."),
    ("Accenture", BlockKind.growth,
     "Founded in 1989 as Andersen Consulting, the name it used until 2000.", ACC_URL,
     "Andersen Consulting (1989–2000)"),
    ("Accenture", BlockKind.growth,
     "Reported approximately 814,000 employees in 2026.", ACC_URL,
     "reported having approximately 814,000 employees"),
    ("Accenture", BlockKind.products,
     "Services include management consulting, IT consulting, systems integration, cloud, business process outsourcing and cybersecurity.", ACC_URL,
     "Management consulting ... Information technology consulting ... Systems integration ... Cloud computing ... Business process outsourcing ... Cybersecurity"),
    ("Accenture", BlockKind.recent_work,
     "Announced in January 2026 that it is acquiring Faculty, a UK artificial-intelligence firm.", ACC_URL,
     "the company announced the acquisition of"),
    ("Accenture", BlockKind.recent_work,
     "Agreed in March 2026 to acquire Ookla, a Seattle-based network intelligence company.", ACC_URL,
     "Accenture agreed to acquire Ookla"),
    ("NVIDIA", BlockKind.locations,
     "Headquartered in Santa Clara, California.", NV_URL, "headquartered in Santa Clara, California"),
    ("NVIDIA", BlockKind.growth,
     "Founded in 1993 by Jensen Huang, Chris Malachowsky and Curtis Priem.", NV_URL,
     "Founded in 1993 by Jensen Huang, Chris Malachowsky, and Curtis Priem"),
    ("NVIDIA", BlockKind.growth,
     "Had 42,000 employees in fiscal 2026.", NV_URL, "42,000 (FY26)"),
    ("NVIDIA", BlockKind.products,
     "Makes GPUs and CUDA, the software platform that lets GPUs run massively parallel programs.", NV_URL,
     "develops graphics processing units (GPUs) ... a software platform and API that enabled GPUs to run massively parallel programs"),
    ("NVIDIA", BlockKind.recent_work,
     "Announced in September 2025 that it would invest $5 billion in Intel.", NV_URL,
     "Nvidia announced it would invest $5 billion in Intel"),
    ("NVIDIA", BlockKind.recent_work,
     "Announced the Nemotron 3 family of models in December 2025.", NV_URL,
     "announced the Nemotron 3 family of models"),
    ("NVIDIA", BlockKind.recent_work,
     "Agreed to acquire Hugging Face for $12.9 billion on August 26, 2026.", NV_URL,
     "agreed to acquire Hugging Face for $12.9 billion on August 26, 2026"),
    ("HyperVerge", BlockKind.products,
     "Sells an AI-powered eKYC and customer onboarding platform: identity verification, face authentication and deepfake detection.", HV_URL,
     "AI-Powered eKYC & Customer Onboarding Platform", OFFICIAL),
    ("HyperVerge", BlockKind.products,
     "Its DeepfakeSafe product is ISO 30107-3 Level 2 certified.", HV_URL,
     "ISO 30107-3 Level 2 certified", OFFICIAL),
    ("HyperVerge", BlockKind.growth,
     "Says it has processed more than 2 billion identity verifications.", HV_URL,
     "2B + ... identity verifications processed", OFFICIAL),
    ("HyperVerge", BlockKind.growth,
     "Says it powers 500+ enterprises.", HV_URL, "Powering 500+ Enterprises", OFFICIAL),
    ("HyperVerge", BlockKind.growth,
     "Began as the Computer Vision Group at IIT Madras.", HV_ABOUT,
     "Originated as the Computer Vision Group in IIT Madras", OFFICIAL),
    ("Fidelity", BlockKind.locations,
     "Headquartered at 245 Summer Street in Boston, Massachusetts.", FID_URL,
     "Headquarters at 245 Summer Street in Boston"),
    ("Fidelity", BlockKind.growth,
     "Employed about 80,000 people in 2025.", FID_URL, "80,000 (2025)"),
    ("Fidelity", BlockKind.growth,
     "Traces back to the Fidelity Fund, incorporated in Massachusetts on May 1, 1930.", FID_URL,
     "The Fidelity Fund incorporated in Massachusetts on May 1, 1930, with Edward C. Johnson II serving as president."),
    ("Fidelity", BlockKind.products,
     "Runs a brokerage, manages mutual funds and ETFs, and offers wealth management.", FID_URL,
     "Fidelity operates a brokerage firm; manages mutual funds and exchange-traded funds; offers wealth management"),
    ("Fidelity", BlockKind.recent_work,
     "Has its own stablecoin, the Fidelity Digital Dollar (FIDD), on the Ethereum network.", FID_URL,
     "has its own stablecoin, the Fidelity Digital Dollar (FIDD) on the Ethereum network"),
    ("NetApp", BlockKind.locations,
     "Based in San Jose, California.", NA_URL, "The company is based in San Jose, California"),
    ("NetApp", BlockKind.growth,
     "Founded in 1992 by David Hitz, James Lau and Michael Malcolm.", NA_URL,
     "NetApp was founded in 1992 by David Hitz, James Lau, and Michael Malcolm"),
    ("NetApp", BlockKind.growth,
     "Employed about 11,700 people in 2025.", NA_URL, "11,700 (2025)"),
    ("NetApp", BlockKind.products,
     "Provides unified data storage, integrated data services and cloud operations (CloudOps) solutions.", NA_URL,
     "provides unified data storage, integrated data services, and cloud operations (CloudOps) solutions"),
    ("NetApp", BlockKind.recent_work,
     "Named Global Company of the Year in the hybrid cloud storage management industry by Frost & Sullivan (2024).", NA_URL,
     "Global Company of the Year in the hybrid cloud storage management industry"),
    ("American Express", BlockKind.locations,
     "Headquartered at 200 Vesey Street (American Express Tower) in Lower Manhattan, New York City.", AX_URL,
     "headquartered at 200 Vesey Street, also known as American Express Tower"),
    ("American Express", BlockKind.growth,
     "Founded in 1850 as a freight forwarding company.", AX_URL, "Founded in 1850 as a freight forwarding company"),
    ("American Express", BlockKind.growth,
     "Employed about 76,800 people in 2025.", AX_URL, "76,800 (2025)"),
    ("American Express", BlockKind.products,
     "Specialises in payment cards, including travel and dining cards.", AX_URL,
     "specializes in payment cards ... offers various types of cards including travel and dining cards"),
    ("American Express", BlockKind.recent_work,
     "Acquired Tock, a restaurant reservation platform, in June 2024.", AX_URL,
     "Tock, a restaurant reservation platform"),
    ("American Express", BlockKind.recent_work,
     "Became an official partner of F1 Academy, a female-only racing series, in May 2024.", AX_URL,
     "became an official partner for F1 Academy"),
    ("American Express", BlockKind.recent_work,
     "Announced new cardholder benefits including statement credits in September 2025, alongside a higher Platinum card fee.", AX_URL,
     "new benefits for cardholders including statement credits"),
    ("CynLr", BlockKind.products,
     "Builds a robot vision stack, CLX1, that it says sees any object in any environment with no training.", CY_URL,
     "instinctively sees any object in any environment, with NO training.", OFFICIAL),
    ("CynLr", BlockKind.products,
     "CyRo is a dual-arm, vision-guided robotic system designed to handle unknown objects.", CY_URL,
     "CyRo is a dual-arm, vision-guided robotic system designed to handle unknown objects.", OFFICIAL),
    ("CynLr", BlockKind.products,
     "CyNoid is a mobile robotic system with three 7-axis arms.", CY_URL,
     "CyNoid (7-DOF) is a mobile robotic system with three 7-axis arms.", OFFICIAL),
    ("CynLr", BlockKind.growth,
     "Lists $15M in funding and 250+ partners and vendors.", CY_URL,
     "$15M Funding ... 250+ Partners / Vendors", OFFICIAL),
    ("CynLr", BlockKind.locations,
     "Has a 14,000 sq ft R&D facility.", CY_URL, "14000 sq.ft. State of the Art R&D Facility", OFFICIAL),
    ("Skylark Drones", BlockKind.products,
     "Spectra is an integrated cloud solution that lets teams access and understand drone data.", SK_URL,
     "An integrated solution that enables teams to access and understand drone data.", OFFICIAL),
    ("Skylark Drones", BlockKind.products,
     "Aims to move the drone industry from compliance to fleet management to worksite intelligence.", SK_URL,
     "Skylark Drones is transforming the drone ecosystem from compliance to fleet management to worksite intelligence.", OFFICIAL),
    ("Skylark Drones", BlockKind.growth,
     "Says it has flown 20,000+ autonomous flights and processed 1M+ images.", SK_URL,
     "20,000+ autonomous flights. 1M+ images processed.", OFFICIAL),
    ("Skylark Drones", BlockKind.locations,
     "India office in HSR Layout, Bengaluru.", SK_URL,
     "UrbanVault, 147, 17th Cross Road, Sector 6, HSR Layout, Bengaluru, Karnataka 560102.", OFFICIAL),
]

# Card headline + topic tag for the "What they're working on" cards. Keyed by claim text.
CARDS = {
    "Partnered with Anthropic to train 50,000 TCS employees on Claude AI models.":
        ("TCS teams up with Anthropic to train 50,000 staff on Claude", "AI"),
    "Selected (with Neurotechnology) by UIDAI in May 2021 to provide biometric technology for the Aadhaar digital ID programme.":
        ("TCS powers biometrics behind India's Aadhaar ID", "Government"),
    "Set up HyperVault in October 2025, a subsidiary building a 1 GW AI data centre in India, with planned spend of up to $7 billion over 5 to 7 years.":
        ("TCS bets up to $7B on a 1 GW AI data centre in India", "Infrastructure"),
    "TPG agreed in November 2025 to invest $1 billion in HyperVault for a 49% stake; TCS keeps 51%.":
        ("TPG puts $1B into TCS's HyperVault for a 49% stake", "Investment"),
    "Won a 15-year, £1.2 billion contract from the NHS Business Services Authority (announced October 2025).":
        ("Infosys wins £1.2B, 15-year NHS payroll contract", "Contract"),
    "Built the Income Tax portal launched in 2021, which later had multiple glitches.":
        ("Infosys built India's Income Tax portal, launched 2021", "Government"),
    "Is building generative-AI offerings under the Topaz brand.":
        ("Infosys pushes generative AI under its Topaz brand", "AI"),
    "Announced its first shopping chatbot, Rufus, in February 2024.":
        ("Amazon unveils Rufus, its first AI shopping chatbot", "AI"),
    "Invested a further $5 billion in Anthropic in April 2026.":
        ("Amazon pours another $5B into Anthropic", "Investment"),
    "Launched prescription vending machines at One Medical clinics in Los Angeles (October 2025).":
        ("Amazon rolls out prescription vending machines in LA", "Healthcare"),
    "Launched Amazon Supply Chain Services in May 2026.":
        ("Amazon opens its supply chain to other businesses", "Logistics"),
    "Acquired mining-software company RPMGlobal Holdings in a deal valued at $728 million (2025).":
        ("Caterpillar buys mining-software firm RPMGlobal for $728M", "Acquisition"),
    "Showed an Extended Range Electrified Machine (EREM) hybrid retrofit of the Cat 972 wheel loader at CES 2025.":
        ("Caterpillar shows a hybrid retrofit wheel loader at CES", "Electrification"),
    "Cancelled Project Everest, the planned split of its audit and advisory businesses, in April 2023.":
        ("EY calls off its audit-advisory split, Project Everest", "Strategy"),
    "Brought its entire Strategy and Transactions practice under the EY-Parthenon brand (March 2025).":
        ("EY folds Strategy and Transactions under EY-Parthenon", "Restructuring"),
    "Launched EY Studio+ in June 2025, combining design, marketing, sales and customer-experience technology services.":
        ("EY launches Studio+ for design and customer-experience tech", "Launch"),
    "Announced in January 2026 that it is acquiring Faculty, a UK artificial-intelligence firm.":
        ("Accenture to buy UK AI firm Faculty", "Acquisition"),
    "Agreed in March 2026 to acquire Ookla, a Seattle-based network intelligence company.":
        ("Accenture agrees to acquire network-intelligence firm Ookla", "Acquisition"),
    "Announced in September 2025 that it would invest $5 billion in Intel.":
        ("NVIDIA invests $5B in Intel", "Investment"),
    "Announced the Nemotron 3 family of models in December 2025.":
        ("NVIDIA announces its Nemotron 3 model family", "AI"),
    "Agreed to acquire Hugging Face for $12.9 billion on August 26, 2026.":
        ("NVIDIA to acquire Hugging Face for $12.9B", "Acquisition"),
    "Has its own stablecoin, the Fidelity Digital Dollar (FIDD), on the Ethereum network.":
        ("Fidelity has its own stablecoin, the Digital Dollar", "Fintech"),
    "Named Global Company of the Year in the hybrid cloud storage management industry by Frost & Sullivan (2024).":
        ("NetApp named hybrid cloud storage Company of the Year", "Recognition"),
    "Acquired Tock, a restaurant reservation platform, in June 2024.":
        ("American Express buys restaurant booking platform Tock", "Acquisition"),
    "Became an official partner of F1 Academy, a female-only racing series, in May 2024.":
        ("American Express partners with F1 Academy", "Partnership"),
    "Announced new cardholder benefits including statement credits in September 2025, alongside a higher Platinum card fee.":
        ("Amex adds cardholder credits with a higher Platinum fee", "Product"),
}


def main() -> None:
    now = datetime.now(UTC)
    with Session(engine) as s:
        if not s.exec(select(Company).where(Company.canonical_name == "American Express")).first():
            s.add(Company(canonical_name="American Express", aliases=["Amex", "AmEx", "American Express Company"],
                          sector="Financial services", size_band="large", hq="New York"))
            s.commit()
            print("added company: American Express")
        touched = set()
        for name, block, text, url, excerpt, *flags in FACTS:
            official = OFFICIAL in flags
            company = s.exec(select(Company).where(Company.canonical_name == name)).first()
            if company is None:
                print(f"skip: {name} not in database")
                continue
            exists = s.exec(select(Claim).where(
                Claim.company_id == company.id, Claim.block == block, Claim.text == text)).first()
            if exists:
                exists.ttl_days = max(exists.ttl_days or 0, 90)
                s.add(exists)
                if text in CARDS and not exists.structured:
                    exists.structured = dict(zip(("headline", "tag"), CARDS[text]))
                    s.add(exists)
                continue
            claim = Claim(
                company_id=company.id, block=block, text=text,
                stance=Stance.company_stated if official else Stance.fact,
                first_seen_at=now, last_confirmed_at=now,
                # Wikipedia facts are not breaking news: 'recent work' keeps for a quarter, not a fortnight.
                ttl_days=max(ttl_days_for(block) or 90, 90),
                structured=dict(zip(("headline", "tag"), CARDS[text])) if text in CARDS else None,
            )
            s.add(claim)
            s.add(ClaimSource(
                claim_id=claim.id,
                source_type=SourceType.official if official else SourceType.web, url=url,
                retrieved_at=now, excerpt=excerpt, extraction_validated=True,
                origin_key=f"host:{urlparse(url).hostname}",
            ))
            touched.add(company.id)
        s.commit()
        for cid in touched:
            service.reverify_company(s, cid)
            page = service.get_company_page(s, cid)
            shown = {k: len(b.claims) for k, b in page.fact_blocks.items() if b.claims}
            print(page.company.canonical_name if hasattr(page, "company") else cid, shown)


if __name__ == "__main__":
    main()
