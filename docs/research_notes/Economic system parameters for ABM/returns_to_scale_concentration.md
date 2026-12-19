# Returns to firm size, concentration and monopoly in agent-based models: mechanisms, functional forms and empirical checks

Target model (for the inference sections): agents are people; a firm is an owner with employees; each employee produces goods each month; one good; local markets on a graph clear monthly at price = spending / goods; firm revenue is shared in proportion to goods sold; currently constant returns (1 unit per worker per month).

Source note: the Axtell numbers below come from the full PDFs (the 2016 AAMAS paper and the 1999 Brookings working paper), converted to text and read directly. The merger-guideline numbers come from the 2023 Merger Guidelines PDF, the Gabaix formulas from the NBER working-paper PDF of his 2009 survey, and the business-dynamics numbers from the Decker et al. (2014) JEP PDF. Items marked "(search snippet)" were seen only in search-result summaries and were not read in the primary text.

## 1. Axtell's agent-based model of firms: production function, parameters, resulting distributions

### Takeaway
In Axtell's model, team output is O(E) = aE + bE^β with β > 1, where E is the sum of members' efforts. Agents have Cobb-Douglas utility over an equal share of output and leisure, so each agent's incentive to work weakens as the team grows: large firms suffer free riding and lose members. The result is a stationary, near-Zipf firm-size distribution (the 2016 model is calibrated to the US value α ≈ 1.06). Log growth rates are Laplace-like, growth-rate volatility falls with size as S^-κ (κ ≈ 0.05 in the 2016 model), and returns are roughly constant in aggregate even though they are increasing at the micro level.

### Cited Findings
**Production and preferences (Axtell 2016, AAMAS, "120 Million Agents Self-Organize into 6 Million Firms", which summarises the 2013 "Endogenous Firm Dynamics" model)** — [AAMAS 2016 PDF](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- Agent i has endowment ω_i > 0 and chooses effort e_i ∈ [0, ω_i]. Firm effort is E = Σ e_i, and output is "O(E) = aE + bE^β, β > 1", with no capital, following Hopenhayn. "For b > 0 there are increasing returns to effort." — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- Utility is Cobb-Douglas in income and leisure: U_i(e_i) = (O(e_i + E_~i)/n)^θ_i · (ω_i − e_i)^(1−θ_i), where n is team size and E_~i is the effort of the other members. Output is "sold for unit price and each agent receives an O/N share". (The text extraction garbled the formula; its structure is reconstructed from the surrounding text, which says the first term is the share of output and the second is leisure.) — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- Analytical results: the optimal effort e* does not depend on n but falls monotonically as E_~i rises. For each θ_i there is a level of E_~i beyond which the agent puts in zero effort. Under constant returns, e* falls linearly in E_~i with slope θ_i − 1. Proposition 1: the Nash equilibrium exists and is unique. Proposition 2: some effort profiles Pareto-dominate the Nash equilibrium but are not individually rational. Proposition 3: "Nash equilibria are dynamically unstable for sufficiently large group size." — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- 2016 base case (Table 1): |A| = 120,000,000 agents; a ~ U[0, 1/2]; b ~ U[3/4, 5/4]; β ~ U[3/2, 2]; θ ~ U[0, 1]; ω = 1; equal-share compensation; social network of ν ~ U[2, 6] random contacts; 4% of agents (4.8 M) activated per period; one period = one month; initial condition: all agents in singleton firms. Firm-level parameters are drawn once, when the firm is created. — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- Decision rule: an activated agent computes its optimal effort and utility in (a) its current firm, (b) a new start-up of its own, and (c) each firm in its social network, then picks the option with the highest utility. All output is distributed every period. — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- 2016 results:
  - About 6 M firms emerge, so mean firm size is about 20, matching the US. The modal firm size is 1 and the median is 3–4, also matching the US.
  - Sizes are approximately Pareto, Pr(S ≥ s) = (s0/s)^α, with US data fit by α ≈ 1.06.
  - About 100K start-ups with employees per month, matching the US. Exits are more volatile than entries.
  - Job-to-job switching is just over 3 M per month. Job destruction is about 4x more volatile than job creation.
  - ln(output) scales with ln(size) with slope "very nearly 1", so returns are constant at the aggregate level despite micro-level increasing returns. The paper's explanation: high-productivity firms grow by adding agents who work less hard than incumbents.
  - Mean firm lifetime and its standard deviation are 14–15 years. Firm ages are better fit by a Weibull than by an exponential distribution, and survival rises with age.
  - The standard deviation of log growth falls with size as S^-κ. The model gives κ = 0.054 ± 0.010, against 0.16 ± 0.03 (Stanley et al., Compustat) and about 0.06 (Perline et al., all US establishments).

  — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- Growth rates: log growth g = ln(S_{t+1}/S_t) is fit by the Subbotin (exponential-power) density ∝ exp(−|g−ḡ|^η / (η σ^η)) (form garbled in extraction; η = 2 is Gaussian, η = 1 is Laplace). Perline et al. find η ≈ 0.60 for US establishments of size 32–63, with η lower for smaller and higher for larger size classes. Axtell lists 9 stylised facts about growth (A–I):
  - (A) growth rates depend on size, so "Gibrat's law is false";
  - (B) mode(g) ≈ 0;
  - (C) decline is more variable than growth, so the distribution is asymmetric;
  - (D) variance falls with size;
  - (E) mean growth ≈ 0;
  - (F) mean growth falls with size (positive for small firms, negative for large);
  - (G) mean growth falls with age;
  - (H) mean growth rises with size, controlling for age;
  - (I) variance falls with age.

  The model reproduces these, and in it "young firms grow the most with minor contribution from small firms". — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- Other outputs: wages (= output per worker) are roughly exponentially distributed and show little wage–size effect. Job tenure is roughly exponential (US: median just over 4 years, mean about 8.5 years). The degree distribution of the labour-flow network matches Finnish and Mexican data. — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)

