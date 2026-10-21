"""
Product / industry visual hint for AI scene images.

Readers should recognise what a company makes from the picture alone (a smart-ring company gets a
smart ring, a refiner gets a refinery), without the image ever naming or depicting the company.

get_product_hint(headline, article_text, company_name) -> {"phrase", "source", "sector", "confidence"}
  1. keyword map over the headline and company name ("high" confidence);
  2. else the article body, visible text only (CSS / scripts stripped), and only with strong evidence:
     >= 3 keyword hits of one sector ("medium"; sectors whose words appear in every IPO story need the headline);
  3. else ONE cheap Gemini text call (gemini-2.5-flash, <= 60 output tokens), only while the monthly text
     budget guard allows it, and only kept when the phrase itself names a known sector ("medium");
  4. otherwise phrase=None (relevance gate): the scene engine uses a neutral finance / IPO scene instead
     of guessing a product.

Root cause of the 1-2 Oct 2026 "car factory on every post" bug: the body scan read the article's inline
<style> block as text, and CSS such as "height: auto" / "overflow-x: auto" matched the automobile keyword
"auto" (and ".container" matched ports). Fixed by stripping CSS / scripts and by the relevance gate.

Hard rule, enforced by sanitize(): a phrase never contains the company name, a ticker, a brand or
trademark, a product model name or a real person. Such words are stripped, and a phrase that still
carries any of them (or any capitalised name, digit-bearing model code or all-caps ticker) is rejected.

PRODUCT_HINT_LLM=off disables step 2.
"""
from __future__ import annotations

import os
import re
from config import MODELS
from typing import Callable, Dict, Iterable, List, Optional, Tuple

HINT_MODEL = MODELS.get("fact_check", "gemini-3.5-flash-lite")
HINT_MAX_TOKENS = 60
HINT_EST_COST = 0.0005          # generous estimate for one short call, used for the budget check
BODY_CHARS = 4000
BODY_MIN_HITS = 3               # body evidence: at least this many keyword hits of one sector in visible text
# Sectors whose words turn up in almost every IPO article body (ASBA banks, loan repayment from proceeds,
# "power" to raise funds...). They only count when the headline names them.
HEADLINE_ONLY = {"bank", "nbfc", "amc_broking", "insurance", "fintech_payments", "ai_tech", "power", "travel",
                 "construction_epc", "agri", "entertainment", "ports_shipping", "data_centre", "it_services"}

