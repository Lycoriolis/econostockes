# Stage 2 design: closed economy with production on a graph

Date: 2026-11-14. Status: draft for approval. Parent document: `docs/foundation.md` (stage 2 of
section 12). Builds on the stage 1 package in `src/econostockes/`.

Tags: **[decided]** you said it. **[proposal]** my call, open to correction.

## 1. Intent

The first model that is this project's own rather than a reproduction: a closed economy where
people hire each other, produce one good, sell it in local markets, and where money, labour and
people move along the edges of a graph. It exists so that stages 3 to 7 (inflation, flow
measurement, flow regimes, firms, policy search) have something real to act on.

## 2. Decisions so far

- Nodes are **local markets**, all selling the same single good **[decided]**.
- **Hiring** follows Wright's Social Architecture of Capitalism model **[decided]**.
- Three things cross edges: **spending, hiring and migration** **[decided]**.
- Agents follow fixed rules, no optimisation **[proposal, not objected to]**.
- Money is conserved in this stage; money creation waits for stage 3 **[proposal, not objected to]**.

## 3. Goals, non-goals, anti-goals

**Goals**

1. A simulation of N agents on a graph of K local markets with emergent classes (capitalists,
   workers, unemployed), production, and a price per node.
2. With one node and Wright's original revenue rule, it reproduces Wright's published results.
   This is the anchor that says the hiring machinery is right.
3. Every unit of money that crosses an edge is recorded by type (spending, wages, migration), so
   later stages can compute potential, circulation and carrying capacity without re-running.
4. Taxes, welfare and inheritance as switchable policies with a single treasury.

**Non-goals**

- Money creation, debt, banks, inflation policy (stage 3).
- Several goods, input–output links, increasing returns, explicit monopoly (stage 6).
- The potential/circulation split and the load-number analysis themselves (stages 4 and 5). This
  stage only records what they need.
- Calibration to real data.

**Anti-goals**

- A model whose results depend on the order agents happen to be activated in. Results must be
  stable across seeds within stated spread.
- Any leak or creation of money. Total money is checked every step in tests.
- Policy switches that change behaviour when set to zero. With all policies off, results are
  identical to the no-policy model for the same seed.

## 4. Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| 1 | Build the full graph model with policies in one go | Fastest to a rich model; nothing to check it against, so errors hide | Rejected |
| 2 | Layered: single node reproducing Wright, then goods and price, then the graph with three flows, then policies | More steps; each layer is checked before the next | **Chosen [proposal]** |
| 3 | Start from the stage 1 yard-sale model on a graph and add employment later | Reuses code; but hiring is the decided core and would be bolted on | Rejected |

Approach 2 is implemented as **two plans**: 2a (layers one to three, the economy) and 2b
(policies). Each produces working, tested software.

## 5. The model

### 5.1 State

- **Agent:** money (integer coins, as in Wright), home node, employer (or none), list of employees.
  Class is derived, never stored: has employees → capitalist; has an employer → worker;
  neither → unemployed.
- **Node:** goods on sale this month, money spent there this month, last month's price.
- **Graph:** K nodes, undirected, connected. Built from a seed with one dial, `density` (edge
  probability). Presets: ring, complete, random.
- **Treasury:** one for the whole economy, holds tax money until paid out (plan 2b).

### 5.2 Time

One **month** is N agent activations, each picking an agent uniformly at random (Wright's
convention). At the end of each month every node's market clears.

### 5.3 What happens when an agent is activated

In Wright's order, with the additions marked.

1. **Hiring** (Wright, extended across edges). If the agent is unemployed, it picks a potential
   employer from all non-workers in its own node and in neighbouring nodes, with probability
   proportional to wealth, multiplied by `reach` (0 to 1) for employers in neighbouring nodes.
   The hire happens if the employer's money exceeds the average wage. `reach = 0` switches
   cross-edge hiring off.
2. **Migration** (new). If the agent is still unemployed, then with probability `mobility` it
   compares its node with one random neighbour and moves there if the neighbour's attractiveness
   is higher, taking its money. Attractiveness of a node = employment rate × average wage ÷ last
   month's price. Only the unemployed move **[proposal]**: workers are tied to a job and
   capitalists to a firm.
