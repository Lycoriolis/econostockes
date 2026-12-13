# Stage 4 design: flow measurement

Date: 2026-11-15. Status: approved in conversation. Parent documents: `docs/foundation.md`
(thesis, section 5), `docs/roadmap.md` (stage 4). Builds on the stage 2a model.

Tags: **[decided]** you said it. **[proposal]** my call.

## 1. Intent

Test the thesis picture against the model: does capital flow between markets split into a
downhill part driven by a potential and a circulating part, and if a potential exists, is it
economic (prices, returns) or just the shape of the graph?

## 2. What a diagnostic already showed

One run, default graph, 300 months, one seed, not stored anywhere:

- Net flow on each edge is under 1% of gross flow, and each market's inflow matches its outflow
  to 0.03%. Total flow is neither a slope nor a loop around the graph: spending goes one way
  along an edge and wages come back along the same edge.
- By type the flows are directional: about 17% of spending and 39% of wages are net.
- Net spending points at the best-connected market and net wages point away from it. Prices
  differ little between markets.
- Inflow minus outflow equals the change in each market's money exactly.

So the potential, if any, is per flow type, and the leading suspect for what it measures is
connectivity. Stage 4 turns this single observation into a tested result.

## 3. Goals, non-goals, anti-goals

**Goals**

1. Confirm across seeds that the new default price sensitivity of 0.5 is calm (owed from Gate A).
2. Record who holds what each month, so inequality and mobility can be followed over time.
3. Decompose each type of flow (spending, wages, migration) into a potential part and a circular
   part, with a method tested on flows whose answer is known.
4. Decide what explains the spending potential: connectivity, price, or number of firms. Include
   graphs where every market has the same number of neighbours, which removes connectivity.
5. A report that says which it is and proposes a revision of the thesis wording.

**Non-goals**

- Changing how the economy behaves. This stage only records and analyses.
- Carrying capacity and regimes (stage 5), policies (2b), money creation (3).

**Anti-goals**

- Declaring the potential "economic" or "just the graph" from one seed or one graph.
- A decomposition method that is trusted without being checked on known cases.

## 4. Approach

**[proposal]** One sensible way, in four layers:

1. Pure analysis functions for flows, tested on hand-made flows: a one-way chain must come out
   as all potential, a loop as all circulation, a mixture as the right split.
2. Monthly snapshots added to the month record, with a test that results for a given seed do not
   change, plus the accounting identity as a permanent test.
3. Pure functions that relate a potential to market properties, tested on made-up data where the
   answer is known.
4. One experiment script and one report.

Rejected: analysing only total flow (the diagnostic shows it is almost exactly balanced, so
there is nothing to decompose); changing the spending rule so hubs are not favoured (that is a
model change, and whether to make it is a question for after this stage's results).

## 5. Definitions

- **Net flow** on an edge, for one flow type: money moved from i to j minus money moved from j
  to i, over the measurement window.
- **Potential.** The values φ, one per market, that best explain the net flows as
  differences, net(i→j) ≈ φ_i − φ_j, in the least-squares sense over edges. Money runs from high
  potential to low. A market that attracts net spending has a low spending potential.
- **Circular part.** What is left after removing the potential part. It has no sources or sinks.
- **Circular share.** Squared size of the circular part divided by squared size of the net flow,
  summed over edges. Zero for a pure slope, one for a pure loop.
- **Counter-flow balance.** Net total flow divided by gross total flow. Near zero means the two
  currents cancel edge by edge.

## 6. Experiments

A. **Sensitivity sweep across seeds.** Price sensitivity 0, 0.25, 0.5, 0.75, 1, 1.5; five seeds
   each with a fresh random graph; 20 years, first 5 discarded. Price dispersion, share of months
   with a price-less market, month-to-month price correlation; mean and spread.

B. **Flow structure at the default.** Five seeds, 30 years. Per flow type: share of gross flow,
   net over gross, circular share. Counter-flow balance. Inequality and mobility over time.

C. **What explains the spending potential.** Thirty markets, ten seeds with fresh random graphs.
   Per market: spending potential, wage potential, number of neighbours, average log price,
   average number of firms. How much of the potential each property explains alone and together.

D. **Control without connectivity differences.** Ring and complete graphs, ten markets, five
   seeds each. Same measurements. If the spending potential shrinks to noise here, it was the
   graph; if it survives and follows price or firms, it is economic.

## 7. Known limits

- Regular graphs remove differences in the number of neighbours but not every positional effect.
  On a ring every market is equivalent, so any potential there comes from the economy or from
  chance.
- With ten markets a single run says little; conclusions come from pooling seeds and from the
  thirty-market runs.
- A potential that follows connectivity is partly built into the model: shoppers choose among
  their own market and its neighbours. The report must say how much is construction.