# (sector, keyword patterns, generic visual phrase). Order matters: specific before general.
# Keywords may include brand names (input only); phrases never do.
PRODUCT_MAP: List[Tuple[str, List[str], str]] = [
    ("space_aerospace", [r"space ?(?:craft|flight|tech|sector|company|launch(?:es)?|tourism)", r"rockets?",
                         r"launch vehicles?", r"satellites?", r"orbital", r"blue origin", r"spacex",
                         r"skyroot", r"agnikul", r"aerospace"],
     "a reusable rocket lifting off from a coastal launch pad at dawn, bright exhaust plume"),
    ("drones", [r"drones?", r"\buavs?\b", r"unmanned aerial"],
     "a quadcopter drone hovering over green farmland at sunrise"),
    ("quick_commerce", [r"quick[- ]commerce", r"q-?commerce", r"10[- ]minute deliver\w*", r"dark stores?",
                        r"instant deliver\w*", r"blinkit", r"zepto", r"instamart"],
     "a delivery rider on a scooter leaving a brightly lit dark store with grocery bags"),
    ("crypto_prediction", [r"crypto\w*", r"bitcoin", r"blockchain", r"prediction markets?", r"event contracts?",
                           r"kalshi", r"polymarket", r"digital assets?"],
     "an abstract glowing network of digital coin symbols and price nodes on a dark trading screen"),
    ("smart_ring", [r"smart ?rings?", r"oura", r"health[- ]tracking ring", r"wearable ring"],
     "a sleek titanium smart ring on a finger with a soft health-tracking glow"),
    ("smartwatch", [r"smart ?watch(es)?", r"fitness band", r"fitness tracker", r"wearables?"],
     "a smartwatch with a blank glowing screen on a runner's wrist"),
    ("smartphone", [r"smartphones?", r"mobile handsets?", r"phone maker", r"handset"],
     "a new smartphone with a blank screen on a clean display table"),
    ("semiconductor", [r"semiconductors?", r"chip ?makers?", r"\bchips?\b", r"wafer", r"\bosat\b", r"fab\b"],
     "a silicon wafer under clean-room lights with technicians in white suits"),
    ("electronics_mfg", [r"electronics manufactur\w*", r"\bems\b", r"pcb", r"circuit boards?", r"\belectronics\b"],
     "a circuit-board assembly line with robotic pick-and-place arms"),
    ("soft_drinks", [r"soft[- ]drinks?", r"carbonated", r"\bcola\b", r"coca[- ]cola", r"pepsi\w*", r"bottler",
                     r"aerated drinks?", r"beverages?"],
     "chilled soft-drink bottles lined up on a store shelf"),
    ("alcobev", [r"brewer(y|ies)?", r"\bbeer\b", r"distiller(y|ies)", r"whisk(e)?y", r"spirits maker", r"liquor",
                 r"alcobev"],
     "rows of amber glass bottles on a bottling line"),
    ("dairy", [r"dairy", r"\bmilk\b", r"ghee", r"paneer", r"ice ?cream"],
     "fresh milk being poured into steel cans at a dairy collection centre"),
    ("packaged_food", [r"packaged food", r"snacks?", r"biscuits?", r"namkeen", r"noodles", r"confectioner\w*"],
     "unbranded snack packets moving along a food packaging line"),
    ("qsr", [r"\bqsr\b", r"quick[- ]service restaurants?", r"restaurants?", r"burgers?", r"pizza", r"cafe chain",
             r"coffee chain", r"food delivery"],
     "freshly made burgers and fries on a counter in a busy quick-service restaurant"),
    ("tea_coffee", [r"\btea\b", r"coffee", r"plantation"],
     "green tea plantation terraces with pickers' baskets in morning mist"),
    ("sugar_ethanol", [r"sugar", r"ethanol", r"distillery"],
     "sugarcane piled at a sugar mill with steam rising"),
    ("agri_inputs", [r"fertili[sz]ers?", r"agrochem\w*", r"pesticides?", r"crop protection", r"seeds? compan\w*"],
     "a farmer's hands holding fertiliser granules over a green field"),
    ("fmcg", [r"\bfmcg\b", r"personal care", r"home care", r"detergents?", r"soaps?", r"shampoo", r"toothpaste",
              r"consumer staples"],
     "neat rows of unbranded shampoo, soap and detergent packs on a supermarket shelf"),
    ("cosmetics", [r"cosmetics?", r"beauty", r"skincare", r"make-?up"],
     "unbranded skincare bottles and make-up on a marble counter"),
    ("jewellery", [r"jewell?(e)?ry", r"jewellers?", r"diamonds?", r"gold ornaments?", r"bullion"],
     "gold necklaces and diamond rings in a softly lit showroom case"),
    ("footwear", [r"footwear", r"shoes?", r"sneakers?"],
     "rows of new sneakers on a lit store wall"),
    ("apparel", [r"apparel", r"garments?", r"fashion", r"clothing", r"ethnic wear", r"innerwear"],
     "folded shirts and garments on a boutique display table"),
    ("textiles", [r"textiles?", r"spinning", r"\byarn\b", r"fabrics?", r"looms?", r"cotton"],
     "colourful yarn spools running on looms in a textile mill"),
    ("refinery", [r"refiner(y|ies)", r"refining", r"crude oil", r"\boil (?:&|and) gas\b", r"petrochemicals?",
                  r"\bomc\b", r"oil marketing"],
     "an oil refinery with flare stacks and pipelines at dusk"),
    ("oil_gas_upstream", [r"oil exploration", r"upstream", r"offshore rig", r"natural gas", r"\blng\b", r"city gas",
                          r"\bcgd\b"],
     "an offshore drilling rig on a calm sea at sunrise"),
    ("coal_mining", [r"\bcoal\b", r"mining", r"\bmines?\b", r"\bore\b", r"minerals?"],
     "a large open-pit mine with haul trucks on terraced benches"),
    ("steel", [r"\bsteel\b", r"blast furnace", r"iron ore", r"\bmetals?\b", r"alloys?"],
     "molten steel pouring from a ladle in a steel plant with orange sparks"),
    ("aluminium_copper", [r"alumin(i)?um", r"copper", r"zinc", r"non-ferrous"],
     "stacked aluminium ingots gleaming in a smelter warehouse"),
    ("cement", [r"cement", r"clinker", r"ready-?mix"],
     "a cement plant with a tall kiln tower and stacks of bagged cement being loaded onto trucks"),
    ("paints", [r"paints?", r"coatings?"],
     "open paint cans in vivid colours with a roller on a freshly painted wall"),
    ("chemicals", [r"specialty chemicals?", r"chemicals?", r"\bapi\b", r"intermediates", r"pigments?", r"dyes?"],
     "a chemical plant with steel reactors, pipes and tanks under industrial lights"),
    ("pharma", [r"pharma\w*", r"drugs?", r"medicines?", r"formulations?", r"generics?", r"\busfda\b", r"tablets?"],
     "medicine blister packs moving through a pharmaceutical lab line"),
    ("hospital", [r"hospitals?", r"healthcare services", r"multi-?speciality", r"clinics?", r"\bicu\b"],
     "a modern hospital ward with clean beds and medical monitors"),
    ("diagnostics", [r"diagnostics?", r"pathology", r"path labs?", r"lab tests?", r"imaging centres?"],
     "blood sample tubes in a rack beside a diagnostic analyser"),
    ("medical_devices", [r"medical devices?", r"stents?", r"implants?", r"syringes?", r"surgical"],
     "sterile surgical instruments laid out on a blue tray"),
    ("ev", [r"electric vehicles?", r"\bevs?\b", r"e-?scooters?", r"electric scooters?", r"electric two-?wheelers?",
            r"electric cars?", r"charging stations?"],
     "an electric car charging at a modern charging bay"),
    ("battery", [r"batter(y|ies)", r"lithium", r"cells? manufactur\w*", r"energy storage"],
     "lithium battery cells stacked on a clean factory line"),
    ("auto_parts", [r"auto (?:parts|components?|ancillar\w*)", r"components maker", r"forgings?", r"castings?",
                    r"brakes?", r"gears?", r"pistons?", r"bearings?", r"tyres?", r"tires?"],
     "precision-machined auto parts and gears on a factory workbench"),
    ("two_wheelers", [r"two-?wheelers?", r"motorcycles?", r"scooters?", r"bikes?"],
     "rows of new motorcycles in a dealership showroom"),
    ("tractors", [r"tractors?", r"farm equipment", r"farm machinery"],
     "a red tractor ploughing a green field at sunrise"),
    ("commercial_vehicles", [r"commercial vehicles?", r"\btrucks?\b", r"\bbuses\b", r"\bcv\b"],
     "a line of new trucks parked at a plant yard"),
    ("automobile", [r"automobiles?", r"automakers?", r"car ?makers?", r"passenger vehicles?", r"\bcars?\b", r"\bsuvs?\b",
                    r"auto (?:sector|stocks?|makers?|industry|companies|majors|maker|company|dealers?)"],
     "new cars rolling off a bright assembly line"),
    ("solar", [r"solar", r"photovoltaic", r"\bpv modules?\b", r"solar cells?", r"rooftop solar"],
     "solar panels on a rooftop under bright sun"),
    ("wind", [r"wind (?:energy|turbines?|power|farms?)"],
     "wind turbines on a green ridge under clouds"),
    ("green_hydrogen", [r"green hydrogen", r"electroly[sz]ers?"],
     "hydrogen storage tanks beside an electrolyser plant"),
    ("power", [r"power generation", r"thermal power", r"power plants?", r"utilit(y|ies)", r"transmission lines?",
               r"power transmission", r"\bdiscoms?\b", r"electricity"],
     "high-voltage transmission towers across fields at sunrise"),
    ("cables_wires", [r"cables?", r"\bwires?\b", r"conductors?"],
     "large drums of coiled electrical cable in a factory"),
    ("industrial_gases", [r"industrial gas(?:es)?", r"air products", r"oxygen", r"nitrogen", r"argon", r"air separation",
                          r"medical gas(?:es)?", r"speciality gas(?:es)?", r"specialty gas(?:es)?", r"gas cylinders?"],
     "rows of steel industrial gas cylinders beside a tall air separation plant"),
    ("consumer_durables", [r"air ?conditioners?", r"\bacs?\b", r"refrigerators?", r"washing machines?", r"appliances?",
                           r"consumer durables?", r"televisions?", r"\bfans?\b"],
     "modern home appliances in a bright showroom"),
    ("real_estate", [r"real estate", r"realty", r"housing projects?", r"residential projects?", r"apartments?",
                     r"(?:real estate|property) developers?", r"homes? (?:ipo|limited|ltd)", r"home builders?",
                     r"housing (?:ipo|limited|ltd|developers?)"],
     "a hand holding new house keys in front of a modern residential apartment building"),
    ("construction_epc", [r"\bepc\b", r"infrastructure", r"\binfra\b", r"construction", r"highways?", r"bridges?",
                          r"metro rail", r"roads?"],
     "a highway flyover under construction with cranes"),
    ("railways", [r"railways?", r"rail wagons?", r"coaches", r"locomotives?", r"\bwagons?\b"],
     "a new train coach on factory rails"),
    ("shipbuilding", [r"shipbuild\w*", r"shipyards?", r"warships?", r"\bships?\b"],
     "a large ship hull under construction in a dry dock"),
    ("defence", [r"defen[cs]e (?:sector|stocks?|psus?|orders?|contracts?|equipment|electronics|manufactur\w*|"
                 r"compan(?:y|ies)|firms?|makers?|exports?|production)", r"aerospace", r"missiles?", r"drones?",
                 r"\buav\b", r"radars?", r"ammunition"],
     "a military transport aircraft on a runway beside an aerospace hangar"),
    ("aviation", [r"airlines?", r"aviation", r"airports?", r"aircraft"],
     "a passenger jet taking off at sunset"),
    ("logistics", [r"logistics", r"freight", r"warehous\w*", r"courier", r"supply chain", r"express delivery",
                   r"cold chain"],
     "a busy warehouse with forklifts and parcels on conveyor belts"),
    ("ports_shipping", [r"\bports?\b", r"shipping", r"containers?", r"(?:container|cargo|port|lng) terminals?"],
     "a container port with gantry cranes and stacked containers"),
    ("telecom", [r"telecom\w*", r"\b5g\b", r"mobile network", r"telecom towers?", r"mobile towers?", r"broadband",
                 r"optical fib(re|er)"],
     "a telecom tower with antennas against an evening sky"),
    ("data_centre", [r"data cent(re|er)s?", r"cloud infrastructure", r"servers?", r"hyperscale"],
     "rows of glowing server racks in a data centre aisle"),
    ("it_services", [r"\bit services\b", r"software", r"\bsaas\b", r"tech(nology)? services", r"digital transformation",
                     r"infotech", r"\bit (?:major|firm|company|stocks?)\b", r"consulting"],
     "developers at desks with code on their screens in a bright tech office"),
    ("ai_tech", [r"artificial intelligence", r"\bai\b", r"generative", r"machine learning"],
     "a glowing neural-network visual on a large screen in a dark office"),
    ("fintech_payments", [r"fintech", r"payments?", r"\bupi\b", r"wallets?", r"digital lending", r"lending app",
                          r"payment gateway", r"mobile money", r"money (?:ipo|app|limited|ltd)", r"pay (?:ipo|app)"],
     "a phone making a UPI payment at a shop counter"),
    ("nbfc", [r"\bnbfcs?\b", r"non-banking", r"microfinance", r"gold loans?", r"vehicle finance", r"housing finance",
              r"loans?"],
     "a loan officer handing over papers across a desk in a small finance office"),
    ("insurance", [r"insurance", r"insurers?", r"policyholders?"],
     "a family walking in a park at sunset, sense of security"),
    ("amc_broking", [r"asset management", r"\bamc\b", r"mutual funds?", r"broking", r"brokerage", r"wealth management"],
     "an investor checking a mutual-fund app on a tablet at home"),
    ("bank", [r"\bbanks?\b", r"banking", r"lenders?", r"deposits?"],
     "a modern bank branch interior with counters"),
    ("hotels", [r"hotels?", r"resorts?", r"hospitality"],
     "a luxury hotel lobby with warm lighting and luggage trolleys"),
    ("travel", [r"travel", r"tourism", r"\bota\b", r"tour operators?"],
     "a traveller with a suitcase at an airport window at dawn"),
    ("entertainment", [r"cinemas?", r"multiplex\w*", r"films?", r"movies?", r"entertainment", r"\bott\b", r"media"],
     "a cinema hall with plush red seats and a glowing screen"),
    ("gaming", [r"gaming", r"esports", r"video games?"],
     "a gaming setup with a glowing keyboard and headset"),
    ("education", [r"edtech", r"education", r"schools?", r"coaching", r"universit(y|ies)"],
     "students in a bright classroom with laptops"),
    ("retail", [r"retailers?", r"retail (?:chain|stores?|outlets?)", r"supermarkets?", r"hypermarkets?", r"department stores?", r"e-?commerce", r"quick commerce"],
     "shoppers with trolleys in a bright supermarket aisle"),
    ("packaging", [r"packaging", r"cartons?", r"corrugated", r"flexible packaging", r"\bpet bottles?\b"],
     "stacks of corrugated boxes on a packaging line"),
    ("plastics_pipes", [r"\bpipes?\b", r"plastics?", r"\bpvc\b", r"polymers?"],
     "stacks of new plastic pipes in a factory yard"),
    ("furniture_home", [r"furniture", r"mattress(es)?", r"home decor", r"tiles?", r"ceramics?", r"sanitaryware", r"laminates?"],
     "a modern living room showroom with new furniture"),
    ("paper", [r"\bpaper\b", r"pulp"],
     "giant paper rolls in a paper mill"),
    ("water", [r"water treatment", r"water utilit\w*", r"desalination"],
     "a water treatment plant with clear aeration tanks"),
    ("waste_recycling", [r"recycl\w*", r"waste management", r"e-?waste"],
     "sorted recyclable materials on a conveyor in a recycling plant"),
    ("agri", [r"agri\w*", r"farm\w*", r"crops?", r"\brice\b", r"\bwheat\b", r"grains?"],
     "golden wheat fields at harvest with a combine harvester"),
]

