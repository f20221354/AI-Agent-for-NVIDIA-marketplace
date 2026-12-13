# Loom scripts (4 minutes 30 seconds each)

Play the video, record your screen and voice in Loom, and talk over it. The label in the corner of the video shows the section, so you know when to move on. The scripts are a little shorter than the sections, so you can speak slowly and pause.

Lines in *italics* are what the video shows. Everything else is what you say.

---

## Loom 1: walk us through your solution (for Rapidflare)

### 0:00 Intro (15 s)
*Video: the live site, tab 1.*

Hi, I'm [your name]. I built a pipeline that turns 20 NVIDIA Marketplace datasheets into an Excel catalog, and an assistant that answers questions from it. I'll show how it works, what didn't work, and what I'd automate.

### 0:15 From datasheets to code (35 s)
*Video: "Use the 20 sample datasheets" runs, the result cards, then the run log.*

All 20 PDFs look the same: a title, a short description and a spec table. My code finds the table, reads every row, and remembers which page it came from. Then 77 rules turn each spec into a clean column with a unit. There's no AI in this step. It takes about half a second, and it writes this log every time.

### 0:50 The catalog (35 s)
*Video: the Catalog sheet, the Catalog_Sources sheet, then the extraction accuracy card.*

The result is one Excel file: 20 products and 98 columns. Every value has a note saying where it came from, like "page 1, table". I kept similar-looking numbers apart, like base and Super mode, or module temperature and room temperature, because mixing them up gives wrong answers. I checked all 501 values against a second PDF reader, and they all match.

### 1:25 The agent (45 s)
*Video: tab 2, the Aetina three-camera question and its answer.*

The assistant reads that Excel file. It's rules-based, so there's no AI model here either. It turns a question into a list of requirements. Here: two 12 watt cameras and one 2 watt camera on the Aetina. That's 26 watts and three PoE ports. The answer comes first: the power fits, but the Aetina only has two ports, so no. Every number shows its page. If the datasheet doesn't say something, the assistant says so. I tested it on 104 questions I wrote first, then on questions from outside reviewers.

### 2:10 What did not work (75 s)
*Video: the README section on extraction shortfalls, then the lifecycle findings, then the "keep one unused for maintenance" question. From about 3:08 the video shows the reviewer check from `research/claude_catalog_demo.md` for the Claude line.*

First, the code only knows this one PDF layout. A different table, a brochure, or a scanned PDF won't work. It stops with an error, so it never gives a wrong number, but that data is lost. The fix is one reader per layout.

Second, the catalog has gaps because the datasheets have gaps. Only 6 of 20 products say if they're still being sold. I'd add NVIDIA's design guides and a lifecycle feed.

Third, the assistant is the weakest part. It only understands wordings I wrote rules for. On new wordings, it first scored about 75%. For example, "keep one port unused" gave a wrong yes. I fixed it and added eight new wordings as tests. Later, I'd let a language model read the question, but the numbers would still come only from the catalog. I also tried Claude with just the catalog and the five demo questions. It picked the same products on all five, and its main mistake came from a catalog gap I've now fixed.

### 3:25 Automation (55 s)
*Video: a slide with the four steps.*

Here's what I'd automate next. One: when a new datasheet arrives, the pipeline runs, checks the data, and only publishes if it passes. Two: when a vendor uses a new spec name, a language model suggests the column and an engineer approves it once. Three: all saved questions run again before every release, so a fix can't quietly break something else. Four: questions the site can't answer go into a weekly review and become new tests.

### 4:20 Close (10 s)
*Video: the GitHub repo.*

Everything is in the GitHub repo: the code, the Excel catalog, the test results, the Demo Pack and the live link. Thanks for watching.

---

## Loom 2: simulate the live demo call (for the prospect's team)

### 0:00 Their problems (35 s)
*Video: title card, then the Ask tab.*

Thanks for your time. Your engineers answer the same spec questions by email every day. Customers can't easily search your site, so they email too, and Sales waits for an engineer before quoting. And a normal chatbot is risky, because it can give a wrong spec under your name. So I built an assistant that only uses your own datasheets.

### 0:35 Can you trust the numbers? (40 s)
*Video: the AGX Orin Industrial temperature question, then page 1 of the datasheet with 85 °C highlighted.*

First, can you trust it? I'll ask the maximum temperature of the AGX Orin Industrial. It says 85 °C, page 1. Here's page 1 of your datasheet, and there it is. Notice it says this is the module's plate temperature, not the room temperature. A customer could easily mix those up. The assistant keeps your exact wording, so it never promises more than you do.

### 1:15 Finding the right product (40 s)
*Video: the five-requirement box search.*

Now a real customer request: fanless, minus 20 °C, 5G, at least two cameras, and 24 volts. It checks each one and shows the result. It recommends the Vecow, with a note that the temperature depends on the power mode. The Seeed box also fits, but it's end of life, so it doesn't recommend it. Sales won't quote a product that's being discontinued.

### 1:55 The decision and the margin (45 s)
*Video: the Aetina three-camera question, then the Vecow 60 mm question.*

These are the questions that decide a sale. Can the Aetina run three PoE cameras without a switch? No. The power fits, 26 out of 30 watts, but it only has two ports. Next: does the Vecow fit in 60 millimetres of height? No. It's 62 millimetres, so 2 too tall, and it shows the page. That's the answer your engineer would give, in a few seconds.

### 2:40 When it doesn't know (25 s)
*Video: the Orin NX camera-count question, with the "Email Sales" box under the answer.*

How many cameras does the Orin NX module support? It says the datasheet doesn't say. That's correct, because it depends on the carrier board. And whenever it can't answer, this box lets the customer send the question straight to your Sales team.

### 3:05 What Sales takes away (20 s)
*Video: "I am: Sales" is selected, a 42 V GMSL question gets a quote-ready line, then "Download this conversation (Excel)" and the file it produces.*

Sales has its own view. Same answer, plus one line they can paste into a quote. After a call, one click saves the whole conversation to Excel.

### 3:25 Why us (40 s)
*Video: the T4000 "over 4×" question and its answer.*

So why this? Every number comes from your datasheets and shows its page. When it doesn't know, it says so, which is much safer than a confident wrong answer. It also finds problems in your own documents. Your T4000 datasheet says "over 4 times AGX Orin". Compared fairly, it's about 2.2 times, and the assistant explains that. And we test it on your real questions before any customer sees it.

### 4:05 Next step (25 s)
*Video: the pilot slide.*

My suggestion is a four-week pilot with all your datasheets and design guides. You send us 50 to 100 real customer questions with your engineers' answers, and we agree on a target up front. Who on your team would own that?
