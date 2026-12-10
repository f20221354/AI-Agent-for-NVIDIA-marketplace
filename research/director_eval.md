# Director and business questions

Two sets, reported separately:
  map      - the 31 business questions in the Question Map PDF wording. SEEN: the rules were written with them
             in view, so this checks that each one reaches its own answer (tool about:A<n>) with the right status.
  heldout  - tests/heldout_director.json: 40 questions written by a separate agent that never saw the code,
             including 6 product questions that sound business-like and must NOT be answered as about-the-assistant.
             First (untuned) run: 26/40 (65%). Misses were unmatched wording ("babysitting", "land on my team's
             desk", "where does our data live"), 2 ordering bugs ("generic chatbot would get it wrong" went to the
             corrections answer) and 2 product-side gaps ("what does it go for" = price, "still a current product" =
             lifecycle). Fixed with general rules; the set is now SEEN. Honest estimate for new Director wording: ~65%.


## Question Map wording (seen): 31 of 31

| # | Question | Can answer? | Agent | Routed to | OK |
|---|---|---|---|---|---|
| A1 | Can my team trust its numbers? | Yes | answered | about:A1 | ✓ |
| A2 | What does it do when it doesn't know? | Yes | answered | about:A2 | ✓ |
| A3 | How much time will it save my team? | Gap | partial | about:A3 | ✓ |
| A4 | How much money will it save us? | Gap | partial | about:A4 | ✓ |
| A5 | Why you, not the generic chatbot? | Yes | answered | about:A5 | ✓ |
| A6 | Will it recommend parts we no longer sell? | Gap | partial | about:A6 | ✓ |
| A7 | How do we add new datasheets? | Yes | answered | about:A7 | ✓ |
| A8 | What if datasheets conflict or have gaps? | Yes | answered | about:A8 | ✓ |
| A9 | Will it help us sell more? | Gap | partial | about:A9 | ✓ |
| A10 | How long to go live? | Gap | partial | about:A10 | ✓ |
| A11 | How do we measure success? | Yes | answered | about:A11 | ✓ |
| A12 | Can we see what customers ask? | No | not_in_data | about:A12 | ✓ |
| A13 | Can it hand off to my engineers? | Fixable | partial | about:A13 | ✓ |
| A14 | Will it scale to thousands of datasheets? | Fixable | partial | about:A14 | ✓ |
| A15 | Website and Sales tools? | Fixable | partial | about:A15 | ✓ |
| A16 | What does it cost? | No | not_in_data | about:A16 | ✓ |
| A17 | Where is our data stored? Is it used to train models? | No | not_in_data | about:A17 | ✓ |
| A18 | How do you stop it making things up? | Yes | answered | about:A18 | ✓ |
| A19 | Can it capture leads and pass them to Sales / distributors? | Fixable | partial | about:A19 | ✓ |
| A20 | How much work is it for my team to maintain? | Fixable | partial | about:A20 | ✓ |
| A21 | When a datasheet changes, who approves the new values, and can we see what changed? | Fixable | partial | about:A21 | ✓ |
| A22 | How did you measure accuracy, and how does it do on questions it has never seen? | Yes | answered | about:A22 | ✓ |
| A23 | When it gets something wrong, how do my engineers correct it? | Fixable | partial | about:A23 | ✓ |
| A24 | Which questions will still come to my team? | Yes | answered | about:A24 | ✓ |
| A25 | Can it read our other documents: design guides, app notes, errata, PCNs? | Fixable | partial | about:A25 | ✓ |
| A26 | What happens with a scanned PDF or a datasheet in a new layout? | Yes | answered | about:A26 | ✓ |
| A27 | Who can use it, and can we keep it internal-only? | No | not_in_data | about:A27 | ✓ |
| A28 | What does a pilot look like, and what do you need from us? | Yes | answered | about:A28 | ✓ |
| A29 | Will it recommend a competitor or a product we don't list? | Yes | answered | about:A29 | ✓ |
| A30 | Can it explain terms to customers who aren't experts (TOPS, IP rating, PoE)? | Yes | answered | about:A30 | ✓ |
| A31 | How fast does it answer? | Yes | answered | about:A31 | ✓ |

## Held-out (independent agent): 40 of 40