# Brands, trademarks, product names and names that must never appear in a phrase (lower case).
DENYLIST = {
    "oura", "whoop", "fitbit", "garmin", "apple", "iphone", "ipad", "samsung", "galaxy", "pixel", "google", "oneplus",
    "xiaomi", "redmi", "vivo", "oppo", "realme", "boat", "noise", "tesla", "cybertruck", "byd", "ola", "ather",
    "coca", "cola", "coke", "pepsi", "pepsico", "sprite", "fanta", "thums", "limca", "maaza", "frooti", "campa",
    "reliance", "jio", "tata", "adani", "birla", "mahindra", "bajaj", "hero", "tvs", "maruti", "suzuki", "hyundai",
    "honda", "toyota", "kia", "infosys", "wipro", "tcs", "hcl", "hdfc", "icici", "sbi", "kotak", "axis", "paytm",
    "phonepe", "gpay", "bhim", "zomato", "swiggy", "blinkit", "zepto", "nykaa", "amazon", "flipkart", "meesho",
    "lenskart", "amul", "nestle", "maggi", "britannia", "parle", "haldiram", "hul", "unilever", "dabur", "itc",
    "marico", "colgate", "dove", "lux", "asian", "berger", "ultratech", "acc", "ambuja", "jsw", "sail", "vedanta",
    "hindalco", "ongc", "bpcl", "hpcl", "ioc", "gail", "nvidia", "intel", "amd", "tsmc", "qualcomm", "microsoft",
    "openai", "chatgpt", "gemini", "anthropic", "claude", "mcdonald", "mcdonalds", "kfc", "domino", "dominos",
    "starbucks", "burger king", "subway", "tanishq", "titan", "kalyan", "malabar", "nike", "adidas", "puma", "bata",
    "airtel", "vodafone", "idea", "bsnl", "indigo", "vistara", "boeing", "airbus", "hal", "bel", "bhel", "lic",
    "sebi", "nse", "bse", "nasdaq", "nyse", "rolex", "ferrari", "bmw", "audi", "mercedes", "benz", "volvo",
}

