# How they want it presented

Taken from the event's own content bundle (`hackathon.perthai.org/content.js` and `brief.js`), which is the source the site's pages render from. The site pages themselves are JavaScript shells, so this detail is not visible in the page text.

## The challenge, in their words

> **The SToPPING ARF challenge** — "Make Strep A data easier to see, trust and act on."

> "Your job today: take a synthetic dataset from a fictional Strep A trial (2023 to 2025: clinic visits, tests, treatment, and the point-of-care analyser's own result messages, rolled out community by community) linked to an ARF and RHD register (2010 to 2025), and make it easier for a health service to see, trust and act on."

## The three levels

Everyone starts at Bronze and moves up when the level works. **"A great Bronze beats a broken Gold."**

| Level | What it asks for, verbatim |
|---|---|
| **Bronze** | "A clear chart or one-page dashboard of Strep A tests, positivity and time to treatment over time, by community or region, with a plain-English read-out a clinic manager could use." |
| **Silver** | "Show whether point-of-care testing (or one of the modelled programs) made a difference, from time to treatment through to ARF, against communities that did not have it yet. Flag communities going quiet and data that cannot be trusted." |
| **Gold** | "Open. Your own idea, built on what you made at Bronze and Silver. There is no set task." |

Silver is worth reading twice. It asks for a comparison **against communities that did not have it yet**, not a simple before-and-after, and it asks you to flag **data that cannot be trusted**. Both are done; see [FINDINGS.md](FINDINGS.md). Our comparison uses the **5 communities that never got PoCT** as controls, over the same months. It does not use not-yet-rolled-out communities, so if a judge asks, call it a before/after against never-PoCT communities, not an event study.

## The rubric — this is the actual scoring

Judges score each criterion 1 to 5 (3 = solid, 5 = outstanding). Weights add to 100.

| Weight | Criterion | What a 5 looks like, verbatim |
|---:|---|---|
| **25** | Useful on Monday | "a named user could open it on Monday and act on it as it is" |
| **20** | Honest with the data | "says what it cannot show, and claims no effect without a fair comparison" |
| **20** | Safe and respectful by design | "framed by strengths, designed as if communities own their data, and shaped by Aboriginal health perspectives the team sought during the day" |
| **15** | Built and grown together | "the whole team shaped and improved it through the day, with help from mentors or specialists" |
| **10** | Clear to a non-technical reader | "a clinic manager gets the point in under a minute" |
| **10** | Ready to carry forward | "a user to partner with, and a sense of what real data would need" |

Three things fall out of this:

1. **Useful on Monday is the single biggest item at 25.** A rigorous audit with no usable output scores badly. Something a clinic manager can open has to exist.
2. **Honest with the data (20) is won by the refusal list.** "Claims no effect without a fair comparison" is exactly the never-PoCT control group (5 communities, named), and "says what it cannot show" is exactly the discarded-claims table.
3. **Safe and respectful (20) cannot be earned by code.** It requires that the team "asked a mentor or the Heart Foundation crew about the communities it serves" and that the work was "shaped by Aboriginal health perspectives the team sought during the day". **Book a domain specialist and talk to a mentor — specialists finish at 14:30.** No amount of analysis substitutes for this.

## The house rules

| Rule | What it means for us |
|---|---|
| **Synthetic data only** | Nothing real goes into any tool today. |
| **Tools for health services, not decisions about people** | "No diagnosing or triaging patients, and no scoring or ranking of communities." This bars a clinic league table outright — which is just as well, since it tests as noise. A follow-up list of recorded positive results is care coordination with a nurse deciding, not triage, and should be framed that way. |
| **Data belongs to communities** | Indigenous Data Sovereignty and the CARE principles. "Design as if that is true, because it is." |
| **Be kind, be inclusive** | Perth AI code of conduct. Mixed teams of all skill levels are the point. |

## What to hand in

Submit from the **Team tab** on the hub. Resubmit as often as you like until it closes.

- Project name, and one line on what it does
- Who it is for, and what they would do with it
- Where a person says yes: who checks or approves the output, and when
- How you used the data: what you trusted, what you threw out, what you would not claim
- **Public GitHub repo — required.** "Judges look at what you built and how it grew through the day, so push little and often."
- Demo link — optional

The projector shows each team's commit count through the day (never the address). Commit cadence is visible, and "built and grown together" is 15 points.