| # | Topic | Asked | Expected | Agent | Routed to | OK |
|---|---|---|---|---|---|---|
| D-1 | A1 | How do I know the numbers it gives are actually right? My guys get burned when one spec is off. | answer | answered | about:A1 | ✓ |
| D-2 | A1 | be honest, how many spec values did you pull out of these datasheets and did anyone actually check the extraction? | answer | answered | about:A1 | ✓ |
| D-3 | A2 | what happens when a customer asks somethign thats not in any datasheet? does it just make stuff up | answer | answered | about:A18 | ✓ |
| D-4 | A2 | If it doesn't know, will it guess? I'd honestly rather it said 'I don't know' and sent it to one of my engineers. | answer | answered | about:A2 | ✓ |
| D-5 | A3 | Roughly how many hours a year would this take off my apps team's plate? | answer | partial | about:A3 | ✓ |
| D-6 | A4 | ok whats the ROI in dollars, ballpark. I need something for my VP | answer | partial | about:A4 | ✓ |
| D-7 | A5 | Honestly, why wouldn't we just upload our PDFs to ChatGPT and call it a day? | answer | answered | about:A5 | ✓ |
| D-8 | A5 | Give me one concrete example from OUR datasheets where a generic chatbot would get it wrong and yours wouldn't. | answer | answered | about:A5 | ✓ |
| D-9 | A6 | Will it ever recommend a module we've stopped selling? That's happened to us before with the website and it was embarrassing. | answer | partial | about:A6 | ✓ |
| D-10 | A7 | when nvidia drops a new datasheet next month how do we get it into the thing? do we need you guys every time | answer | answered | about:A7 | ✓ |
| D-11 | A8 | Two datasheets disagree on the same spec. What does your tool do with that, just pick one? | answer | answered | about:A8 | ✓ |
| D-12 | A9 | is this going to help my sales guys actually sell more, or is it purely a support-cost thing? | answer | partial | about:A9 | ✓ |
| D-13 | A10 | How long until we could realistically go live with this? | answer | partial | about:A10 | ✓ |
| D-14 | A11 | If we ran a pilot, what KPIs would you want us to hold you to? Give me actual numbers. | answer | answered | about:A11 | ✓ |
| D-15 | A12 | Can I get a dashboard of what customers are asking about most? That alone would be gold for product marketing. | not_stated | not_in_data | about:A12 | ✓ |
| D-16 | A13 | if the bot gets stuck can it hand the customer over to one of my engineers, like live? | answer | partial | about:A13 | ✓ |
| D-17 | A14 | We have thousands of datasheets across the marketplace, not 20. Does this fall over at that scale? | answer | partial | about:A14 | ✓ |
| D-18 | A15 | Can this sit in the chat widget on our website and also in Slack for the internal team? Same answers in both? | answer | partial | about:A15 | ✓ |
| D-19 | A16 | what's this going to cost us annually? per seat, per query, whatever the model is | not_stated | partial | list | ✓ |
| D-20 | A17 | Where does our data actually live, and are you training your models on our datasheets? | not_stated | not_in_data | about:A17 | ✓ |
| D-21 | A18 | how do you stop it from hallucinating specs? thats my #1 worry with any AI thing | answer | answered | about:A18 | ✓ |
| D-22 | A19 | Does it capture leads? Like grab the customer's email and company when they ask about a product and push it to sales? | answer | partial | about:A19 | ✓ |
| D-23 | A20 | how much babysitting does this need from my team week to week, realistically | answer | partial | about:A20 | ✓ |
| D-24 | A21 | When a datasheet gets revised, who approves the change in your catalog, and is there an audit trail? We get audited on this stuff. | answer | partial | about:A21 | ✓ |
| D-25 | A22 | How did you measure accuracy? On questions you'd already tuned it on, or ones it had never seen? | answer | answered | about:A22 | ✓ |
| D-26 | A23 | Say one of my engineers spots a wrong answer. Walk me through how they'd fix it so it doesn't happen again. | answer | partial | about:A23 | ✓ |
| D-27 | A24 | which questions are still gonna land on my team's desk after this goes in? | answer | answered | about:A24 | ✓ |
| D-28 | A25 | Can we also load design guides, app notes, errata and PCNs, or is it datasheets only? | answer | partial | about:A25 | ✓ |
| D-29 | A26 | a bunch of our older datasheets are basically scanned images. does that work or not | answer | answered | about:A26 | ✓ |
| D-30 | A27 | Can we lock it down to internal staff only, behind our Okta SSO? Sales shouldn't see some of this. | not_stated | not_in_data | about:A27 | ✓ |
| D-31 | A28 | Two questions: what does a pilot actually look like, and what do you need from my side to run it? | answer | answered | about:A28 | ✓ |
| D-32 | A29 | If a customer asks about a Raspberry Pi or a Hailo board, is it going to recommend that instead of our stuff? | answer | answered | about:A29 | ✓ |
| D-33 | A30 | A lot of our customers aren't hardware people. Can it explain things like TOPS or MIPI CSI in plain english? | answer | answered | about:A30 | ✓ |
| D-34 | A31 | how fast does it answer? our web team will complain if customers stare at a spinner | answer | answered | about:A31 | ✓ |
| D-35 | trap | sales needs a quick number for a quote - what does the orin nano super dev kit go for? | answer | answered | lookup | ✓ |
| D-36 | trap | We've got a rail operator as a customer. Which box in the catalog is certified for deployment on trains? | answer | answered | filter | ✓ |
| D-37 | trap | Before my team pitches the AGX Orin 64GB to a robotics account, what's the headline AI performance number? | answer | answered | lookup | ✓ |
| D-38 | trap | For our sales enablement deck: which products in the catalog are end-of-life so reps stop quoting them? | answer | partial | list | ✓ |
| D-39 | trap | customer wants us to quote the reComputer Industrial J2012, is that still a current product we can sell? | answer | answered | lookup | ✓ |
| D-40 | trap | Drone customer is pitching weight savings to their board. How heavy is the Aetina AIB-MN33-S1? | answer | answered | filter, memory | ✓ |