# Capitalised words a generic phrase may legitimately contain.
ALLOWED_CAPS = {"indian", "india", "upi", "a", "an", "the"}

# Generic industry words that may appear in a company name but are fine in a phrase.
GENERIC_NAME_WORDS = {
    "india", "indian", "limited", "ltd", "pvt", "private", "industries", "industry", "group", "holdings", "company",
    "corporation", "corp", "enterprises", "international", "global", "services", "solutions", "systems", "technologies",
    "technology", "tech", "labs", "power", "energy", "green", "solar", "steel", "cement", "bank", "finance", "financial",
    "capital", "pharma", "pharmaceuticals", "chemicals", "foods", "food", "motors", "auto", "textiles", "infra",
    "infrastructure", "realty", "housing", "logistics", "retail", "healthcare", "hospitals", "life", "sciences",
    "engineering", "electricals", "electronics", "cables", "wires", "metals", "minerals", "mining", "agro", "dairy",
    "beverages", "jewellers", "jewellery", "home", "homes", "smart", "ring", "rings", "and", "of", "the", "new", "first",
    "air", "products", "gas", "gases", "money", "pay", "payments", "investor", "investors", "preview", "review",
    "fire", "protect", "protection", "safety", "security", "consultants", "consulting", "advisors", "advisory",
    "shipping", "ports", "telecom", "telecommunications", "communications", "platforms", "platform", "digital",
    "network", "networks", "media", "entertainment", "events", "crafts", "handicrafts", "infraprojects", "projects",
    "builders", "developers", "constructions", "construction", "equipments", "equipment", "appliances", "plastics",
    "polymers", "packaging", "spinning", "mills", "mill", "forgings", "castings", "diagnostics", "meditech", "biotech",
    "biosciences", "edtech", "fintech", "agritech", "clean", "water", "waste", "recycling", "hotel", "hotels",
    "hospitality", "travels", "travel", "aviation", "aerospace", "defence", "defense", "space", "automobiles",
}

