"""Where each Bay Area county and city publishes campaign filings.

One row per jurisdiction: (name, county, kind, system, aid, portal_url, basis, note).

system   netfile    NetFile public portal (legacy 'pub2' site and the newer 'public' site)
         southtech  SouthTech / Granicus 'CampaignDocs eRetrieval' site
         own-site   documents or an application the jurisdiction hosts itself
         unknown    no filing source was confirmed for this jurisdiction
aid      NetFile agency code, only where a page or excerpt showed it
basis    read       the jurisdiction's own page, or its portal page, was read (fetched, or seen as a
                    search-result excerpt) and names the system
         excerpt-third-party  only a third party (news, a code repository, a county guide) names it
         none       nothing confirming was found

The table is a hand-made record of what the pages said; survey.py probes every portal_url
and records what answers. NetFile codes are NetFile's own and are not always guessable
(Novato is NVO, San Francisco is SFO).
"""

NF = "netfile"
ST = "southtech"
OWN = "own-site"
UNK = "unknown"

COUNTIES = [
    ("County of Alameda", "Alameda", "county", NF, "COA", "https://public.netfile.com/pub2/?aid=COA", "read",
     "Registrar of Voters is filing officer for county and school offices; an Elections Commission agenda (April 2025) asks the Registrar to report on manual (paper) campaign finance reports, so some filings are not e-filed."),
    ("County of Contra Costa", "Contra Costa", "county", NF, "CCC", "https://public.netfile.com/pub2/?aid=CCC", "read",
     "County candidate guides say Form 460 must be filed electronically with NetFile."),
    ("County of Marin", "Marin", "county", NF, "CMAR", "https://public.netfile.com/pub2/?aid=cmar", "read",
     "County ordinance 3805 requires local committees to file through the county e-filing program; reports are posted online."),
    ("County of Napa", "Napa", "county", ST, "", "https://www.southtechhosting.com/NapaCounty/CampaignDocsWebRetrieval/", "read",
     "CampaignDocs eRetrieval site for the county, with a filer site (eCampaign) beside it. A Napa Valley Register article (date not read) says county candidates would be required to file Form 460 electronically and that the Election Division offers a 'public access portal'."),
    ("City and County of San Francisco", "San Francisco", "county", NF, "SFO", "https://public.netfile.com/pub2/?AID=sfo", "read",
     "Ethics Commission is filing officer; the e-filed transactions are republished on DataSF (see ../campaign-finance-survey/)."),
    ("County of San Mateo", "San Mateo", "county", NF, "MAT", "https://public.netfile.com/pub2/?AID=mat", "read",
     "Registration and Elections Division provides NetFile; page says candidates and committees file electronically."),
    ("County of Santa Clara", "Santa Clara", "county", NF, "SCC", "https://netfile.com/public/SCC/campaign/transactions", "read",
     "Portal page says results are from electronic filings only and that paper-filing transactions are not included. County ordinance requires county candidates to e-file with the Registrar of Voters."),
    ("County of Solano", "Solano", "county", ST, "", "https://campaign.solanocounty.com/CampaignDocsWebRetrieval/", "read",
     "CampaignDocs eRetrieval: search of redacted forms (460, 410, 501, 470 and others) filed by local filers."),
    ("County of Sonoma", "Sonoma", "county", NF, "SON", "https://netfile.com/public/landing/SON/campaign", "read",
     "County pages say NetFile; an older county page names SouthTech eRetrieval, so the system changed or two pages disagree."),
]

