# Business value: what the agent does for NVIDIA Marketplace

Builds on [faq_by_persona.md](faq_by_persona.md) and [faq_priorities.md](faq_priorities.md). The FAQs say **what users ask**; this file says **why answering them is worth paying for**.

---

## 1. The business problems (from the Sales brief)

| # | Problem today | Who feels it | Cost to the business |
|---|---|---|---|
| B1 | Applications engineers spend **most of the day** answering the same questions | 👔 Director, engineers | Expensive experts doing repetitive work instead of design-ins and key accounts |
| B2 | Customers **can't pick the right product on the website**, so they email | 🏭🛠️🎓 Website customers | Slow response, lost buyers, and more email load (back to B1) |
| B3 | Distributors wait on engineers for spec answers | 💼 Distributors | Slower quotes, deals go to competitors |
| B4 | Sales needs an engineer to answer technical questions | 💼 Sales team | Slower sales cycle, dependence on a few experts |
| B5 | They're evaluating a **generic chatbot** | 👔 Director | Risk of wrong specs shown to customers under their brand |

---

## 2. The six value pillars

| Pillar | What the agent does | FAQs that deliver it | KPI to measure | Who cares most |
|---|---|---|---|---|
| **V1. Engineering time back** | Answers repeated lookup / compare / filter questions instantly | P0 #1–10, compare, "where is this value" | % of inbound questions answered without an engineer (deflection rate); engineer hours saved per week | 👔 Director |
| **V2. Website conversion** | Customers find the right product by describing their need, not by using filters | P0 filters (#5, #6), recommend (#19), module vs. kit vs. system (#8) | Chat → product-page or quote-request rate; fewer "which product?" emails | 💼 Sales |
| **V3. Faster sales and distributor response** | Quotable, cited answers in seconds, 24/7, any time zone | P0 lookups, certifications (#41), module inside (#9) | Time to first answer (days → seconds); quote turnaround | 💼 Sales, distributors |
| **V4. Revenue protection and growth** | Flags EOL parts and suggests a current replacement, turning a lost part into a new design win; points beginners from dev kit to production module | EOL (#24), replacement (#25), Orin swap (#22), dev kit in production (#16) | Migration leads created; EOL quotes avoided | 💼 Sales |
| **V5. Trust and risk reduction** | Every value cited to datasheet + page; says "I don't know" instead of guessing; knows the traps (sparse vs. dense, TTP vs. ambient, pin compatibility) | P1 traps #11, #13, #18, #23 and the "can't answer" questions | Answer accuracy on a test set; wrong-spec incidents; returns caused by wrong selection | 👔 Director |
| **V6. Customer insight** | Logs what customers ask, including what it couldn't answer | All, especially ❌ gaps (camera lanes, price, LLM fit) | Top asked questions, unanswered questions, demand by product | 👔 Director, 💼 Sales, product marketing |

---

## 3. Business questions the people on the call will ask

These aren't product questions. They're about **whether to buy**.

| Priority | Question | Asked by | Our answer / proof |
|---|---|---|---|
| **P0** | "How much money will this save us?" | 👔 | Hours saved × loaded engineer cost (section 4). Show the formula live and fill in their numbers on the call |
| **P0** | "How much time will this save my team?" | 👔 | Show the 3 brief question types answered in seconds. Offer to measure deflection in a pilot (see ROI below) |
| **P0** | "What's the risk if it gives a customer a wrong spec?" | 👔 | Citation on every value, refusal when data is missing, conflicts flagged in the Data_Quality sheet |
| **P0** | "Why you and not the generic chatbot vendor?" | 👔💼 | It knows **their** products: structured catalog with exact values, domain rules, and EOL awareness. Demo the trap questions side by side |
| **P1** | "Will it help us sell more, or just answer questions?" | 💼 | Recommend for a use case, EOL → replacement leads, and logged demand signals (V2, V4, V6) |
| **P1** | "How long to go live with all our datasheets?" | 👔💼 | The pipeline is generic (one parser for every layout we saw); a new PDF → a new row in one run. Timeline depends on how many layouts they have, so ask |
| **P1** | "How do we know it's working?" | 👔 | Pilot KPIs (section 5) |
| **P2** | "Can it run on our website and inside Sales tools?" | 💼 | Same agent, two front ends: website chat and internal assistant |
| **P2** | "Who keeps it up to date?" | 👔 | New datasheets go through the pipeline; Data_Quality flags issues for review |
| **P2** | "What does it cost?" | 💼 | Out of scope for the FDE; Sales handles it |

---

## 4. Illustrative ROI (assumptions, to replace with their numbers)

> ⚠️ All numbers below are **placeholders**. The brief only says engineers spend "most of the day" on repeated questions. Ask Sales for team size and email volume.

| Input | Assumption |
|---|---|
| Applications engineers | 5 |
| Hours per day on repeated questions | 4 ("most of the day" → conservatively half) |
| Share the agent can answer (deflection) | 50% (P0 coverage is 70% fully answerable; P1 is lower) |
| Working days per year | 230 |

**Hours saved per year** = 5 × 4 × 50% × 230 = **2,300 hours ≈ 1.2 full-time engineers**, redirected to design-ins and key customers.

**Money saved per year** = hours saved × loaded cost per engineer-hour

| Loaded cost per hour (assumption) | Saved per year |
|---|---|
| $75 | $172,500 |
| **$100** (middle case) | **$230,000** |
| $125 | $287,500 |

> "Loaded" = salary + benefits + overhead. The $100/hour middle case is a placeholder for a US applications engineer; replace it with their real figure.

**Savings formula to use on the call:**
`engineers × hours/day on repeat questions × % the agent answers × working days × cost/hour`

This counts **cost savings only**. Revenue upside is on top and not counted: website buyers who would have left (V2), faster distributor quotes (V3), and EOL → replacement design wins (V4).

Plus value that's harder to count: faster quotes (V3), website buyers who would have left (V2), and migration deals from EOL questions (V4).

---

## 5. Pilot success metrics (what to propose after the demo)

| KPI | Target to agree with the Director | Pillar |
|---|---|---|
| Accuracy on a test set of their real questions | Agreed threshold (e.g. ≥ 95% correct with citations) | V5 |
| Deflection rate (questions answered without an engineer) | Baseline vs. after | V1 |
| Time to first answer | Hours/days → seconds | V3 |
| "Which product?" emails per week | Down vs. baseline | V2 |
| Unanswered-question log | Reviewed weekly; feeds catalog gaps | V6 |

---

## 6. How the 5 demo queries map to value

| Demo query type | Business value shown | Person it convinces |
|---|---|---|
| Lookup with citation | V1 time back, V5 trust | 👔 Director |
| Filter by requirements | V2 website conversion | 💼 Sales |
| Compare (with the pin-compatibility trap) | V5 trust: "understands our products" | 👔 Director |
| Recommend (4 PoE cameras → the only match is EOL) | V4 revenue protection, V2 conversion | 💼 Sales |
| Can't answer (price / module camera lanes) | V5 honesty, V6 insight (the gap is logged) | 👔 Director |

---

## 7. Questions for the Sales rep (business side)

1. How many applications engineers, roughly how many questions per week, and the loaded cost per engineer? (needed for real savings figures)
2. Where do questions arrive today: email, website form, distributor portal?
3. What happens to a website visitor who doesn't find a product: do they email, call, or leave?
4. Does the prospect have a target, e.g. "cut email volume by X%"?
5. Who else signs off after the Director: Sales leadership, IT, web team?