# Entities research/verifier.extract_entity_name() returns for market / macro stories: no product to show.
MARKET_ENTITIES = {
    "nifty 50", "sensex", "gift nifty", "bank nifty", "sebi", "rbi", "crude oil", "gold", "indian rupee",
    "fii & dii flows", "asian markets", "stock market today", "primary market debuts", "us markets",
    "indian indices", "indian markets", "top stocks",
    "shareholder quota", "employee quota", "asba", "asba process", "upi mandate", "lot size",
    "retail quota", "qib", "nii", "snii", "bnii", "anchor investors", "anchor investor",
    "offer for sale", "fresh issue", "book building", "price band", "cut-off price",
    "drhp", "rhp", "promoter lock-in", "pre-ipo", "listing day rules", "ipo guides", "guide",
}


def is_company(name: str) -> bool:
    return bool(name and name.strip()) and name.strip().lower() not in MARKET_ENTITIES


_WORD = re.compile(r"[A-Za-z][A-Za-z'&.-]*")

# Ordinary words that headline-derived company strings often contain ("X Cement Merger with Y Cement").
NAME_STOPWORDS = {
    "with", "and", "for", "from", "into", "after", "over", "under", "about", "its", "their", "this", "that",
    "merger", "merges", "acquisition", "acquires", "demerger", "amalgamation", "takeover", "deal", "swap", "ratio",
    "ipo", "ipos", "results", "shares", "share", "stock", "stocks", "listing", "debut", "gmp", "price", "today",
    "board", "news", "update", "growth", "outlook", "analysis", "review", "plan", "plans", "order", "orders",
}


