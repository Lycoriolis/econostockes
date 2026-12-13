# Flow datasets between economic nodes (money, credit, investment, goods) for fitting and testing a fluid/network-flow model

Scope note: research done 2026-12-13 with about 22 search/fetch calls. Facts with a link were checked this session. Statements under "Inferences" that are marked **[unverified background]** come from general knowledge of these datasets and were NOT re-checked this session. The report writer should treat them as leads, not as citable facts.

---

## 1. Goods and value-added between sectors and regions (MRIO, regional IO, bilateral trade)

### Takeaway
For a sector x country flow network, OECD ICIO (2025 edition: 80 economies, 1995-2022, free) and Eurostat FIGARO (EU-focused, free) are the best current free choices. BACI (CEPII, Etalab 2.0 open licence, annual, product x country pairs) is the best free bilateral-goods network. WIOD 2016 is clean but frozen at 2014. Eora is free for academics only, with republishing limits. EXIOBASE 3.9 changed to a custom non-commercial licence. ADB MRIO covers Asia well but its series has a 2018 break.

### Cited Findings
**OECD ICIO / TiVA**
- The 2025 edition of the ICIO tables covers 1995-2022 and 80 economies, up from 76, and was launched in November 2025 — [OECD blog, Nov 2025](https://www.oecd.org/en/blogs/2025/11/oecd-inter-country-input-output-icio-tables-and-trade-in-value-added-tiva-database-launch-of-the-2025-edition.html)
- The previous edition was 76 countries plus Rest of World, 1995-2020, with 45 ISIC Rev.4 industries — [OECD ICIO page](https://t4.oecd.org/sti/ind/inter-country-input-output-tables.htm)
- A 2026 Previous-Year's-Prices (PYP) ICIO edition covers 80 economies plus RoW, 50 industries, 1995-2024. Its current-price data come from the 2025 ICIO. There is also a version split into domestic- and foreign-owned firms (Analytical AMNE) — [OECD blog](https://www.oecd.org/en/blogs/2025/11/oecd-inter-country-input-output-icio-tables-and-trade-in-value-added-tiva-database-launch-of-the-2025-edition.html); [OECD AMNE](https://www.oecd.org/sti/ind/analytical-amne-database.htm). (Search summary; the exact 2025 industry count was not confirmed.)

**Eurostat FIGARO**
- FIGARO is the EU inter-country supply, use and IO system. Eurostat's EU and euro-area SUT/IOT are derived from it — [Eurostat news 27 Oct 2025](https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20251027-1)
- FIGARO releases include projections for year T-2, where T is the release year. This means a short lag of about 2 years — [JRC FIGARO page](https://joint-research-centre.ec.europa.eu/scientific-activities/trade-and-industrial-policy-analysis/input-output-accounts/figaro-tables_en)
- 2025 products built on FIGARO: FIGARO-NAM, multi-country national accounting matrices (2025 edition) — [Eurostat working paper KS-01-25-050](https://ec.europa.eu/eurostat/web/products-statistical-working-papers/w/ks-01-25-050); FIGARO-based environmental footprints (updated 5 Nov 2025); FIGARO-REG, a regional (NUTS) version released in aggregated form at 10 industries in 2025 — [JRC FIGARO page](https://joint-research-centre.ec.europa.eu/figaro-tables_en); [JRC publication](https://publications.jrc.ec.europa.eu/repository/handle/JRC141290)
- In June 2025 Eurostat published detailed SUT/IOT for 88 products/industries for the first time — [Eurostat news Jun 2025](https://ec.europa.eu/eurostat/fr/web/products-eurostat-news/w/wdn-20250627-1)

**WIOD**
- The 2016 release covers 43 countries plus RoW, 2000-2014, 56 sectors, SNA 2008 / ISIC Rev.4. Its environmental accounts still refer to Release 2013 — [GGDC WIOD 2016](https://rug.nl/ggdc/valuechain/wiod/wiod-2016-release); [GGDC blog](https://www.rug.nl/ggdc/blog/blog-08-11-2016-release-of-new-wiod-data)
- Long-run WIOD v1.1 was updated in March 2022 — [GGDC memorandum GD-190](https://www.rug.nl/ggdc/html_publications/memorandum/gd190.pdf)

**Eora**
- Free academic licence for degree-granting institutions, for peer-reviewed publication work only. It requires a university email, and alumni addresses don't qualify. No commercial use. Republishing raw data is capped at 200 data points — [Eora licensing](https://eora.org/licensing); [Eora FAQ](https://eora.org/documentation/faq); [licence agreement](https://www.eora.org/store/commercial_license)
- Pricing conflicts across Eora's own store pages: one lists an academic single-user 12-month subscription at $3,990, another lists academic personal use at $0 — [Eora store](https://www.eora.org/store); [store.eora.org](https://store.eora.org)

**EXIOBASE**
- v3.9.6 (Zenodo, 18 June 2025) is released under a "customized derivative of the CC-BY-SA-NC license". Terms are "significantly different" from v3.8, which was CC-BY-SA. Commercial licences are being developed — [Zenodo 3.9.6](https://zenodo.org/records/15689391); [Zenodo 3.9.4](https://zenodo.org/records/14614930); [EXIOBASE 3 (older, CC-BY-SA)](https://zenodo.org/records/5589597)
- The core 3.9 model is based on SUTs up to 2020. Later years are nowcast up to 2022, and 2020 is recommended as the latest year for most analysis — [Zenodo 3.9.4](https://zenodo.org/records/14614930)

**ADB MRIO**
- Covers 62 economies plus RoW. More recent current-price tables cover 72 economies plus RoW. A revised series exists only for 2018-2023, and the 2000-2017 tables "may not be directly comparable" — [ADB MRIO page](https://www.adb.org/what-we-do/data/regional-input-output-tables); [ADB KIDB globalization](https://kidb.adb.org/globalization/current)
- EE-MRIOTs cover 2017-2022, 35 industries, 72 economies plus RoW — [ADB KIDB EE-MRIO](https://kidb.adb.org/globalization/adb_environmentally_extended_multiregional_inputoutput_tables)
- Conflict: an IIOA newsletter (Nov 2025) says 74 economies, while ADB's own pages say 72 — [IIOA Newsletter 62](https://www.iioa.org/news/newsletters/Newsletter62.pdf)

**CEPII BACI**
- Licence is Etalab Open Licence 2.0 (any use with attribution). Versions are named YYYYMM. Release 202501 was published 30 Jan 2025, and a 202601 release exists (data-visualisation page shows "Last update: January 2026") — [BACI page](https://cepii.fr/CEPII/en/bdd_modele/presentation.asp?id=37); [BACI FAQ](https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/FAQ_BACI.html); [release notes 202601](https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/release_notes_202601.pdf)
- Files are CSV per HS revision per year (e.g. BACI_HS22_Yyear_Vversion.csv; HS22 nomenclature only from 2022) — [BACI description](https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/DescriptionBACI.html)

**UN Comtrade**
- The free Basic Individual account allows downloads of 100k records per call and up to 500 API calls a day. The preview endpoint without a key returns up to 500 records. Bulk files are premium-only (Premium Individual, Pro 1, Pro 2, ordered via subscriptions@un.org). A 15-day trial is available — [Comtrade wiki](https://comtradewiki.azurewebsites.net/?p=78); [trial page](https://comtradewiki.azurewebsites.net/docs/premium-trial-subscription); [UN shop](https://shop.un.org/de/node/55). The current 2025/26 prices could not be confirmed.

**IMF DOTS → IMTS**
- The Direction of Trade Statistics are now "International Trade in Goods (by partner country) (IMTS)" on the new data.imf.org portal — [IMF data](https://data.imf.org/dot)

### Inferences
- For a fluid model whose nodes are sector x region and whose flows are intermediate plus final goods, an ICIO-type matrix Z (inter-industry flows) together with final demand Y gives a closed accounting identity at each node (output = intermediate use + final use). That identity works as a "continuity equation" check. OECD ICIO and FIGARO provide it at no cost.
- Annual frequency and a 2-4 year lag mean MRIOs are suited to calibrating structure (pipe capacities and coefficients), not to testing dynamics or detecting alarms.
- **[unverified background]** US BEA publishes national IO tables (annual summary, plus benchmark detail roughly every 5 years) and state-level GDP by industry. It does not publish official inter-state flow matrices; inter-regional US flows are usually taken from the Commodity Flow Survey (BTS/Census, every 5 years) or from FAF (Freight Analysis Framework, tonnage and value by origin-destination). Licence is US public domain.
- **[unverified background]** BACI reconciles importer and exporter reports from Comtrade (taking a weighted mirror, with CIF/FOB adjustment). That makes it the cleanest free bilateral product-level trade matrix (about 200 countries x about 5,000 HS6 products, 1995 onward, annual, about a 2-year lag).
- **[unverified background]** Known MRIO quality issues: Rest-of-World balancing, proportionality assumptions inside countries, confidential cells imputed, re-exports and entrepôts (Netherlands, Singapore, Hong Kong), and price/valuation differences (basic prices versus purchasers' prices). Eora covers about 190 countries but relies on heavy estimation for small economies.

### Gaps
- Exact industry count and next-release date for OECD ICIO 2025 (one source mentions an increase from 45 to 50 industries).
- Exact years and countries in the latest main FIGARO release (2025 edition); confirm on Eurostat's FIGARO page.
- WIOD: no confirmed statement on whether any further release is planned.
- US BEA regional IO and the EU NUTS-level interregional IO (beyond FIGARO-REG) were not checked this session.
- The exact terms in the EXIOBASE 3.9 licence file (whether redistributing derived results is allowed).

---

## 2. Capital and credit flows (BIS banking, IMF CPIS/CDIS/BoP, fund flows, flow of funds, credit registries)

### Takeaway
Free, quarterly, bilateral country-to-country capital networks exist: BIS locational banking statistics (bilateral for 31 reporting countries, about a 4-month lag), IMF PIP (formerly CPIS, semiannual portfolio positions) and IMF DIP (formerly CDIS, annual FDI positions). Sector-to-sector "who-to-whom" financial accounts are free for the US (Fed Z.1 matrices, plus the EFA from-whom-to-whom dataset) and the euro area (ECB QSA). Loan-level credit registries (AnaCredit) need an approved project at a national central bank. EPFR is commercial.

### Cited Findings
**BIS international banking statistics (LBS / CBS)**
- Released quarterly. The end-Sep 2025 data were released 29 Jan 2026 and end-Dec 2025 on 30 Apr 2026, a lag of about 4 months — [BIS release, Jan 2026](https://www.bis.org/statistics/rppb2601.pdf); [BIS data portal LBS](https://data.bis.org/topics/LBS)
- In 2016 the BIS began publishing reporting-country detail on claims and liabilities toward counterparties in more than 200 countries. The matrix covers about 90% of cross-border claims on average, but only 40-100% for a given counterparty — [BIS QR Sep 2016](https://bis.org/publ/qtrpdf/r_qt1609c.htm)
- The BIS publishes bilateral data reported by 31 countries; the rest is non-public — [BIS LBS reporting countries / search summary](https://www.bis.org/statistics/lbs_rep_countries.pdf)
- Revisions, including changes to confidentiality codes, can arrive at any time and go into the next scheduled release — [BIS data FAQ](https://data.bis.org/faq)

**IMF PIP (formerly CPIS) and DIP (formerly CDIS)**
- CPIS is now "Portfolio Investment Positions by Counterpart Economy (PIP)". Cross-border portfolio assets rose 22.8% in 2025 to $103.6 trillion. The end-June 2026 data are due in March 2027 (semiannual, about a 9-month lag) — [IMF data brief Oct 7](https://data.imf.org/en/news/imf%20data%20brief%20october%207); [PIP dashboard](https://data.imf.org/en/dashboards/pip%20dashboard)
- CDIS is now "Direct Investment Positions by Counterpart Economy (DIP)" (dashboard dated Dec 10, 2025). 110 economies reported end-2024 data — [IMF DIP dataset](https://data.imf.org/en/datasets/IMF.STA%3ADIP); [IMF data brief Dec 16](https://data.imf.org/en/news/imf%20data%20brief%20december%2016)

**US Fed Financial Accounts (Z.1) and from-whom-to-whom**
- The Enhanced Financial Accounts "Issuer-to-Holder (From-Whom-to-Whom)" dataset covers each Financial Accounts instrument aggregated by issuer, holder and instrument, and is updated with each Z.1 release — [Fed EFA FWTW](https://www.federalreserve.gov/releases/efa/fwtw.htm)
- Known relationships fully pin down FWTW for $171.6 trillion (2022:Q4). For many other instruments the dataset relies on proportionality assumptions — [FEDS Note, 24 Mar 2023](https://www.federalreserve.gov/econres/notes/feds-notes/from-whom-to-whom-relationships-in-the-financial-accounts-of-the-united-states-20230324.html)
- Z.1 includes sector x instrument matrices for transactions (flows) and levels. They were renumbered in the June 2026 release (M3.t, M3.s) — [Z.1 June 2026 matrix](https://www.federalreserve.gov/releases/z1/20260611/html/M3_t_c.htm); [Z.1 current](https://www.federalreserve.gov/releases/z1/current/html/default.htm)
- Sources conflict on when corporate equities were added to the FWTW coverage — [Fed EFA](https://federalreserve.gov/releases/efa/enhanced-financial-accounts.htm)

**ECB / Eurostat sector accounts (who-to-whom)**
- The ECB, with Eurostat, compiles quarterly euro area accounts (financial and non-financial) recording transactions between sectors. Cross-border flows with non-euro-area agents appear as rest of the world (W1.S1) — [ECB sector accounts](https://www.ecb.europa.eu/stats/macroeconomic_and_sectoral/sector_accounts/html/index.en.html); [ECB QSA dataset](https://data.ecb.europa.eu/data/datasets/QSA/data-information)
- Counterpart-sector ("from-whom-to-whom") detail is legally required by Guideline ECB/2013/24 — [EUR-Lex](https://eur-lex.europa.eu/eli/guideline/2014/3/oj)
- Since October 2024, OFI loans are shown by counterpart sector — [ECB sector accounts](https://www.ecb.europa.eu/stats/macroeconomic_and_sectoral/sector_accounts/html/index.en.html)
- The quality report notes persistent discrepancies with balance-of-payments statistics — [ECB QSA](https://data.ecb.europa.eu/data/datasets/qsa/data-information)

**AnaCredit (euro-area loan-level credit register)**
- Banco de España's BELab offers AnaCredit loans to legal persons covering 2018-2025 (latest extraction Sept 2026). Debtor and loan codes are anonymised, remote access is available, and it can be linked to firm financials. Access requires an approved project proposal — [BELab AnaCredit](https://www.bde.es/wbe/en/punto-informacion/contenidos/servicios/belab/contenido/microdatos-disponibles/microdatos-de-prestamos-a-personas-juridicas-procedentes-de-anacredit-analytical-credit-datasets.html); [BELab news](https://www.bde.es/wbe/en/punto-informacion/contenidos/servicios/belab/otros/novedades-belab/novedades-para-investigadores-del-belab-ya-puedes-combinar-los-microdatos-de-los-prestamos-de-anacredit-con-la-informacion-economico-financiera-de-las-empresas.html)
- Banque de France offers granular data through its Confidential Data Access Portal (CDAP), excluding prudential and personal data — [BdF granular data](https://www.banque-france.fr/en/statistics/access-granular-data)
- INEXDA (a network of central banks) harmonises access metadata ("annodata") and disclosure control. Access still goes through each national institution — [Bundesbank INEXDA report](https://www.bundesbank.de/resource/blob/834424/e21f0abb79727d1a541e4ee61527cd8e/mL/2020-05-indexa-data.pdf)

### Inferences
- BIS LBS (bank-to-country positions, quarterly, since 1977 for some pairs) is the best free high-frequency cross-border "credit pipe" network. Exchange-rate-adjusted changes in positions give flows, which is the right input for a flow model rather than raw stocks.
- PIP and DIP are position (stock) networks. Flows have to be inferred from differences, which mixes valuation effects into transactions. This is a known quality issue for any fluid-conservation test.
- Fed Z.1 matrices plus FWTW give a closed sector x sector x instrument flow system for one economy, quarterly, since 1946 for many series. This is the closest free match to a "conservation of money" network. ECB QSA is the euro-area counterpart.
- **[unverified background]** IMF BOP/IIP (BPM6) gives country-to-world flows (not bilateral) quarterly; bilateral BoP exists only for some reporters (e.g. the Eurostat bop_its and bop_fdi datasets). EPFR fund flows (daily/weekly, fund to country/sector) are commercial and need an institutional subscription. US TIC data (Treasury) give monthly bilateral US securities flows and are free. FDI positions are distorted by special-purpose entities and conduit countries (Netherlands, Luxembourg, Ireland, Cayman), so ultimate-investor or "phantom FDI" corrections matter.
- **[unverified background]** BIS consolidated banking statistics (CBS) give bank-nationality-to-borrower-country exposures, quarterly and free, including an ultimate-risk basis. This matters for a contagion view because they net out intra-group positions.

### Gaps
- Exact current number of LBS reporting countries (about 48) versus 31 publishing bilateral detail: confirm on the BIS site.
- DIP end-2025 release date not found.
- Eurostat's sector-level who-to-whom for individual EU states (nasq_10_f_*) was not checked in detail.
- EPFR pricing and academic access were not checked.

---

## 3. Payments, interbank, and firm-level supply-chain networks

### Takeaway
Public payment data are aggregates only: ECB TARGET balances (monthly, by national central bank, free) and TARGET/T2 traffic statistics. Bilateral interbank exposure and transaction data (e-MID, Banxico, Brazil) and national VAT firm-to-firm networks (Belgium) are confidential, so an individual researcher cannot obtain them except through co-authorship with the institution. FactSet Revere (via WRDS) and Compustat customer segments are the obtainable firm-level supply-chain networks, both paid through institutions and known to be biased.

### Cited Findings
- **TARGET balances**: end-of-month (since May 2008) and monthly average (from Jan 2001 for most NCBs) per national central bank. Published monthly with a one-month lag. Balances sum to zero by design. TARGET2 was replaced by T2 in March 2023 — [ECB TARGET balances](https://www.ecb.europa.eu/stats/money/target_balances/html/index.en.html)
- **TARGET/T2 traffic** (value and volume, monthly figures within annual tables) and the PST/PSN payment statistics datasets are on the ECB Data Portal — [ECB TARGET traffic 2026](https://www.ecb.europa.eu/stats/payment_statistics/large_value_payment_systems/html/26_table2.en.html); [ECB PST series](https://data.ecb.europa.eu/data/datasets/PST/PST.A.U2.W2.1.CTDD._T.TRGT2.N.EUR.Z01)
- **e-MID (Italy)**: research datasets cover all e-MID overnight interbank trades from Jan 1999 to Sep 2012, with banks anonymised. Researchers obtain them through academic channels; no public download — [arXiv 1802.05139](https://arxiv.org/pdf/1802.05139); [arXiv 1403.3638](https://arxiv.org/pdf/1403.3638)
- **Banco de México** interbank exposure reports are under strict access control, usable only for regulatory, supervisory and financial-stability purposes — [arXiv 1505.04276](https://arxiv.org/pdf/1505.04276); [Finance Research/JFS 2021 Mexico paper](https://ideas.repec.org/a/eee/finsta/v55y2021ics157230892100053x.html)
- **Belgium B2B (NBB)**: a firm-to-firm dataset built from VAT client listings, covering non-financial corporations 2002-2021. Access is limited to NBB staff because the data are confidential. External projects may need NBB co-authorship and approval by a selection committee — [NBB WP 444](https://www.nbb.be/doc/ts/publications/wp/wp444en.pdf); [NBB available datasets](https://www.nbb.be/en/publications-and-research/research-cooperation/mirdh/available-datasets)
- **FactSet Revere Supply Chain Relationships** on WRDS: covers 2003 to present, customer/supplier/partner/competitor relations with 13 sub-types. Requires an institutional WRDS subscription; WRDS has offered a free trial subset — [WRDS FactSet](https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/factset/); [HBS library](https://www.library.hbs.edu/databases-cases-and-more/datasets/factset-revere-supply-chain-relationships); [UT library](https://guides.lib.utexas.edu/BRC/WRDS)
- **Compustat Customer Segment** files have been used for supply-chain networks. A 2023 Journal of Supply Chain Management critique warns of "nontrivial biases and errors" in studies using these databases — [Culot et al. 2023](https://aisberg.unibg.it/retrieve/feb7d131-dd35-495c-af6f-76e4fb3f3baa/Culot%20et%20al.%2c%202023.pdf)
- An OECD study (IMF Statistical Forum 2025) used VAT transaction data to study supply chains in OECD countries — [IMF Stats Forum 2025, Palmou](https://www.imf.org/-/media/files/news/seminars/2025/13th-stats-forum/session-2-c-palmou-understanding-supply-chains-in-oecd-countries-from-vat-transaction-data.pdf)

### Inferences
- For an individual researcher, the only free "payments" flow data are aggregates. TARGET balances make a clean monthly, zero-sum, node-level (country) net-flow series and are well suited to a fluid model: they are cumulative net intra-euro-area payment imbalances and spiked in 2011-12 and 2020-22.
- **[unverified background]** SWIFT publishes only RMB Tracker / currency-share aggregates, not bilateral country-to-country flows. The Fed publishes Fedwire Funds and Securities volume/value statistics (quarterly/annual aggregates, no counterparties). The BIS CPMI "Red Book" statistics give annual country-level payment system aggregates. Japan's TSR and Teikoku Databank firm-network data are commercial and accessed via RIETI/academic agreements. Ecuador's (SRI) and Hungary's VAT networks were used in published papers by researchers with agreements with the tax authority; no public access.
- Practical consequence: at the firm level, a model can only be tested against public data in aggregate form (sector x region, from MRIO), unless the user gets a WRDS seat.

### Gaps
- Ecuador SRI, Hungary and Japan TSR access terms were not found this session.
- Fedwire public statistics and the CPMI Red Book download were not checked.
- Brazilian interbank data access: only a Central Bank of Brazil working paper pointer was found.

---

## 4. Prices and returns per node ("pressure" variables)

### Takeaway
The free node-level "pressure" variable most useful for advanced economies is the JST Macrohistory database (18 countries, annual since 1870, with house prices, credit, and returns on equity, housing, bonds and bills; CC BY-NC-SA 4.0). Monthly and quarterly cross-country rate and price series come from central-bank portals (ECB, BIS, Fed) but were not verified this session.

### Cited Findings
- JST Macrohistory Release 6: 18 advanced economies (Ireland added), annual since 1870, 48 variables. Includes a house price index (1990=100), credit to the non-financial private sector (mortgage, household, business), total returns, capital gains and yields on equities, housing and government bonds, and bill rates (nominal, local currency). Licence CC BY-NC-SA 4.0, with commercial data vendors barred from integrating it. Formats are Stata and Excel; the R6 documentation is dated 2022 — [macrohistory.net database](https://www.macrohistory.net/database/); [NBER JST page](https://www.nber.org/research/data/jorda-schularick-taylor-macrohistory)
- ECB QSA and BIS LBS (above) also give interest-bearing positions per sector and country, and these can be combined with rate data.

### Inferences
- **[unverified background]** Free sources for pressure series: BIS residential property prices (about 60 countries, quarterly) and BIS policy rates and credit-to-GDP gaps; OECD house prices; ECB MFI interest rate statistics by country (monthly); FRED (US regional house prices, FHFA by state/MSA, regional CPI); Eurostat HICP and house price index by country; Eurostat price level indices (PPP) for regional price differences. Sector returns per country can come from Kenneth French's free industry portfolios (US and international) and MSCI sector indices (paid).
- In a fluid analogy, interest-rate differentials between nodes (for example BIS LBS flows against rate gaps) and house-price growth make natural pressure-gradient variables. TARGET balances give the matching flux.

### Gaps
- BIS property price, credit gap, OECD and FRED terms and coverage were not verified in this session; check before citing.

---

## 5. Crisis/anomaly labels

### Takeaway
Free label sets exist at the country-year level. Laeven–Valencia (systemic banking crises, updated through 2025 in IMF WP/26/94, May 2026, 164 episodes from 1970-2025) is the broadest. JST (18 advanced economies since 1870, crisis dummy) and ESRB/ECB (EU plus Norway, updated Dec 2023) are best for Europe and long-run work. None is at a higher frequency than monthly or quarterly start dates, so evaluating alarms should use event windows.

### Cited Findings
- Laeven & Valencia, IMF WP/26/94 (May 2026): updates the database through 2025 with the same definition. It adds 13 new episodes since the 2020 edition, for a total of 164 systemic banking crises, including borderline cases (Nicaragua 2018, Vietnam 2022, Sri Lanka 2023), over 1970-2025. The 2023 US regional bank failures and Credit Suisse did not meet the definition — [IMF WP/26/94](https://www.imf.org/-/media/files/publications/wp/2026/english/wpiea2026094-source-pdf.pdf); [RePEc](https://ideas.repec.org/p/imf/imfwpa/2026-094.html). (Figures come from partial text; check the full PDF.)
- The previous edition covered 151 systemic banking crises over 1970-2017 — [IMF WP/18/206](https://www.imf.org/en/publications/wp/issues/2018/09/14/systemic-banking-crises-revisited-46232/index.md)
- ESRB/ECB European financial crises database (Lo Duca et al. 2017, ECB OP 194 / ESRB OP 13): combines a financial stress index with expert judgement from national authorities, covering EU plus Norway. The last update was Dec 2023 per the ESRB page, though the downloadable xlsx is named fcdb20220120 — [ESRB crises database](https://www.esrb.europa.eu/pub/financial-crises/html/index.fr.html); [ECB OP 194](https://www.ecb.europa.eu/pub/pdf/scpops/ecb.op194.en.pdf)
- JST includes a 0/1 systemic financial crisis dummy (CC BY-NC-SA 4.0) — [macrohistory.net](https://www.macrohistory.net/database/)

### Inferences
- **[unverified background]** Reinhart–Rogoff "This Time Is Different" crisis data (banking, currency, inflation, debt, stock-market crashes, about 70 countries, 1800-2010s) are freely downloadable from Carmen Reinhart's website as Excel files. Updates are irregular, and the dating differs from Laeven–Valencia, so label disagreement between sources is itself a useful robustness test.
- Crisis start years are annual, so a fluid model producing monthly alarms must be scored at country-year level, for example as an AUROC of the signal in the 1-3 years before onset, the standard approach in early-warning work.

### Gaps
- Whether a downloadable Excel for the 2026 Laeven–Valencia update exists (earlier editions had one) was not confirmed.
- Current version and URL of the Reinhart–Rogoff files were not checked.

---

## 6. Overall ranking for a network-flow model judged against real data, and usability by an individual researcher

### Takeaway
For a solo researcher building a blog-scale fluid experiment, the best set is: (1) OECD ICIO or FIGARO for sector x country goods flows; (2) BIS LBS for quarterly bank-credit flows between countries; (3) Fed Z.1 matrices/FWTW or ECB QSA for sector-to-sector money flows inside one economy; (4) TARGET balances as a monthly zero-sum net-flow test series; (5) BACI for bilateral goods. Use JST plus Laeven–Valencia and ESRB as labels. All of these are free. Anything firm-level or transaction-level is restricted or paid.

### Cited Findings
(See sections 1-5 for sources per row.) Summary table: F = free download usable by an individual; R = registration or academic-only; P = paid; C = confidential or restricted.

| Rank | Dataset | Nodes → flow | Unit | Coverage | Freq. | Lag | Access / licence | Format | Main quality issues |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Fed Z.1 matrices + EFA from-whom-to-whom | US sectors (about 30) x instruments; issuer → holder | USD flows and levels | US, from 1946 (many series) | Q | about 10 wks | F, public domain | CSV/DDP, HTML | FWTW relies partly on proportionality assumptions; statistical discrepancies |
| 2 | BIS LBS (+CBS) | reporting country/bank → counterparty country | USD positions; FX-adjusted flows | about 48 reporters, 200+ counterparties; bilateral public for 31 | Q | about 4 mo | F, BIS terms | data.bis.org CSV/SDMX API | confidential cells; stocks only, flows via FX adjustment; offshore centres |
| 3 | OECD ICIO 2025 / TiVA | country-industry → country-industry/final demand | USD mn, current prices (+PYP) | 80 economies+RoW, 1995-2022 (PYP to 2024) | A | about 3 yr | F (OECD terms) | CSV/zip, Data Explorer | RoW balancing, proportionality, re-exports |
| 4 | Eurostat FIGARO (+REG, NAM) | EU+partners country-industry; NUTS (REG, 10 ind.) | EUR mn | EU27 + main partners | A | about 2 yr (T-2 projections) | F (Eurostat reuse, attribution) | Eurostat DB/SDMX, CSV | projected latest year; FIGARO-REG coarse |
| 5 | ECB QSA (who-to-whom) | euro-area sectors → counterpart sectors, RoW | EUR | Euro area + member states, about 1999 onward | Q | about 3-4 mo | F (ECB reuse) | ECB Data Portal, SDMX API | discrepancies vs BoP; counterpart detail incomplete for some instruments |
| 6 | ECB TARGET balances | NCB (country) net position vs ECB | EUR | Euro-area NCBs, 2001/2008 onward | M | 1 mo | F | ECB portal CSV | net stock only; reflects ECB policy, not only private flows |
| 7 | CEPII BACI | exporter → importer by HS6 | USD thousand, tonnes | about 200 countries, 1995 onward (HS92) | A | about 1-2 yr | F, Etalab 2.0 | CSV | mirror reconciliation; unit values noisy |
| 8 | IMF PIP (ex-CPIS) | holder country → issuer country, equity/debt | USD | about 80 reporters | Semiannual | about 9 mo | F (IMF terms) | data.imf.org, SDMX API | stocks; valuation; custodial/offshore bias; China missing as reporter |
| 9 | IMF DIP (ex-CDIS) | investor country → host country, FDI positions | USD | about 110 reporters | A | about 12 mo | F | data.imf.org | SPE/conduit distortion; stocks |
| 10 | WIOD 2016 | 43 countries+RoW x 56 sectors | USD mn | 2000-2014 | A | frozen | F (cite) | Excel/R/Stata | stale; env. accounts from 2013 |
| 11 | ADB MRIO | 62/72 economies+RoW x 35 sectors | USD mn | 2000-2023; revised 2018-23 | A | about 1-2 yr | F (ADB terms) | Excel | break at 2018; 72 vs 74 conflict |
| 12 | EXIOBASE 3.9.6 | 44 countries+5 RoW x 163 industries/200 products | EUR mn + physical/env. | 1995-2022 (2020 latest recommended) | A | about 4-5 yr | F non-commercial (custom CC-BY-SA-NC) | Zenodo txt/zip, pymrio | nowcast years; licence change |
| 13 | Eora | about 190 countries, variable sectors | USD k | 1990 onward | A | varies | R: free academic only; 200-point republish cap | text/zip | heavy estimation in small economies; pricing pages conflict |
| 14 | UN Comtrade | reporter → partner, HS6 | USD, kg | about 200 countries, 1962 onward | A/M | months | R free (500 calls/day, 100k rows/call); bulk P | API, CSV | asymmetric mirror flows; use BACI instead |
| 15 | IMF IMTS (ex-DOTS) | country → partner goods | USD | about 190 countries | M/Q/A | months | F | data.imf.org | estimates for non-reporters |
| 16 | JST Macrohistory R6 | node attributes (credit, house prices, returns, crisis dummy) | various | 18 AEs, 1870 onward | A | static since about 2022 | F, CC BY-NC-SA 4.0 | Stata/Excel | annual; advanced economies only |
| 17 | Laeven–Valencia (WP/26/94) | crisis labels | dates | global, 1970-2025, 164 episodes | event/year | — | F | PDF/Excel (check) | definitional; annual dating |
| 18 | ESRB/ECB crises DB | crisis labels | dates | EU+NO | event (quarter/month) | updated Dec 2023 | F | xlsx | expert-judgement based |
| 19 | AnaCredit (via BELab etc.) | bank → firm loans | EUR, loan level | Spain 2018-2025 (BELab); euro area | M | about 1 yr | C: approved project, remote access | secure environment | not usable for a casual blog project |
| 20 | FactSet Revere / Compustat segments | firm → firm customer/supplier links | link (+% revenue sometimes) | global listed firms, 2003 onward | event/daily | — | P (WRDS institutional) | WRDS SQL | listed-firm bias, missing weights (critique 2023) |
| 21 | NBB Belgian B2B VAT, e-MID, Banxico, Brazil interbank | firm ↔ firm, bank ↔ bank | EUR/MXN/BRL | national | A/daily | — | C: staff or co-author only | — | not obtainable by individuals |

### Inferences
- Ranking logic: highest rank goes to data that (a) are genuine origin→destination flows rather than node totals, (b) close an accounting identity so conservation can be tested, (c) have quarterly or better frequency to judge dynamics, and (d) are free. Fed Z.1 and BIS LBS meet all four. MRIOs meet (a) and (b) but are annual and lagged. TARGET balances meet (b), (c) and (d) but are net per node, not bilateral.
- A credible minimal test design for the project: fit pipe coefficients on ICIO/FIGARO (structure), drive dynamics with BIS LBS and Z.1/QSA quarterly flows, use rate differentials and house prices as pressure, and score alarms against Laeven–Valencia, ESRB and JST crisis dates. Every input is free and can be scripted (BIS, ECB, IMF and Eurostat all have SDMX APIs; pymrio downloads OECD ICIO, EXIOBASE and Eora).
- Licence caution for a public blog: JST (NC-SA), EXIOBASE 3.9 (custom NC) and Eora (200-point cap) limit republishing raw data. BACI (Etalab), Fed (public domain), and BIS/ECB/OECD/IMF data (attribution) are safer to chart and redistribute.

### Gaps
- Release lags in the table for QSA, PIP, DIP and Z.1 are approximate. Only the BIS and PIP lags were directly confirmed this session.
- Coverage counts marked "about" (BIS reporters, PIP reporters, BACI countries, EXIOBASE sector counts, Eora countries) are from general knowledge and were not re-verified.
