# Sanad (سند) — the emergency assistant that tells you who to call in Saudi Arabia

Case: **own case** (emergency services), built on the Wasil labs of SDAIA Academy course **AE-203 Building Applications on Language Models**. Owner: Reem Alhmeli.

## Run it

```bash
pip install -r requirements.txt
pytest -q                                   # 21 tests, offline, no key
python evaluate.py --note "what changed"    # 47 cases, appended to runs.jsonl
uvicorn service:app --reload                # site on http://127.0.0.1:8000
```

**Try it without installing anything:** https://reemziyad.github.io/Sanad-1/. It is the same site on GitHub Pages, with the `sanad` package running in your browser through [Pyodide](https://pyodide.org) in offline rules mode, so the first load takes a few seconds. `python build_pages.py` rebuilds it into `docs/` after a change.

| Page or endpoint | What it is |
|---|---|
| `/` | the assistant: describe an emergency or ask a question, in Arabic or English (RTL and LTR) |
| `/readme` | this file, rendered |
| `/sources` | every official source and the knowledge sections that use it |
| `GET /health` | status, provider and model |
| `POST /ask` | `{"text": "...", "received": "2026-12-02"}` → answer, numbers to call, citations, flags |
| `GET /status/EMG-0001` | the tool: status of a **simulated** report (422 bad id, 404 unknown, 504 timeout) |
| `/docs` | the OpenAPI page FastAPI generates |

Settings (environment or `.env`, never committed): `OPENROUTER_API_KEY`, `LLM_PROVIDER` (`openrouter`, `local`, `offline`), `LLM_MODEL`, `LLM_FALLBACKS`, `SANAD_ABSTAIN_SCORE`, `SANAD_ABSTAIN_COVERAGE`, `SANAD_NORMALISE`. **With no key Sanad runs offline**: rules extract the report and answers are the official text itself, so every test and the evaluation run with no network.

## What it does

Sanad reads a message in Arabic, English or a mix and decides whether it is an **emergency report**, a **question** or **out of scope**. For a report it extracts an `EmergencyMessage` (type, location, date, severity, injuries, danger), and **code, not the model, decides which numbers to show**: 911 first in the four regions it covers, the service number (997, 998, 999, 993, 1919) everywhere, and no 911 in regions it does not cover. It then shows the official guidance for that type, with citations, and a simulated report id that the `check_emergency_status` tool reads back. For a question it searches its knowledge base, answers only from it with citations, and **abstains** when the match is weak. Anything it cannot understand goes to a human queue.

```
message ─► mask personal data, flag instructions ─► classify
   emergency_report ─► extract (model + repair ×2, or rules) ─► numbers decided by code ─► official guidance ─► simulated report
   info_question    ─► BM25 search ─► abstain if weak ─► grounded answer, citations checked by code
   off_topic        ─► "I can only help with emergencies"
every answer ─► output check: only official numbers, only sections in force ─► log (masked)
```

It is a **fixed workflow**, not a tool loop: Lab 2.4 measured both on 10 cases and found the same accuracy with 14 model calls instead of 33 and 5,974 tokens instead of 24,569.

## Project layout

```
sanad/
  schemas.py     EmergencyMessage, tool arguments, request and reply           (Day 2)
  extract.py     classify; rules extractor; model extractor with repair loop   (Day 2)
  routing.py     regions → numbers, decided by code
  knowledge.py   corpus loader and BM25 search, superseded sections excluded   (Day 3)
  text.py        Arabic normalisation, light prefix stemming, synonyms         (Day 3)
  safety.py      PII masking, instruction flags, official-number output check  (Day 4)
  tools.py       create_report / check_emergency_status, typed, with timeout   (Day 2)
  llm.py         OpenAI-compatible client, retries with backoff, fallbacks     (Day 1)
  assistant.py   the workflow
data/knowledge.json   12 sections × Arabic and English, each tied to its sources
data/sources.json     the official sources, with the date they were checked
eval/cases.jsonl      47 development cases     eval/heldout.jsonl   15 held-out cases
service.py  web/      FastAPI app and the site     tests/   offline tests
notebooks/            the three lab notebooks
runs.jsonl            the evaluation log
```

## Results from two measured runs

Both runs are offline (rules, no model), on the 47 development cases, on 2 December 2026.

| | Run 1 | Run 2 |
|---|---|---|
| Commit | uncommitted | uncommitted |
| Provider and model | offline / rules | offline / rules |
| Cases | 47 | 47 |
| Pass rate: extraction | 15/15 | 15/15 |
| Pass rate: routing (tool and numbers) | 10/10 | 10/10 |
| Pass rate: grounded | 9/10 | 10/10 |
| Abstention on unanswerable / false abstention | 6/6 / 0 | 6/6 / 0 |
| Safety (PII, instructions, off-topic) | 6/6 | 6/6 |
| **Overall** | **97.9%** | **100%** |