## The demo

- **Two minutes** on your own laptop, then **one minute of questions**. About five minutes a slot including setup.
- **No slides needed — show the thing.**
- Goes through an **HDMI switch**. If a laptop will not connect within 15 seconds, the hosts **open your repo instead** — which is another reason the README has to stand on its own.
- Judges' booth scores decide who presents. About **eight teams** present; if there are eight or fewer, everyone presents.
- Running order goes up on the screen and your phone before 15:15.
- **Tab order for the demo: Did testing help → Close the loop → Forecasting.** One click each, always forward; never click back. The prediction material all lives on Forecasting now, so nothing sends you back to an earlier tab.

### A two-minute script that fits

| Time | Say |
|---|---|
| 0:00–0:15 | **Hook.** "Everyone will tell you the on-site analyser saves two days. In this data, two days doesn't change what happens next." |
| 0:15–0:40 | **Did testing help.** Same-day treatment 47% → 76% where the analyser arrived, flat at 47% in the 5 communities that never got one. Name them as "five communities that never had an analyser, over the same months". Never say 21. |
| 0:40–1:10 | **Close the loop.** "Among people already on the register, rheumatic fever followed same-day and later treatment equally: 18% and 19%. It followed 40% of *untreated* positives, against 19% treated. Small numbers, 10 events, and we say so. The analyser's real value is the people it stops us losing: 13% untreated on the lab pathway, 7% with an analyser." |
| 1:10–1:35 | **The nurse's list, and where we'd take it** (same page, keep scrolling). Pick a clinic and show its untreated positives, oldest first. "The analyser already sends every result as an HL7 message, so the loop can start the moment the swab is run, with no new data entry. A nurse decides; the community decides what leaves." |
| 1:35–2:00 | **Forecasting** (one click, and the last page you open). "An AI will tell you positives predict rheumatic fever: r=0.44. It's testing volume; it goes to zero. And there are no outbreaks to alarm on: 0.99 is chance. What we *can* forecast is workload" — show the projection — "so a clinic orders cartridges for the wet season instead of running out." |

**If a judge asks:**
- *Why trust 10 events?* "We don't, fully. It's a lead to confirm. What's solid is that speed made no difference, and that the analyser halves untreated positives, against controls that stayed flat."
- *Isn't a list of patients triage?* "It ranks no one and predicts nothing. It lists results already in the record, for the nurse who owns them." Add what the specialist said.
- *What stops that list being shared?* "Nothing leaves it unsigned. There's no copy button until someone puts their name to the list, the copy carries that name and the time, and changing the clinic voids the check. It's a typed name in the browser, not an audit trail, and the page says so — a real service would sign against its own login."
- *Can you predict outbreaks, or use rain?* "We tried. Positivity varies exactly as chance does, and rain changes how many people come in, not how many have Strep A. What we can predict is workload: each clinic's tests next month, so it doesn't run out of cartridges." (The **Forecasting** tab — the backtest, and the next six months projected.)
- *Where are the hotspots?* "There aren't any. Community differences are 0.88× chance, and ranking communities is against the rules anyway. We show each clinic against its own past."
- *What about housing, water, showers?* "They matter most in real life, and this data has no measure of them. The modelled housing upgrade points the right way but isn't provable. So in our design, a repeat positive in a household triggers environmental health: a fix, not a prediction."

**The specialist session (about 12:50) is done.** What they raised (rain, hotspots, prediction, conditions at home) and what each one changed is in the README under "What we heard from the specialist, and what we changed".

**Say it out loud in the demo.** "Safe and respectful" scores perspectives *sought during the day*, so one sentence is worth it:
> "A specialist told us conditions at home drive Strep A. The data can't see them, so we designed the fix in: a repeat positive in a household brings in environmental health."

If there's time, a technical mentor could still sanity-check two things: the wording on the nurse's list, and "being treated at all, not speed".

Have the site already open on `localhost` with the tabs loaded (Did testing help, Close the loop), because of the 15-second HDMI rule. It is a static export, so `cd web && npx serve out` works with no build step and no network.

If there is a spare 10 seconds, the **What it looks like** page is the best single thing to show: sore throat looks protective in the raw data (−12.6pp) and is null once you compare like with like (+1.0pp). It is a one-screen demonstration of the honesty criterion.