3. **Spending** (Wright's amount, new destination). The agent spends a random whole amount
   between 0 and its money. It chooses where among its own node and neighbours, with probability
   proportional to (1 ÷ last month's price) raised to `price_sensitivity`. Sensitivity 0 means it
   ignores prices. The money goes into that node's spending for the month.
4. **Production** (new). If the agent is a worker, it adds one unit of the good to its
   employer's stock, on sale at the employer's node.
5. **Firing** (Wright). If the agent is an employer and cannot afford the average wage for every
   employee, it fires just enough of them, chosen at random.
6. **Wages** (Wright). If the agent is an employer, it pays each employee a random wage from the
   wage range, or from whatever it has left if short.

### 5.4 Month end: the market clears

At each node, price = money spent there this month ÷ goods on sale there. Every firm with goods
at that node receives revenue in proportion to its goods. Goods are consumed. If no money was
spent at a node, its goods perish and its price is unchanged. If money was spent but there were
no goods, the money is returned to the buyers and the price is unchanged **[proposal]**.

A capitalist with no employees produces nothing and earns nothing, so it drifts back to
unemployed. This replaces Wright's revenue rule, where a firm draws a random amount from one
shared pool.

### 5.5 Wright mode

A switch, `revenue_rule = "wright"`, restores Wright's original shared pool and random revenue
draw and ignores goods and prices. It exists only for the anchor check in goal 2 and requires
K = 1.

### 5.6 Defaults

Wright's values where they exist: wage range 10 to 90 coins, 100 coins per agent on average,
everyone starting unemployed with equal money. New dials **[proposal]**: N = 2,000 agents,
K = 10 nodes, `density` 0.3, `reach` 0.5, `mobility` 0.05, `price_sensitivity` 1
(lowered to 0.5 on 2026-11-15 after stage 2a found price oscillation at 1; see
`docs/results/02-closed-economy.md`, section 6).

## 6. Policies (plan 2b)

All rates default to zero. One treasury for the whole economy, so it also acts as a pump between
nodes.

| Policy | Rule |
|---|---|
| Income tax | A share of each wage and each revenue payment goes to the treasury. Flat rate plus an optional higher rate above a threshold. |
| Wealth tax | Once a month, a share of each agent's money above an exemption goes to the treasury. |
| Welfare | Once a month the treasury pays out everything it holds, either equally to everyone or only to the unemployed. |
| Inheritance | Each month each agent dies with a small probability. A share of its money (the estate tax) goes to the treasury; the rest, and its firm if it has one, pass to a new agent at the same node. A dead worker's job ends. |

## 7. What is recorded

Per month: for each node, money held, price, goods sold, counts of each class; for each edge and
direction, money moved as spending, as wages, and carried by migrants; economy-wide Gini, top
share and rank mobility from the stage 1 metrics; total money.

## 8. Checks that define "working"

1. **Conservation:** total money (agents + month-in-progress spending + treasury) is constant at
   every step.
2. **Wright anchor:** K = 1 in Wright mode reproduces Wright's reported class shares and the
   two-part wealth distribution. The target numbers are read from the paper during planning; I
   have not verified them and do not quote them here.
3. **Reduction:** with `reach = 0`, `mobility = 0` and `price_sensitivity = 0` on a graph with no
   edges, each node behaves as an independent single-node economy.
4. **Seeds:** the same seed gives identical output; different seeds give class shares within a
   stated spread.
5. **Policies off:** identical output to the no-policy model for the same seed.

## 9. Known limits, stated now

- **Carrying capacity is partly built in.** With a clearing price, the immediate price response
  to extra spending is exactly 1 ÷ goods on sale. The interesting quantity is how fast goods on
  sale respond, through hiring and migration, when spending rises. Stage 5 must define capacity
  with that in mind; this model does not settle it.
- **Wright's results may not survive the new revenue rule.** Revenue proportional to output is
  less random than Wright's draw. If classes or the wealth tail change, that is a finding to
  report, not a bug to tune away.
- **One good means no real trade.** Money crosses edges for cheaper prices and for wages, not
  for different products.
- **Integer coins** follow Wright and make the anchor check exact in kind, but prices are ratios
  and revenue shares need rounding. Rounding remainders go to the largest seller so that money is
  conserved **[proposal]**.

## 10. Left to the implementation plan

File layout, data structures for speed, how the monthly record is stored, exact test thresholds
(after reading Wright's numbers), and the order of tasks inside plans 2a and 2b.