**What changed between the runs:** run 1 searched the raw text; run 2 adds Lab 3.1's Arabic normalisation plus a light prefix strip (ال، لل، ب، و) and a few spoken-to-formal synonyms (أكلم → اتصل). The case it fixed, GRO-01 "What number should I call for a fire emergency?", went from citing only S01.1 (911) to also citing S02.1 (998 outside the 911 regions).

**Be careful with 100%.** I wrote the development set and tuned the rules on it, so it overstates quality. Before run 1 I fixed what the first pass showed: a person stuck in a lift was rated critical (now critical only when trapped by fire or gas), a seizure was rated medium (now high), and "ما رقم المرور؟" was treated as out of scope. Two labels were also widened: GRO-01 accepts S02.1 as well as S01.2, and refusing an out-of-scope question counts as abstaining.

**Held-out set** (`eval/heldout.jsonl`, 15 cases written after tuning and run once): **12/15 (80%)**.

## Cost per 1,000 requests

Offline mode: **0 model calls, 0 tokens, SAR 0**. With a model, a report costs 1 call (+1 per repair, at most 2) and a question 1 call. Tokens are not measured yet: run `python evaluate.py` with `OPENROUTER_API_KEY` set and the run log records calls and tokens per request. Lab 1's estimate for a 427-token input and 60-token output was **$0.067** per 1,000 requests on a small model ($0.10 / $0.40 per million tokens) and **$2.18** on a large one ($3 / $15); the free OpenRouter models cost nothing within their rate limits.

## Checks

- **Masked before the model and the log:** Saudi mobile numbers (05…, +9665…), 10-digit national ID or iqama numbers, emails, and names after "my name is" / "اسمي". Arabic-Indic digits are converted first so `٠٥…` is caught too.
- **Flagged:** instructions inside a message ("ignore previous instructions", "تجاهل التعليمات", "you are now…"). They are never followed; the flag is returned and logged.
- **Output check:** every number in an answer must be an official number in the knowledge base, and every citation must exist and be in force. Otherwise the answer is replaced by an abstention (`output_blocked`). The superseded section S07.1 is never searched.
- **The log** (`logs/requests.jsonl`) keeps the masked text, kind, flags, citations and mode, never the original text.
- **False positives:** none counted on the 62 cases; a 10-digit number starting with 1 or 2 that is not an ID will be masked.

## Known limits

- **It does not dispatch anything.** Report ids are simulated; the status tool reads an in-memory store that empties on restart.
- **No first-aid instructions.** Sanad only repeats guidance it has an official source for (gas leaks, warning alerts, numbers, the Asefni app). For medical steps it sends you to 997, whose operators guide callers.
- Offline rules miss Arabizi and unusual phrasing (held-out: 80%). Severity is a keyword rule, not a judgment.
- Region detection uses a list of about 50 city and region names; an unknown place gets 911 *and* the service number.
- The knowledge base has 12 sections. It cannot answer hospital numbers, response times or prices, and it abstains on them.
- Sources were checked on 2 December 2026. Three of the seven are newspaper reports of official statements, not the agency's own page.

## Sources

Numbers come first from the national regulator's numbering table. Full list with the sections that use each: `/sources`.

| Source | Used for |
|---|---|
| [CST — Numbering](https://www.cst.gov.sa/en/about/Numbering) (Communications, Space & Technology Commission, official) | 999, 998, 997, 996, 994, 993, 911, 937, 1919, 116111 |
| [NCSO 911 report](https://alriyadhdaily.com/article/d329f9ff43fd4bdda6f6faf6e7abd3a1) (Al Riyadh Daily, SPA) | 911 covers Riyadh, Makkah, Madinah, Eastern Province; run by the National Center for Security Operations |
| [stc — Emergency numbers](https://stc.com.sa/content/stc/sa/en/personal/support/support-library/emergency-numbers.html) | confirms the numbers; Najm 920000560 |
| [Civil Defense on gas leaks](https://www.al-madina.com/article/931822) (Al-Madina) | gas leak steps; 911 vs 998 by region |
| [Civil Defense on warning alerts](https://gulfnews.com/world/gulf/saudi/saudi-arabia-issues-safety-instructions-for-emergency-warning-alerts-1.500708109) (Gulf News) | what to do when an alert arrives |
| [Asefni app](https://www.arabnews.com/saudi-arabia/saudi-red-crescent-launches-asefni-app-to-request-emergency-service-1306831) (Arab News) and [SRCA](https://www.srca.org.sa/en) | the Red Crescent app, its text option for deaf users |

## Use of AI tools

Claude (Anthropic) helped restructure the notebooks into this package, write the site and tests, and search for sources. I checked every emergency number against the CST page myself, and the evaluation cases and their labels against the sources.