def _norm_tokens(text: str) -> List[str]:
    return [t.lower().strip("'.-&") for t in _WORD.findall(text or "") if t.strip("'.-&")]


def forbidden_tokens(company_name: str = "", extra: Iterable[str] = ()) -> set:
    """Lower-case tokens that must not appear: distinctive company-name words + denylist + extras."""
    # Distinctive name words only: capitalised in the source string, not generic industry or stop words.
    toks = {w.lower().strip("'.-&") for w in _WORD.findall(company_name or "")
            if (w[0].isupper() or w.isupper()) and len(w.strip("'.-&")) >= 3}
    toks -= GENERIC_NAME_WORDS | NAME_STOPWORDS
    toks |= {t.lower() for t in extra if t}
    return toks | DENYLIST


def _contains(phrase_low: str, token: str) -> bool:
    return re.search(r"(?<![a-z])" + re.escape(token) + r"(?![a-z])", phrase_low) is not None


def sanitize(phrase: Optional[str], company_name: str = "", extra_forbidden: Iterable[str] = ()) -> Optional[str]:
    """Strip forbidden words; return None if the phrase still carries a name, brand, ticker or model code."""
    if not phrase:
        return None
    p = phrase.strip().strip("\"'`").strip()
    p = re.sub(r"^(?:scene|visual|image|photo(?:graph)?)\s*:\s*", "", p, flags=re.I)
    p = p.splitlines()[0].rstrip(" .;:")
    forbidden = forbidden_tokens(company_name, extra_forbidden)
    for tok in sorted(forbidden, key=len, reverse=True):
        p = re.sub(r"(?i)(?<![A-Za-z])" + re.escape(tok) + r"(?:['’]s)?(?![A-Za-z])", " ", p)
    p = re.sub(r"\s+", " ", re.sub(r"\s+([,.])", r"\1", p)).strip(" ,-")
    low = p.lower()
    words = p.split()
    if not (3 <= len(words) <= 22):
        return None
    if any(_contains(low, t) for t in forbidden):
        return None
    if re.search(r"\d", p):                                   # model numbers, tickers like "3", "X5"
        return None
    if re.search(r"\b[A-Z]{2,6}\b", p) and not all(w.lower() in ALLOWED_CAPS for w in re.findall(r"\b[A-Z]{2,6}\b", p)):
        return None                                           # all-caps tickers / acronyms
    caps = [w for w in _WORD.findall(p)[1:] if w[0].isupper()]
    if any(w.lower().strip("'.-&") not in ALLOWED_CAPS for w in caps):
        return None                                           # proper nouns: names, places, brands
    if re.search(r"[™®©]|\blogo\b|\bbrand(ed)?\b|\btrademark", low):
        return None
    return p[0].lower() + p[1:]