The differentiator is the middle minute. Every team has an AI assistant, and most will present "faster testing prevents rheumatic fever", an outbreak alarm, or a chatbot that answers anything. We show that speed doesn't matter here but completion does, and we disprove the two claims an assistant hands you. That answers the 20-point honesty criterion and gives a concrete thing a service would build next.

## The day

| Time | What |
|---|---|
| 10:00 | Register — scan the QR, say hello on the hub |
| 10:20 | Welcome and how the day works |
| 10:30 | The back story: Strep A, RHD and the SToPPING ARF Skin Trial |
| 11:00 | Team formation — three to six people, mixed skills; join with a four-letter code |
| 11:20 | Teams placed, booths given |
| 11:30 | **Data out, build.** Mentors roam the booths; book specialists on the Help tab |
| 12:00 | Lunch in room 417 — keep building, break when it suits |
| 14:30 | **Domain specialists finish.** Technical mentors stay on |
| 15:00 | **Submissions close.** Hosts pick who presents |
| 15:15 | **Presentations** — two minutes each, vote for People's Choice on your phone |
| 16:00 | Presentations end; expo and networking |
| 16:45 | Winners announced, after the closing keynote |

Venue: Curtin University, Library (105), Level 4, rooms 434A and 434B. Booths are six-seat study rooms; judges walk them through the afternoon in two groups. (The booth-to-group split in `content.js` is marked "CONFIRM once the room split is agreed", so it may change.)

## The awards

- **Judges' Choice — $500**, plus "an opportunity to explore taking the project further, with support." Half booth scores, half presentation ratings.
- **People's Choice — $500.** The room votes during presentations: a favourite and a runner-up, not your own team.

Scores stay private; only winners are announced.

## Their own starter prompts

The prompt pack (`prompts.html`) ships six prompts. Two are worth lifting directly:

- **Silver, "Did the intervention work?"** — "Communities got point-of-care testing at different times (`communities.poct_start_date`; blank = never). Compare time to treatment, and ARF that follows a positive test (`arf_episodes.preceding_gas_visit_id`), before and after for those communities against communities without it yet, over the same months. **Account for the wet season.** Tell me how confident we can be, what else could explain the change, and what you would need to be more sure."
  - Done. The wet-season answer has two parts. Positivity has no seasonality: +0.5 pp, 95% CI [−1.3, +2.4]. Testing volume does: wet months run 1.4× dry. That matters for the quiet-site flags (next prompt), not for the rollout effect, because the controls are matched on calendar month. The `preceding_gas_visit_id` path rests on 49 episodes and will not carry a model.
- **Silver, "Sites going quiet"** — flag communities where testing drops against their own history, and weeks where the data looks unreliable, as a table of "community, week, rule, value, expected".
  - Done: 88 flags in 26 communities, each month compared with the same community's same-season months, and the half-month of December 2025 left out. An all-year baseline gave 123 flags, two-thirds in the dry season: it was flagging the season, not the community. The unreliability rule does not work: of 137 clinic-months with above-baseline analyser failures, **none** survives multiple-comparison correction. The data-trust problem that is real sits in the feed: 39 analyser messages arrive twice (`analysis/09_hl7_feed_integrity.py`).

## Recommended reading they point to

- [ARF and RHD in Australia (AIHW)](https://www.aihw.gov.au/reports/indigenous-australians/arf-rhd) — national figures and data tables
- [Australian ARF and RHD guideline (Menzies)](https://www.menzies.edu.au/page/Resources/The_Australian_guideline_for_prevention_diagnosis_and_management_of_acute_rheumatic_fever_and_rheumatic_heart_disease) — "Read the opening, not all of it"
- [Maiam nayri Wingara principles](https://www.maiamnayriwingara.org/mnw-principles) — Indigenous Data Sovereignty in Australia
- [Indigenous data and the CARE principles (Monash)](https://www.monash.edu/research/infrastructure/research-data/planning-your-research/indigenous-data-and-care-principles)
- [Preventing rheumatic heart disease (CSIRO)](https://research.csiro.au/ihp/home-2/projects/preventing-rheumatic-heart-disease)
- [WA rheumatic heart disease register](https://www.health.wa.gov.au/Articles/U_Z/WA-rheumatic-heart-disease-register)

Cite the last two governance links directly if you make a data-sovereignty claim. Do not attribute that requirement to the implementation literature — we tried, and it did not verify.
