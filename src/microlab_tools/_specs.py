"""Shared tool names, descriptions and argument docs for all framework adapters."""
from .client import PRICES

SPECS = {
    "web_page_to_markdown": {
        "description": ("Fetch one or more web pages and return clean Markdown (boilerplate removed), "
                        "title, language and publish date; optionally split into RAG chunks. "
                        f"Use when you need to read a web page. Cost {PRICES['web_page_to_markdown']}."),
        "args": {"urls": "Page URLs, a list or a comma/newline separated string",
                 "chunk_size": "0 = whole page; e.g. 2000 to split into chunks of ~2000 characters",
                 "mode": "'article' (main content only) or 'full' (whole page)"},
    },
    "pdf_to_text": {
        "description": ("Download PDF files by URL and extract their text, page count and metadata. "
                        f"Use when a task points to a PDF. Cost {PRICES['pdf_to_text']}."),
        "args": {"pdf_urls": "PDF URLs, a list or a comma/newline separated string",
                 "page_range": "Optional pages to extract, e.g. '1-5' or '1,3,7'"},
    },
    "validate_emails": {
        "description": ("Validate email addresses: syntax, MX records, disposable/role domains and typo "
                        "suggestions (gmial.com -> gmail.com), with a verdict valid/risky/invalid. "
                        f"Use before saving leads or sending mail. Cost {PRICES['validate_emails']}."),
        "args": {"emails": "Email addresses, a list or a comma/newline separated string"},
    },
    "search_product_recalls": {
        "description": ("Search official US recalls of consumer products (CPSC), food, drugs and medical devices (FDA) "
                        "by product or brand, UPC, or model number. Give at least one of queries, upcs, models. "
                        "Not for cars. An empty result does not prove a product is safe. "
                        f"Cost {PRICES['search_product_recalls']}, nothing found is free."),
        "args": {"queries": "Product names or brands, one search each, e.g. 'Fisher-Price sleeper'",
                 "upcs": "Barcodes, 6 to 14 digits",
                 "models": "Model or lot numbers",
                 "sources": "Any of cpsc, fda-food, fda-drug, fda-device. Empty = all four",
                 "date_from": "Earliest recall date, YYYY-MM-DD. Empty = no limit",
                 "max_results": "Most recalls to return and pay for, 1 to 100"},
    },
    "list_vehicle_recalls": {
        "description": ("List US recalls of vehicles, tires, equipment and child seats filed with NHTSA, newest first, "
                        "by manufacturer, keyword and date. Without dates: the last 30 days. For one known car use "
                        f"decode_vin. Cost {PRICES['list_vehicle_recalls']}, nothing found is free."),
        "args": {"manufacturers": "Manufacturers or brands, e.g. Ford. Empty = all",
                 "keywords": "Words in the recall subject or defect, e.g. inflator",
                 "since": "Earliest report date, YYYY-MM-DD. Empty = 30 days ago",
                 "until": "Latest report date, YYYY-MM-DD. Empty = today",
                 "do_not_drive_only": "True = only recalls that tell owners not to drive",
                 "max_results": "Most recalls to return and pay for, 1 to 100"},
    },
    "decode_vin": {
        "description": ("Decode 17-character US VINs with official NHTSA data: year, make, model, trim, engine, "
                        "plus safety recalls for that make, model and year. It does not tell "
                        "whether a recall is still open on this exact car. "
                        f"Cost {PRICES['decode_vin']}."),
        "args": {"vins": "17-character VINs, a list or a comma/newline separated string"},
    },
    "competitor_google_ads": {
        "description": ("List the Google ads a company shows (Google Ads Transparency Center): headline, description, "
                        "format, first and last date, days running, link. For a website it also finds ads of other "
                        "advertisers that lead there, so check advertiserName. 'coverage' says per competitor whether "
                        "the whole list was read; if not, do not call it the full number of ads. Takes from a few seconds to 3 minutes. "
                        f"Cost {PRICES['competitor_google_ads']}."),
        "args": {"competitors": "Websites (hubspot.com), company names or Google advertiser IDs, up to 10",
                 "country": "Two-letter country code where the ads were shown, e.g. US. Empty = all countries",
                 "max_ads": "Most ads to return and pay for per competitor, 1 to 50",
                 "only_running": "True = only ads shown in the last 3 days, False = also ended ads"},
    },
}