def _plain(html_or_text: str) -> str:
    """Visible text only: <style> / <script> blocks, comments and tags removed (CSS like "height: auto" once
    matched the automobile keyword)."""
    t = re.sub(r"(?is)<(style|script|noscript|svg)\b.*?</\1\s*>", " ", html_or_text or "")
    t = re.sub(r"(?s)<!--.*?-->", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t)


def _match_patterns(text: str) -> List[Tuple[int, int, str, str, int]]:
    """[(hits, order, sector, phrase, distinct keywords hit)] for every sector with at least one keyword hit."""
    low = f" {text.lower()} "
    out = []
    for order, (sector, patterns, phrase) in enumerate(PRODUCT_MAP):
        counts = [len(re.findall(r"(?<![a-z0-9])(?:" + p + r")(?![a-z0-9])", low)) for p in patterns]
        hits = sum(counts)
        if hits:
            out.append((hits, order, sector, phrase, sum(1 for c in counts if c)))
    return out


def keyword_hint(headline: str, article_text: str = "", company_name: str = "") -> Optional[Tuple[str, str, str]]:
    """(sector, phrase, confidence): first map entry matching the headline / company name ("high"), else the
    body's best match with strong evidence ("medium"), else None."""
    head = _match_patterns(f"{headline or ''} . {company_name or ''}")
    if head:
        head.sort(key=lambda m: m[1])                         # map order: specific before general
        return head[0][2], head[0][3], "high"
    body = [m for m in _match_patterns(_plain(article_text)[:BODY_CHARS])
            if m[0] >= BODY_MIN_HITS and m[2] not in HEADLINE_ONLY]
    if body:
        body.sort(key=lambda m: (-m[0], m[1]))
        return body[0][2], body[0][3], "medium"
    return None


LLM_PROMPT = (
    "You write the subject for a news photo. In 8 to 16 lowercase words, describe a generic, realistic scene that "
    "shows the product or industry of the company in this headline, so a reader recognises the business. "
    "Do not mention any company, brand, trademark, product model, place name, person or logo, and no numbers. "
    "Reply with the phrase only.\n\nHeadline: {headline}\nContext: {context}"
)