**Original model (Axtell 1999, Brookings CSED WP 3)** — [Brookings PDF](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- Base case (Table 2): A = 1,000 agents; a = 1; b = 1; β = 2; θ ~ U[0, 1]; equal shares; ν = 2 neighbours; random activation; all agents start as singletons. Average firm size is about 4. — [Brookings 1999](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- Mechanism (abstract): "As a firm becomes large, agents have little incentive to supply effort ... This gives rise to free riders. As free riding becomes commonplace in a large firm, agents migrate to other firms and the large firm declines." Log growth rates are Laplace-distributed, and the growth-rate standard deviation decreases with size. — [Brookings 1999](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- Size PMF fit: p(s) ∝ s^-2.28 (adj. R² = 0.99), so µ = 1.28 in the CCDF exponent. The paper compares this with Simon and Ijiri's µ = 1.23 for US firms around 1955 and 1.11 for British firms. — [Brookings 1999](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- Sensitivity to β (Table 3; γ is the scaling exponent of growth-rate s.d. on size):

  | β | µ | γ |
  |---|---|---|
  | 1.7 | 2.06 | 0.238 |
  | 1.8 | 1.62 | 0.237 |
  | 1.9 | 1.32 | 0.204 |
  | 2.0 | 1.28 | 0.174 |
  | 2.1 | 0.95 | 0.173 |
  | U[1.7, 2.1] | 1.12 | 0.203 |

  For β < 1.7 the distribution is too concave to fit a power law. For β > 2.1 very large firms hit computational limits. Average firm size rises with β. — [Brookings 1999](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- Sensitivity to b (Table 4, β = 2): b = 0.50 gives µ = 2.09; 0.75 gives 1.33; 1.00 gives 1.28; 1.25 gives 0.91; 1.50 gives 0.53. b = 0 is constant returns, which gives "no advantages to be had from agents forming firms". — [Brookings 1999](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- Robustness: results do not change from 1,000 up to 100,000+ agents, with uniform versus random activation, or with different initial conditions. If agents choose firms at random, or choose effort at random, "firms greater than 9 or 10 are rarely observed", so no power law appears. — [Brookings 1999](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- The β = 2 special case, O = aE + bE², is also used in a third-party reimplementation. — [raster ABM firms](https://replikativ.github.io/raster/raster.abm_firms.html) (search snippet)

**Axtell 2001, Science**
- In US Census data (1997, about 5.5 M firms), the probability that a firm is larger than s is about ∝ s^-1. An OLS fit of the log-frequency gives slope 2.059 (s.e. 0.054, R² = 0.992), so ζ = 1.059. — [Gabaix 2009 survey, Fig. 2, citing Axtell 2001](https://nber.org/papers/w14299); [Axtell 2001 PDF (Tesfatsion archive)](https://faculty.sites.iastate.edu/tesfatsi/archive/tesfatsi/USFirmSizesAreZipfDistributed.RAxtell2001.pdf)
- Secondary sources report Axtell's estimates spanning about 0.996–1.059 across specifications, with s.e. 0.054–0.064, and say the result holds when zero-employee firms are included. — [IMF WP 10/109](https://www.imf.org/external/pubs/ft/wp/2010/wp10109.pdf) (search snippet)

### Inferences
- Sign caveat: Axtell writes that stronger increasing returns make µ "increase (become less negative)", but the tabulated µ falls as β rises. With µ read as the magnitude of the CCDF slope, stronger increasing returns (higher β or b) give a flatter tail and bigger firms. In the target model the equivalent dial is the exponent on team size.
- The key mechanism is *increasing returns + equal (or proportional) sharing + unobservable effort*. Increasing returns attract members; free riding caps firm size. In the target model workers produce a fixed one unit per month, so effort is not chosen and there is no free-riding brake. Adding increasing returns alone (e.g. output = a·n + b·n^β) would make the largest firm keep growing, an obvious path to monopoly, unless some counterforce is added: endogenous effort, owner-side diminishing returns (span of control), congestion in local markets, or exit and entry.
- Calibration hint: Axtell needed mean b ≈ 1 with β ∈ [1.5, 2] and a ∈ [0, 0.5] (2016), or a = b = 1, β = 2 (1999), to get a tail exponent near 1. With effort normalised to ω = 1 per agent, these settings imply very strong micro increasing returns. Those returns are offset in equilibrium by low effort in big teams, so aggregate returns stay near constant.

### Gaps
- I did not read the 2013 SSRN/working-paper version ("Endogenous Firm Dynamics and Labor Flows via Heterogeneous Agents") directly. The 2016 AAMAS paper appears to describe the same model, but parameter differences between the versions are unverified.
- The exact utility equation was garbled in the PDF text extraction. The structure (share of output)^θ (leisure)^(1−θ) is reconstructed from the paper's text.

## 2. Gibrat's law, Simon/Yule, Gabaix, Luttmer; empirical size and growth-rate distributions

### Takeaway
By employment, US firm sizes follow Zipf's law (CCDF exponent ζ ≈ 1.06). Random proportional growth plus a small friction (a reflecting lower barrier, entry and exit, or Simon-style entry of new units) gives a Pareto tail with exponent ζ = 1/(1 − S_min/mean S), just above 1. Log growth rates are tent-shaped (Laplace), and their s.d. falls with size as roughly S^-1/6 in Compustat data, or more weakly (about S^-0.06) for all US establishments.

### Cited Findings
- Random growth with a reflecting barrier: if the normalised log size has drift g and variance v² above S_min, then ζ = 1 − 2g/v² (Gabaix eq. 15), and finite mean size needs ζ > 1, so g < 0. The steady state is P(S > x) = (x/S_min)^-ζ (eq. 16). — [Gabaix 2009, "Power Laws in Economics and Finance", NBER w14299](https://nber.org/papers/w14299)
- Why ζ is near 1: mean size S̄ = ζ S_min/(ζ − 1), so ζ = 1/(1 − S_min/S̄) (eq. 17). As S_min/S̄ → 0 the exponent tends to 1, but it always stays above 1. — [Gabaix 2009](https://nber.org/papers/w14299)
- Size-dependent drift or volatility gives the local exponent ζ(S) = 1 − 2 g(S)/v²(S) + (S/v²(S)) ∂v²(S)/∂S (eq. 26). This equals 1 under Gibrat's law (g(S) = 0 and v independent of S). — [Gabaix 2009](https://nber.org/papers/w14299)
- Death and rebirth instead of a barrier: units die at Poisson rate δ and are reborn at S*. This also gives a stationary Pareto tail. — [Gabaix 2009](https://nber.org/papers/w14299)
- Simon (1955), following Yule: each period a new unit of mass arrives. With probability π it forms a new entity; otherwise it joins an existing entity with probability proportional to that entity's size (preferential attachment). This gives a power law with ζ = 1/(1 − π), so a small π gives Zipf. Gabaix's objection is that the model implies the number of entities grows faster than existing ones, which is empirically implausible. Steindl's model gives ζ = ν/γ, where ν is the birth rate of new units and γ the growth rate of existing ones. — [Gabaix 2009](https://nber.org/papers/w14299)
- Empirical firm sizes: Zipf holds for firms measured by employees, assets or market capitalisation in the US (Axtell 2001; Luttmer 2007; Gabaix & Landier 2008), Europe (Fujiwara et al. 2004) and Japan (Okuyama et al. 1999). There are deviations for very small firms (integer effects) and very large firms (possibly antitrust). — [Gabaix 2009](https://nber.org/papers/w14299)
- Luttmer (2007): firms receive idiosyncratic productivity shocks and exit when they become too unproductive, which endogenises the lower barrier. As imitation costs become small, the power-law exponent tends to 1. — [Gabaix 2009](https://nber.org/papers/w14299). A secondary source adds that the tail index is just above 1 when the gap between entrant and incumbent productivity growth is small, and that entrants copy a scaled-down version of incumbent technology. — [Keio/IES micro paper](https://ies.keio.ac.jp/upload/20160722micropaper.pdf) (search snippet)
- Gibrat within Compustat: Amaral et al. (1997) find that mean growth and exit probability are uncorrelated with size, but volatility decays with size, approximately as S^-1/6, confirming Stanley et al. (1996). Gabaix warns this may not hold in the full population because of Compustat selection. — [Gabaix 2009](https://nber.org/papers/w14299)
- Stanley et al. (1996), Nature 379:804–806, "Scaling behaviour in the growth of companies": all publicly traded US manufacturing firms, 1975–1991. For firms of similar size, the distribution of log growth rates is exponential (tent-shaped, i.e. Laplace), and its width depends on size. — [Bar-Ilan record](https://cris.biu.ac.il/en/publications/scaling-behaviour-in-the-growth-of-companies/); [Amaral et al. 1997 J. Phys. I](https://amaral.northwestern.edu/media/publication_pdfs/Amaral-1997-J.Phys.I-7-621.pdf) (search snippet)
- Growth-rate s.d. scaling σ(S) ∝ S^-κ, with three estimates:
  - κ ≈ 0.16 ± 0.03 (Stanley et al., Compustat);
  - κ ≈ 0.06 (Perline et al., all US establishments);
  - κ = 0.054 ± 0.010 in the Axtell model.

  κ = 1/2 would mean independent sub-units. — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- Bottazzi and Secchi give theoretical reasons for η ≈ 1 (Laplace), from a central-limit theorem for geometrically distributed sums. Schwarzkopf argues g is Lévy-stable. — [AAMAS 2016, fn. 13](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)

### Inferences
- For the target model, a Simon-type mechanism is the cheapest way to get Zipf: new workers or job-switchers join an existing firm with probability ∝ its size (e.g. hiring through employees' social contacts) and found a new firm with small probability π. Then ζ ≈ 1/(1 − π); for example, π = 0.05 gives ζ ≈ 1.05. Checking this needs a stable population; the Gabaix critique applies when the population is not growing.
- A Gibrat test is cheap to run in simulation. Regress ln(S_{t+12}/S_t) on ln S_t, and its absolute residual on ln S_t, for annual growth. Targets: slope of the mean ≈ 0 or slightly negative, and slope of the log s.d. ≈ −0.06 to −0.16.

### Gaps
- I did not fetch Stanley et al. (1996) itself. The precise width-scaling exponent printed in the Nature paper (often quoted as β ≈ 0.15) is attested here only through Axtell's and Gabaix's summaries.
- Luttmer's own exponent formula was not retrieved.

## 3. Empirical returns to scale and productivity–size relationships

### Takeaway
Industry-level estimates put the typical US industry close to constant returns, possibly slightly decreasing. Apparent increasing returns tend to appear with value-added specifications or at higher aggregation. Within industries, productivity dispersion is large: in the typical 4-digit manufacturing industry the 90th-percentile plant has about 1.92x the TFP of the 10th-percentile plant.

### Cited Findings
- Basu & Fernald (1997, JPE 105(2):249–283): "a typical two-digit U.S. industry" appears close to constant returns to scale, with estimates rising at higher levels of aggregation. The authors attribute the puzzles to aggregation over heterogeneous firms. — [EconPapers abstract](https://econpapers.repec.org/RePEc:ucp:jpolec:v:105:y:1997:i:2:p:249-83) (search snippet)
- Working-paper version: the typical industry has "constant or slightly decreasing returns". — [Fed IFDP 1995](https://www.federalreserve.gov/econres/ifdp/returns-to-scale-in-us-production-estimates-and-implications.htm) (search snippet)
- Basu & Fernald (1994): gross-output estimates are near constant returns, while value-added estimates suggest increasing returns. They argue value-added estimates are misleading under imperfect competition. — [Fed IFDP 1994 "Constant returns and small markups in US manufacturing"](https://www.federalreserve.gov/econres/ifdp/constant-returns-and-small-markups-in-us-manufacturing.htm) (search snippet)
- Ho & Ruzic (2021): markups and returns to scale vary by industry over 1977–2007. — [HU Berlin seminar PDF](https://www.wiwi.hu-berlin.de/de/professuren/vwl/wtm2/seminar-schumpeter/hr_productivity_misallocation_202104.pdf) (search snippet)
- Productivity dispersion (Syverson 2011, JEL 49(2), drawing on Syverson 2004): in US 4-digit SIC manufacturing, the average 90–10 log TFP gap is 0.651, a 1.92:1 ratio. Quantity-based TFP is more dispersed than revenue-based TFP. — [NBER w15712](https://www.nber.org/system/files/working_papers/w15712/w15712.pdf) (search snippet)
- A 2024 Booth presentation describes the US 90–10 TFP ratio as 2:1 or higher, about 3:1 in China and about 5:1 in India. — [Syverson BFI slides](https://bfi.uchicago.edu/wp-content/uploads/2024/07/1-Chad-Syverson.pdf) (search snippet)
- Syverson (2004): interquartile TFP ratios of about 1.34 to 1.56, depending on the measure; greater product substitutability means less dispersion. — [Syverson 2004](https://gwern.net/doc/economics/2004-syverson.pdf) (search snippet)
- Productivity and selection: in US manufacturing 1980–2011, a plant at the 90th productivity percentile has an exit probability 4 percentage points lower than one at the 10th. The average annual exit rate for manufacturing establishments is 8%. Conditional on survival and initial size, the 90th-percentile plant grows 3 percentage points faster (Foster, Grim and Haltiwanger 2013). — [Decker, Haltiwanger, Jarmin & Miranda 2014, JEP](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/JEP_DHJM.pdf)
- Net entry contributes 35% (quantity-based TFP) or 24% (revenue-based TFP) of industry productivity growth in the studies Decker et al. cite. — [Decker et al. 2014](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/JEP_DHJM.pdf)
- In Axtell's model, firm ln(output) vs ln(size) has slope ≈ 1. The paper cites Basu & Fernald for near-constant aggregate returns in US data. — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)

### Inferences
- A defensible empirical range for the target model's scale exponent (output ∝ n^ρ) is ρ ∈ [0.95, 1.05], centred on 1. Strong micro increasing returns, as in Axtell, are only defensible if a counterforce keeps the cross-sectional slope of ln(output) on ln(size) near 1. That slope is the empirical check to report.
- The target model has no productivity heterogeneity: everyone makes 1 unit per month. To match a 90–10 TFP ratio near 2, give firms (owners) a multiplicative productivity A_f, for example lognormal with σ_lnA chosen so the 90–10 log gap ≈ 0.65. For a normal, 0.65 = 2·1.2816·σ, so σ ≈ 0.25. This is my calculation, not a sourced parameter.

### Gaps
- I did not retrieve exact tabulated returns-to-scale coefficients by industry (e.g. Basu–Fernald's point estimates, or Burnside's). Only the qualitative "close to 1" finding is sourced.
- No source was retrieved for a quantitative productivity–size elasticity.

## 4. Concentration measures and thresholds; measuring concentration in ABMs

### Takeaway
The HHI is the sum of squared market shares, in percent, so it ranges up to 10,000. The 2023 US Merger Guidelines call markets with HHI > 1,800 "highly concentrated", and treat a change of more than 100 points as significant. They do not define "unconcentrated" bands. The 1,000 / 1,800 bands come from the 1982 guidelines, which the 2023 guidelines say they "returned to".

### Cited Findings
- 2023 Merger Guidelines (DOJ & FTC), Guideline 1: the HHI "is defined as the sum of the squares of the market shares"; it "reach[es] 10,000 in a market with a single firm". "Markets with an HHI greater than 1,800 are highly concentrated, and a change of more than 100 points is a significant increase." A merger that creates or further consolidates a highly concentrated market with ΔHHI > 100 is presumed to substantially lessen competition. A merged firm with a share over 30% plus ΔHHI > 100 is also presumed unlawful. The presumption can be rebutted. — [2023 Merger Guidelines PDF](https://www.justice.gov/d9/2023-12/2023%20Merger%20Guidelines.pdf)
- Worked numbers from the guidelines: five equal firms give HHI = 2,000; six equal firms give 1,667. A merger of firms with shares a and b gives ΔHHI = 2ab; for example, 20% and 5% give 200. — [2023 Merger Guidelines](https://www.justice.gov/d9/2023-12/2023%20Merger%20Guidelines.pdf)
- History (fn. 15): the 1982 guidelines called HHI above 1,000 concentrated, 1,000–1,800 "moderately concentrated" and above 1,800 "highly concentrated", with a 100-point increase as "significant". These thresholds were kept until 2010, when they were raised. The 2023 agencies "consider the original HHI thresholds to better reflect both the law and the risks" and "returned to those thresholds". Guideline 4 (potential entry) cites "A concentrated market is one with an HHI greater than 1,000". — [2023 Merger Guidelines](https://www.justice.gov/d9/2023-12/2023%20Merger%20Guidelines.pdf)
- The agencies may instead count the number of significant competitors, which is useful when there is a share gap between leaders and small rivals. — [2023 Merger Guidelines, fn. 12](https://www.justice.gov/d9/2023-12/2023%20Merger%20Guidelines.pdf)
- K+S-type ABMs report "indicators of industrial structures" among the micro and meso facts they match. — [Dosi et al. 2010 / LEM](https://www.lem.sssup.it/paper_seminars/budapest/dosi.pdf) (search snippet)

### Inferences
- The question's framing of "unconcentrated below 1,000" is the 1982 banding (concentrated above 1,000). The 2023 text itself only states >1,800 (highly concentrated) and >1,000 (concentrated, in the entry section). The notes should say that rather than attribute an "unconcentrated" label to 2023.
- For the target model: compute the HHI per local market (graph node or neighbourhood) each month from goods-sold shares, s_f = q_f / Σq. HHI = 10,000·Σ s_f². Also report CR4 = sum of the top 4 shares, the share of the largest firm, and the economy-wide top-1% employment share.
  - Useful benchmark: with N equal firms, HHI = 10,000/N.
  - So the 1,800 threshold corresponds to about 5.6 equal competitors, and 1,000 to 10.
  - In Axtell-type Zipf economies with millions of firms, the national HHI is tiny. Concentration is meaningful only at the level of local markets, which suits the graph-market design.
- Track the time series of the HHI's mean and 90th percentile across local markets, plus the turnover of the market leader. Persistence of leadership distinguishes durable monopoly from Schumpeterian churn.

### Gaps
- I found no source documenting a standard ABM protocol for tracking HHI over time. The K+S papers mention industrial-structure indicators but the specific metric was not retrieved.
- Whether the 2023 guidelines remain in force after 2025 was not checked.

## 5. Mechanisms producing concentration or monopoly in ABMs, and counter-mechanisms; entry barriers

### Takeaway
Concentrating forces in the sourced literature include:
- increasing returns in team production (Axtell);
- proportional attachment of new members to large units (Simon/Yule);
- replicator dynamics, where competitive firms gain share (K+S);
- firm-specific productivity shocks with selection (Luttmer).

Deconcentrating forces include:
- free riding / incentive dilution in large teams (Axtell);
- entry of new units (Simon's π, Luttmer's imitation);
- forced exit of firms with near-zero share or negative net worth, with replacement entrants (K+S);
- antitrust structural presumptions (HHI > 1,800 & ΔHHI > 100; share > 30%).

### Cited Findings
- Axtell: increasing returns make teams attractive. Equal sharing makes effort in large teams individually irrational ("free riders"), so big firms lose members and decline. Purposive job choice is essential: random job choice or random effort gives no large firms. — [Brookings 1999](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- Axtell: the strength of increasing returns (β, b) directly controls the tail. Higher β or b gives larger firms and a flatter tail (see the tables in section 1). — [Brookings 1999](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- Axtell has no fixed costs: "Since there are no fixed costs, agent shares sum to total cost". Entry is free and comes from any agent's start-up option. — [AAMAS 2016, fn. 7](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- K+S (Dosi et al.):
  - Market shares follow "replicator-type dynamics": firms with above-average competitiveness (which depends on price and unfilled demand) expand, and those below shrink or die.
  - "Firms with near-zero market shares and/or negative net worth are eschewed from their industry and replaced by new firms ... we keep the number of firms fixed ... entrant firms are random copies of incumbent ones."
  - Consumption-good firms produce under constant returns to scale.
  - Mark-ups rise when market share grows.

  — [Dosi, Fagiolo, Napoletano, Roventini (OFCE WP 2012-06)](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2012-06.pdf)
- Simon model: the entry probability π controls concentration via ζ = 1/(1 − π). With fewer entrants the tail is closer to Zipf; with π → 0 the largest firms dominate. — [Gabaix 2009](https://nber.org/papers/w14299)
- Luttmer: easier imitation by entrants pushes the size exponent toward 1. — [Gabaix 2009](https://nber.org/papers/w14299)
- Antitrust caps: structural presumptions apply at HHI > 1,800 with ΔHHI > 100, or at a merged share > 30% with ΔHHI > 100. — [2023 Merger Guidelines](https://www.justice.gov/d9/2023-12/2023%20Merger%20Guidelines.pdf)

### Inferences (not sourced; design suggestions for the target model)
- **Increasing returns.** Replace 1 unit/worker with q_f = A_f·(a·n + b·n^β), or with Axtell's two-term form scaled so that q(1) = 1. Revenue is shared in proportion to goods sold, so a firm with increasing returns gains share in every local market it serves. Because price = spending/goods is the same for every seller in a market, there is no price competition. Larger output simply captures a larger share of a fixed pot of spending. This is a strong concentrating force, and per-worker income rises with firm size.
- **Brakes on concentration.**
  - Diminishing owner span of control, e.g. q = A·n^ρ with ρ < 1 beyond some n*.
  - Endogenous effort with equal or proportional sharing (Axtell).
  - Transport or market-access limits on the graph: a firm can sell only in its own and neighbouring markets.
  - Owner death or retirement with succession risk (random exit).
- **Entry barriers.**
  - A fixed entry cost F, paid from the founder's savings (a minimum-capital constraint, savings ≥ F).
  - A per-month fixed cost c_f, so that tiny firms exit when revenue < c_f.
  - Hiring frictions: start-ups can only recruit from the founder's network.

  K+S uses a fixed-number replacement rule (an exiting firm is replaced by a copy), which removes entry barriers entirely. That rule is a convenient null model.
- **Preferential attachment in hiring.** Job seekers sample employers via contacts, so the probability of sampling firm f is ∝ n_f. **Preferential attachment in demand.** Consumers buy from sellers with probability ∝ past sales (loyalty). Either yields a Simon-type rich-get-richer dynamic with an analytic benchmark ζ ≈ 1/(1 − π).
- **Antitrust in the ABM.** Forbid hiring or market expansion when a firm's local share exceeds 30%, or the local HHI exceeds 1,800, and compare outcomes with and without this rule.

### Gaps
- I did not retrieve sources for network-effect / Pólya-urn lock-in models (e.g. Arthur 1989) or economies of scope in ABMs. These mechanisms are listed only as inference.
- The K+S replicator equation's functional form and parameter (χ), the exit share threshold, and the entrant-capital rules were not extracted from the primary text. The fixed-firm-number replacement rule is the only verified entry/exit rule.
- I found no source giving a standard parameterisation of fixed entry costs in firm ABMs.

## 6. Stylised facts a firm ABM should reproduce, with quantitative targets

### Takeaway
A firm ABM should reproduce:
- a right-skewed, near-Zipf size distribution (ζ ≈ 1.0–1.1 by employment; mean US firm size about 20, median 3–4, mode 1);
- tent-shaped (Laplace) growth rates whose s.d. falls weakly with size (κ ≈ 0.06–0.16) and with age;
- high entry and exit, with young firms showing up-or-out dynamics (about 50% of a cohort's jobs lost to exit by age 5);
- firm ages better fit by a Weibull than by an exponential, with survival rising in age and size;
- wide, persistent productivity dispersion (90–10 TFP ratio ≈ 2);
- aggregate returns near constant.

### Cited Findings
- US size facts, as reproduced in Axtell's model: about 6 M employer firms; mean size about 20; mode 1; median 3–4; α ≈ 1.06; about 100K new employer firms per month. — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- About 50% of US private-sector employment is in the fewer than 1% of firms with more than 500 employees. More than 90% of start-ups have fewer than 20 employees. — [Decker et al. 2014 JEP](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/JEP_DHJM.pdf)
- About 80% of the US workforce was in firms of 500 or fewer employees (Acs & Audretsch 1990, cited in 1999). Note the tension with the previous statistic, which reflects different years and definitions. — [Brookings 1999, fn. 43](https://www.brookings.edu/wp-content/uploads/2016/06/firms.pdf)
- Entry and young firms:
  - Start-ups are fewer than 10% of firms but about 20% of firm-level gross job creation.
  - Start-ups plus young firms account for about 70% of gross job creation.
  - "50 percent of the jobs generated by an entering cohort of firms will have been lost to exits by age five." Yet total cohort employment at age 5 is about 80% of the original, because survivors grow.
  - "Most business startups exit within their first ten years."

  — [Decker et al. 2014](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/JEP_DHJM.pdf)
- Job flows:
  - The job creation rate averaged 18.9% in the late 1980s and 15.8% in 2004–2006.
  - The job destruction rate fell from 16.1% to 13.4% over the same periods.
  - Gross job creation averaged about 18% of the workforce per year over 1980–2010.
  - The employment share of young firms fell by almost 30% over 30 years; a Brookings summary puts it at 20% falling to 10%.

  — [Decker et al. 2014](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/JEP_DHJM.pdf); [Brookings summary](https://www.brookings.edu/articles/declining-business-dynamism-implications-for-productivity/) (search snippet)
- Average annual exit rate of manufacturing establishments: 8%. — [Decker et al. 2014](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/JEP_DHJM.pdf)
- Age and survival: mean firm lifetime about 14–15 years (model); ages are better fit by a Weibull; survival rises with age and size (US 1994–2000); US job tenure has a median just over 4 years and a mean of about 8.5 years. — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- Growth-rate facts A–I and Subbotin η ≈ 0.6 for mid-size US establishments: see section 1. — [AAMAS 2016](https://ifmas.csc.liv.ac.uk/Proceedings/aamas2016/pdfs/p806.pdf)
- The K+S family claims to match a "right-skewed distribution of firm sizes, fat-tailed distributions of firm growth rates, wide and persistent productivity differences across firms, lumpy investment dynamics". These regularities hold "across an ample parameter range". Results are Monte Carlo averages over 50 runs of T = 600 periods. — [Dosi et al. OFCE WP 2012-06](https://www.ofce.sciences-po.fr/pdf/dtravail/WP2012-06.pdf)
- Laplace-like growth rates are reported for K+S-family simulations under the most empirically friendly learning regime. — [Dosi et al. (LEM/Sant'Anna)](https://www.iris.sssup.it/retrieve/dd9e0b31-bd83-709e-e053-3705fe0a83fd/COMPECO_2006.pdf) (search snippet)
- Productivity dispersion target: 90–10 TFP ≈ 1.92 (US 4-digit manufacturing). — [Syverson 2011 / NBER w15712](https://www.nber.org/system/files/working_papers/w15712/w15712.pdf) (search snippet)

### Inferences
Suggested validation checklist for the target model, with monthly steps and annual statistics:

| Check | Target |
|---|---|
| CCDF tail exponent of employment, fit above some s_min | 1.0–1.1 |
| Mean, median and mode of firm size | ~20 / 3–4 / 1 (US level; relevant only if the population is large enough) |
| Annual log growth, binned by size | tent-shaped; Subbotin η ≈ 0.6–1 |
| s.d. of log growth vs size | slope ≈ −0.06 to −0.16 |
| Mean growth | ≈ 0, falling with age |
| Annual firm entry rate | ≈ exit rate (stationary) |
| Jobs lost to exit by cohort age 5 | ~50% |
| Ln(output) vs ln(employment) slope | ≈ 1 |
| Local-market HHI distribution | report the share of markets above 1,800 |

Because 1 model month = 1 month, Axtell's calibration of the activation rate (4% of agents per month, matching job-change and tenure data) is a directly reusable benchmark for how often workers reconsider employers.

### Gaps
- The Dawid & Delli Gatti handbook chapter ("Agent-based macroeconomics", Handbook of Computational Economics vol. 4, 2018) and the Fagiolo–Roventini stylised-facts tables were not retrieved. Their exact lists and any quantitative targets are not in these notes.
- I did not retrieve exact US firm start-up and exit rates from Census BDS (start-up rate as a share of firms). Only "fewer than 10% of firms are start-ups" and the declining trend are sourced.
- I found no K+S parameter tables (number of firms, replicator χ, exit threshold) in the text I could extract.