CITIES = [
    # Alameda County
    ("Alameda", "Alameda", "city", NF, "", "https://www.alamedaca.gov/", "excerpt-third-party",
     "Form 460 copies on the city's document system carry NetFile's form footer; no city portal page was read."),
    ("Albany", "Alameda", "city", NF, "ALB", "https://public.netfile.com/pub2/?AID=ALB", "read", ""),
    ("Berkeley", "Alameda", "city", NF, "BRK", "https://public.netfile.com/pub2/?AID=BRK", "read",
     "City page says anyone can view campaign reports on NetFile; the portal pages titled City of Berkeley carry code BRK (legacy address) and netfile.com/public/brk/campaign (newer address). The city clerk also posts a contribution report and public-financing tracking sheets as PDFs."),
    ("Dublin", "Alameda", "city", NF, "DUB", "https://public.netfile.com/pub2/?AID=dub", "read", ""),
    ("Emeryville", "Alameda", "city", NF, "", "https://www.ci.emeryville.ca.us/", "excerpt-third-party",
     "Form 460 images served from NetFile's image endpoint; no city page was read."),
    ("Fremont", "Alameda", "city", NF, "FRE", "https://ssl.netfile.com/static/agency/fre/", "read", ""),
    ("Hayward", "Alameda", "city", NF, "HWD", "https://public.netfile.com/pub2/?AID=HWD", "read",
     "The NetFile public portal titled City of Hayward carries code HWD; its per-candidate pages (AllFilingsByCandidate.aspx) list filings by committee for one named candidate."),
    ("Livermore", "Alameda", "city", NF, "LIV", "https://public.netfile.com/pub2/?aid=liv", "read", ""),
    ("Newark", "Alameda", "city", NF, "", "https://www.newarkca.gov/departments/fppc", "read",
     "City page lists filings from 1 February 2021 as 'pre-NetFile', so earlier filings are outside NetFile."),
    ("Oakland", "Alameda", "city", NF, "COAK", "https://public.netfile.com/pub2/?aid=COAK", "read",
     "Public Ethics Commission is filing officer. Raw data is also synced daily to the city's open-data site (data.oaklandca.gov, 17 datasets) and visualised on opendisclosure.io."),
    ("Piedmont", "Alameda", "city", NF, "PMT", "https://public.netfile.com/pub2/?AID=pmt", "read", ""),
    ("Pleasanton", "Alameda", "city", NF, "COP", "https://ssl.netfile.com/static/agency/cop/", "read", ""),
    ("San Leandro", "Alameda", "city", NF, "", "https://www.sanleandro.org/207/Campaign-Finance-Disclosure-Portal", "read",
     "City page titled Campaign Finance Disclosure Portal uses NetFile's standard wording; the agency code was not shown."),
    ("Union City", "Alameda", "city", NF, "UNION", "https://netfile.com/public/UNION/campaign", "read",
     "City page says it moves to NetFile for filings from 1 October 2025; earlier filings are not in NetFile."),
    # Contra Costa County
    ("Antioch", "Contra Costa", "city", NF, "ANT", "https://public.netfile.com/pub2/?AID=ANT", "read", ""),
    ("Brentwood", "Contra Costa", "city", OWN, "", "https://brentwoodca.gov/gov/council/statements.asp", "read",
     "City page 'Campaign Finance Statements' lists Form 460 files by reporting period (entries from 2010 to 2018 were seen); the City Clerk page says copies of campaign statements are on the city's website."),
    ("Clayton", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("Concord", "Contra Costa", "city", NF, "CCD", "https://netfile.com/public/CCD/campaign", "read", ""),
    ("Danville", "Contra Costa", "city", UNK, "", "", "none",
     "A DanvilleSanRamon news article (2 October 2024) says Danville and San Ramon each have their own public portal for campaign finance information; Danville's address and vendor were not found."),
    ("El Cerrito", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("Hercules", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("Lafayette", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("Martinez", "Contra Costa", "city", UNK, "", "https://www.cityofmartinez.org/government/city-clerk/fppc-reporting", "none",
     "City FPPC reporting page offers a 'Public Access Portal' to search contributions and committee filing histories (the same label Campbell uses for its SouthTech portal); the portal's address was not seen."),
    ("Moraga", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("Oakley", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("Orinda", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("Pinole", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("Pittsburg", "Contra Costa", "city", NF, "PBG", "https://public.netfile.com/pub2/?AID=PBG", "read", ""),
    ("Pleasant Hill", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("Richmond", "Contra Costa", "city", NF, "RICH", "https://public.netfile.com/pub2/?AID=RICH", "read",
     "City began NetFile in January 2018; earlier reports are separate files on the city site."),
    ("San Pablo", "Contra Costa", "city", UNK, "", "", "none", ""),
    ("San Ramon", "Contra Costa", "city", ST, "", "https://southtechhosting.com/SanRamonCity/CampaignDocsWebRetrieval/", "read",
     "CampaignDocs eRetrieval site for the city; the city clerk also has a 'Campaign Finance Statements' page."),
    ("Walnut Creek", "Contra Costa", "city", ST, "", "https://www.southtechhosting.com/WalnutCreekCity/eCampaign", "read",
     "City FPPC page links the filer login on SouthTech's eCampaign."),
    # Marin County
    ("Belvedere", "Marin", "city", UNK, "", "", "none", ""),
    ("Corte Madera", "Marin", "city", UNK, "", "", "none", ""),
    ("Fairfax", "Marin", "city", UNK, "", "", "none", ""),
    ("Larkspur", "Marin", "city", UNK, "", "", "none", ""),
    ("Mill Valley", "Marin", "city", OWN, "", "https://cityofmillvalley.gov/DocumentCenter/View/4527/Form-460---Semi-Annual-Statement_FILED_Joachim_2023", "read",
     "A filed 2023 Form 460 is a PDF in the city's document center."),
    ("Novato", "Marin", "city", NF, "NVO", "https://public.netfile.com/pub2/?AID=NVO", "read", ""),
    ("Ross", "Marin", "city", UNK, "", "", "none", ""),
    ("San Anselmo", "Marin", "city", UNK, "", "", "none", ""),
    ("San Rafael", "Marin", "city", NF, "RAF", "https://netfile.com/public/raf/campaign", "read", ""),
    ("Sausalito", "Marin", "city", NF, "SAU", "https://netfile.com/public/sau/campaign/transactions", "read",
     "The city's 2014 election page links Form 460 files directly."),
    ("Tiburon", "Marin", "city", UNK, "", "", "none", ""),
    # Napa County
    ("American Canyon", "Napa", "city", ST, "", "https://www.southtechhosting.com/AmericanCanyonCity/CampaignDocsWebRetrieval/", "read",
     "City page 'Campaign Filings and FPPC Resources' links 'View Campaign Finance Filings' to this CampaignDocs site (page fetched)."),
    ("Calistoga", "Napa", "city", UNK, "", "", "none", ""),
    ("Napa", "Napa", "city", ST, "", "https://www.southtechhosting.com/NapaCity/CampaignDocsWebRetrieval/", "read",
     "CampaignDocs eRetrieval site for the city; the city's 2026 candidate handbook cites a southtechhosting.com address (seen in an excerpt)."),
    ("St. Helena", "Napa", "city", UNK, "", "", "none", ""),
    ("Yountville", "Napa", "city", UNK, "", "", "none", ""),
    # San Mateo County
    ("Atherton", "San Mateo", "city", UNK, "", "", "none", ""),
    ("Belmont", "San Mateo", "city", UNK, "", "https://www.belmont.gov/our-city/city-government/election-information/campaign-contributions", "none",
     "City page says the City Clerk maintains campaign disclosure statements and that officeholders and candidates with open committees file semi-annually (31 January and 31 July); the page's 'View Campaign Statements (Form 460)' link target was not seen."),
    ("Brisbane", "San Mateo", "city", UNK, "", "", "none", ""),
    ("Burlingame", "San Mateo", "city", UNK, "", "https://www.burlingame.org/DocumentCenter/View/9330/November-3-2026-Candidate-Guide", "none",
     "The city hosts the county's 2026 candidate guide (fetched), which says the county provides NetFile for local candidates to file electronically but that candidates 'may (but are not required to)' use it, and that city candidates file with their City Clerk. No city filing page was found, so whether Burlingame filings sit under the county's code (MAT) is not known."),
    ("Colma", "San Mateo", "city", UNK, "", "", "none", ""),
    ("Daly City", "San Mateo", "city", OWN, "", "https://www.dalycity.org/1107/City-Council-Campaign-Statements", "read",
     "City pages list each Form 460 as a PDF by period, for council candidates and for committees."),
    ("East Palo Alto", "San Mateo", "city", NF, "EPA", "https://public.netfile.com/pub2/?AID=EPA", "read", ""),
    ("Foster City", "San Mateo", "city", NF, "FOS", "https://netfile.com/public/FOS/campaign", "read", ""),
    ("Half Moon Bay", "San Mateo", "city", UNK, "", "", "none", ""),
    ("Hillsborough", "San Mateo", "city", UNK, "", "", "none", ""),
    ("Menlo Park", "San Mateo", "city", OWN, "", "https://www.menlopark.gov/", "excerpt-third-party",
     "NetFile-generated Form 460 PDFs are posted on the city's site (a 2024 file); a NetFile public portal for the city was not found."),
    ("Millbrae", "San Mateo", "city", UNK, "", "", "none", ""),
    ("Pacifica", "San Mateo", "city", NF, "PAC", "https://netfile.com/public/PAC/campaign/transactions", "read",
     "The city's forms page also lists older Form 460 PDFs (2019) by hand."),
    ("Portola Valley", "San Mateo", "city", UNK, "", "", "none", ""),
    ("Redwood City", "San Mateo", "city", NF, "RWC", "https://netfile.com/public/RWC/campaign", "read", ""),
    ("San Bruno", "San Mateo", "city", NF, "BRU", "https://public.netfile.com/pub2/?AID=BRU", "read", ""),
    ("San Carlos", "San Mateo", "city", NF, "SCS", "https://public.netfile.com/pub2/?aid=scs", "read", ""),
    ("San Mateo", "San Mateo", "city", NF, "", "https://www.cityofsanmateo.org/4664/Council-Campaign-Financing-Dashboard", "read",
     "City runs a Council Campaign Financing Dashboard and points to the NetFile portal for direct filings."),
    ("South San Francisco", "San Mateo", "city", UNK, "", "", "none",
     "Search returned only San Francisco's NetFile code (SFO), which is not this city."),
    ("Woodside", "San Mateo", "city", UNK, "", "", "none", ""),
    # Santa Clara County
    ("Campbell", "Santa Clara", "city", ST, "", "https://www.southtechhosting.com/CampbellCity/CampaignDocsWebRetrieval/", "read",
     "City page (fetched) links a 'Public Access Portal' implemented in January 2022 covering open committees, current officeholders and 2022 candidates; earlier filings are PDFs on the city site."),
    ("Cupertino", "Santa Clara", "city", OWN, "", "https://apps.cupertino.org/campaignfinance/searchdata.aspx", "read",
     "City-hosted search page for CampaignDocs reports: Forms 460, 496 and 497, with a list of open committees."),
    ("Gilroy", "Santa Clara", "city", NF, "GIL", "https://netfile.com/public/GIL/campaign", "read",
     "NetFile pages titled City of Gilroy (legacy portal, committee list and a filing page) answer for code GIL."),
    ("Los Altos", "Santa Clara", "city", UNK, "", "", "none", ""),
    ("Los Altos Hills", "Santa Clara", "city", UNK, "", "", "none", ""),
    ("Los Gatos", "Santa Clara", "city", NF, "GAT", "https://netfile.com/public/GAT/campaign", "read",
     "A NetFile agency page for code GAT (Clerk Department) was seen."),
    ("Milpitas", "Santa Clara", "city", NF, "MIL", "https://netfile.com/public/MIL/campaign", "read",
     "A NetFile portal page titled City of Milpitas Electronic Filing System answers for code MIL."),
    ("Monte Sereno", "Santa Clara", "city", UNK, "", "", "none", ""),
    ("Morgan Hill", "Santa Clara", "city", NF, "MGH", "https://netfile.com/public/MGH/campaign", "excerpt-third-party",
     "Code taken from one third-party repository's list (ThePillory/thepillory-web pull request 139); no NetFile page for this code was seen."),
    ("Mountain View", "Santa Clara", "city", NF, "MTV", "https://netfile.com/public/MTV/campaign", "read",
     "NetFile pages titled City of Mountain View (portal and agency page) answer for code MTV."),
    ("Palo Alto", "Santa Clara", "city", OWN, "CPA", "https://efile.cityofpaloalto.org/public/search/campaign", "read",
     "City Clerk page (fetched) says the city uses an online system called eFile to display candidate and committee statements, at a city-domain address; Form 460 PDFs for 2022 and 2024 candidates were seen there. A NetFile page for code CPA also exists, and a third-party repository reports no NetFile transactions for it since 2025. The eFile vendor is not named on the page."),
    ("San Jose", "Santa Clara", "city", ST, "", "https://www.southtechhosting.com/SanJoseCity/CampaignDocsWebRetrieval/", "read",
     "City page links CampaignDocs eRetrieval; an earlier NetFile site exists (agency number 34 in a third-party repository) with no transactions since 2025."),
    ("Santa Clara", "Santa Clara", "city", NF, "CSC", "https://netfile.com/public/CSC/campaign", "read",
     "NetFile pages titled City of Santa Clara - Electronic Filing System (portal and agency page) answer for code CSC."),
    ("Saratoga", "Santa Clara", "city", NF, "STG", "https://netfile.com/public/STG/campaign", "excerpt-third-party",
     "Code taken from one third-party repository's list (ThePillory/thepillory-web pull request 139); no NetFile page for this code was seen."),
    ("Sunnyvale", "Santa Clara", "city", NF, "COS", "https://netfile.com/public/COS/campaign", "read",
     "NetFile pages titled City of Sunnyvale (landing and agency page) answer for code COS."),
    # Solano County
    ("Benicia", "Solano", "city", UNK, "", "", "none",
     "Local news posts committee Form 460 PDFs; no city portal was found."),
    ("Dixon", "Solano", "city", UNK, "", "", "none", ""),
    ("Fairfield", "Solano", "city", NF, "", "https://www.fairfield.ca.gov/government/city-clerk/election-information/campaign-finance-disclosure", "read",
     "City page says candidates get a NetFile user id; the agency code was not shown."),
    ("Rio Vista", "Solano", "city", UNK, "", "", "none", ""),
    ("Suisun City", "Solano", "city", UNK, "", "", "none", ""),
    ("Vacaville", "Solano", "city", NF, "", "https://www.cityofvacaville.gov/government/city-clerk/campaign-contributions", "read",
     "City page names NetFile as the filings portal and lists 2020 and 2021 filings."),
    ("Vallejo", "Solano", "city", OWN, "", "https://www.cityofvallejo.net/cms/DocContainerLinks.aspx?key=16925367-16925451-17988873-712676-17988878-7", "read",
     "City Clerk's 'Campaign Statements Filed' document library lists redacted PDFs by filer and period, including files named 'Amendment' (2022 entries seen). The clerk's election page says unredacted forms can be reviewed at the clerk's office, and the 2026 candidate handbook says filings go to the clerk in hard copy with a wet signature (with a few exceptions)."),
    # Sonoma County
    ("Cloverdale", "Sonoma", "city", UNK, "", "", "none", ""),
    ("Cotati", "Sonoma", "city", ST, "", "https://www.southtechhosting.com/CotatiCity/CampaignDocsWebRetrieval/", "read",
     "CampaignDocs eRetrieval site for the city."),
    ("Healdsburg", "Sonoma", "city", OWN, "", "https://healdsburg.gov/DocumentCenter/View/18704/Kelley_Form-460_09262024_Redacted", "read",
     "A 2024 Form 460 is posted as a redacted PDF on the city site."),
    ("Petaluma", "Sonoma", "city", NF, "PET", "https://ssl.netfile.com/pub2/Default.aspx?aid=PET", "read",
     "City page says all disclosures are filed electronically through NetFile."),
    ("Rohnert Park", "Sonoma", "city", UNK, "", "", "none", ""),
    ("Santa Rosa", "Sonoma", "city", NF, "CSR", "https://ssl.netfile.com/static/agency/csr/", "read", ""),
    ("Sebastopol", "Sonoma", "city", UNK, "", "", "none", ""),
    ("Sonoma", "Sonoma", "city", UNK, "", "", "none", ""),
    ("Windsor", "Sonoma", "city", UNK, "", "", "none", ""),
]

JURISDICTIONS = COUNTIES + CITIES

FIELDS = ("name", "county", "kind", "system", "aid", "portal_url", "basis", "note")


def rows():
    return [dict(zip(FIELDS, r)) for r in JURISDICTIONS]