def _gemini_text(prompt: str) -> Tuple[Optional[str], int, int]:
    """One gemini-2.5-flash call via the same google-genai client the article generator uses."""
    return _gemini_text_client(prompt, HINT_MODEL, HINT_MAX_TOKENS)


def _gemini_text_client(prompt: str, model: str, max_tokens: int, json_mode: bool = False,
                        image: Optional[bytes] = None) -> Tuple[Optional[str], int, int]:
    """(text, prompt tokens, output tokens) from one short Gemini call (optionally with a JPEG image)."""
    key = os.getenv("GEMINI_IMAGE_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    if not key:
        return None, 0, 0
    from google import genai
    from google.genai import types
    force_vertex = any(os.getenv(v, "").lower() in ("1", "on", "true", "yes") for v in ("GEMINI_IMAGE_VERTEX", "GEMINI_USE_VERTEX"))
    modes = [True] if force_vertex else ([True, False] if key.startswith("AQ.") else [False, True])
    contents = [types.Part.from_bytes(data=image, mime_type="image/jpeg"), prompt] if image else prompt
    for vertex in modes:
        try:
            client = genai.Client(vertexai=True, api_key=key) if vertex else genai.Client(api_key=key)
            cfg = dict(temperature=0.2 if json_mode else 0.3, max_output_tokens=max_tokens,
                       thinking_config=types.ThinkingConfig(thinking_budget=0))
            if json_mode:
                cfg["response_mime_type"] = "application/json"
            resp = client.models.generate_content(model=model, contents=contents,
                                                  config=types.GenerateContentConfig(**cfg))
            usage = getattr(resp, "usage_metadata", None)
            return ((resp.text or "").strip() if resp else None,
                    int(getattr(usage, "prompt_token_count", 0) or 0),
                    int(getattr(usage, "candidates_token_count", 0) or 0))
        except Exception as e:
            print(f"[PRODUCT HINT] Gemini {'Vertex' if vertex else 'direct'} call failed: {type(e).__name__}")
    return None, 0, 0


def llm_hint(headline: str, article_text: str, company_name: str,
             caller: Optional[Callable[[str], Tuple[Optional[str], int, int]]] = None) -> Optional[str]:
    """At most one Gemini text call, only while the monthly text budget allows it."""
    if os.getenv("PRODUCT_HINT_LLM", "on").lower() in ("off", "0", "false", "no"):
        return None
    try:
        from content.text_spend_guard import is_text_budget_available, record_text_generation_spend
    except Exception:
        return None
    if not is_text_budget_available(HINT_EST_COST):
        print("[PRODUCT HINT] monthly text budget reached; skipping the Gemini hint call")
        return None
    context = _plain(article_text)[:600]
    text, p_toks, c_toks = (caller or _gemini_text)(LLM_PROMPT.format(headline=headline, context=context))
    if p_toks or c_toks:
        try:
            record_text_generation_spend(HINT_MODEL, p_toks, c_toks)
        except Exception:
            pass
    return sanitize(text, company_name)


def get_product_hint(headline: str, article_text: str = "", company_name: str = "",
                     llm_caller: Optional[Callable[[str], Tuple[Optional[str], int, int]]] = None) -> Dict:
    """{"phrase": str|None, "source": "keyword"|"llm"|"none", "sector": str|None,
        "confidence": "high"|"medium"|"none"}. phrase=None means: use a neutral finance / IPO scene."""
    kw = keyword_hint(headline, article_text, company_name)
    if kw:
        phrase = sanitize(kw[1], company_name)
        if phrase:
            return {"phrase": phrase, "source": "keyword", "sector": kw[0], "confidence": kw[2]}
    try:
        phrase = llm_hint(headline, article_text, company_name, llm_caller)
    except Exception as e:
        print(f"[PRODUCT HINT] LLM hint failed: {type(e).__name__}")
        phrase = None
    if phrase:
        # Relevance gate: an LLM phrase is kept only when it clearly shows a known sector.
        known = sorted(_match_patterns(phrase), key=lambda m: m[1])
        if known:
            return {"phrase": phrase, "source": "llm", "sector": known[0][2], "confidence": "medium"}
        print("[PRODUCT HINT] LLM phrase names no known sector; using a neutral scene")
    return {"phrase": None, "source": "none", "sector": None, "confidence": "none"}
