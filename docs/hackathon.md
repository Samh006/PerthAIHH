# Hack for Hearts: the hackathon brief

This summarises the event site so the whole team (and any AI assistant working with us) has the same picture.

**How to verify:** every section names its source page. The text of each page as it stood at about **10:31 AWST on Sat 12 Dec 2026** is saved in [`site-snapshot/`](site-snapshot/). The site is live and the hosts may change it during the day, so if this doc and the site disagree, **the site wins**.

| Page | Live URL | Snapshot |
|---|---|---|
| Hub (home) | https://hackathon.perthai.org/ | [home.txt](site-snapshot/home.txt) |
| Challenge | https://hackathon.perthai.org/challenge | [challenge.txt](site-snapshot/challenge.txt) |
| Timeline | https://hackathon.perthai.org/timeline.html | [timeline.txt](site-snapshot/timeline.txt) |
| Resources | https://hackathon.perthai.org/resources.html | [resources.txt](site-snapshot/resources.txt) |
| Prompt pack | https://hackathon.perthai.org/prompts.html | [prompts.txt](site-snapshot/prompts.txt) |
| Venue and safety | https://hackathon.perthai.org/venue.html | [venue.txt](site-snapshot/venue.txt) |
| Site content bundle (judging rubric) | https://hackathon.perthai.org/content.js | [rubric-from-content-js.txt](site-snapshot/rubric-from-content-js.txt) |

For how we plan to use all this (demo script and which findings answer which criterion), see [`PRESENTING.md`](PRESENTING.md).

---

## What it is
*Source: challenge*

- **Hack for Hearts: The Stopping ARF Challenge.** Part of the AI Disrupt Summit 2026, run by Perth AI.
- **When and where:** Saturday 12 December 2026, Curtin University, TL Robertson Library (Building 105), Level 4, rooms 434A and 434B.
- **Partners:** built with the Heart Foundation, the University of Queensland (through the Poche Centre for Indigenous Health, which hosts the SToPPING ARF trial) and CSIRO.
- **The brief, verbatim:** *"Make Strep A data easier to see, trust and act on."*
- **The task, verbatim:** *"take a synthetic dataset from a fictional Strep A trial (2023 to 2025: clinic visits, tests, treatment, and the point-of-care analyser's own result messages, rolled out community by community) linked to an ARF and RHD register (2010 to 2025), and make it easier for a health service to see, trust and act on."*
- **Why it matters:** Strep A causes sore throats and skin sores. Repeated untreated infections can lead to acute rheumatic fever (ARF) and then rheumatic heart disease (RHD), which falls hardest on Aboriginal and Torres Strait Islander people in remote communities. Point-of-care tests (PoCT) give a result in minutes instead of days, which makes testing data usable as an early warning.
- **Who owns the problem:** *"The problem space belongs to researchers, clinicians and Aboriginal Community Controlled Health Organisations. Today we build ideas they may choose to use."*
- **Explainer video (1:45):** https://www.youtube.com/watch?v=iBrKc7bHzg0

## The three levels, done in order
*Source: challenge*

> Every team works on the same synthetic dataset and starts at Bronze. When Bronze works, move on to Silver, then Gold. Gold is open: your own idea, built on what you made. **A great Bronze beats a broken Gold.**

| Level | Task (verbatim) |
|---|---|
| **Bronze** (everyone starts here) | A clear chart or one-page dashboard of Strep A tests, positivity and time to treatment over time, by community or region, with a plain-English read-out a clinic manager could use. |
| **Silver** (once Bronze works) | Show whether point-of-care testing (or one of the modelled programs) made a difference, from time to treatment through to ARF, against communities that did not have it yet. Flag communities going quiet and data that cannot be trusted. |
| **Gold** (once Silver works) | Open. Your own idea, built on what you made at Bronze and Silver. There is no set task. |

Our data findings for each level are in [`data-findings.md`](data-findings.md).

## Ground rules: read before building
*Source: challenge and hub (verbatim)*

1. **Synthetic data only.** *"Every record in the dataset is made up by a script. No real patient, community or trial data is involved, and none should go into any tool today."*
2. **Tools for health services, not decisions about people.** *"No diagnosing or triaging patients, and **no scoring or ranking of communities**. Build things a health service can choose to use."*
3. **Data belongs to communities.** *"In real life, Aboriginal and Torres Strait Islander data is governed by the communities it comes from (Indigenous Data Sovereignty, the CARE principles). Design as if that is true, because it is."*
4. **Be kind, be inclusive.** Follow the Perth AI code of conduct.

What this means for us: we **flag** communities (for example "testing has dropped", or "many failed runs this week") but never put them in a league table. Our outputs inform people at a health service; they don't decide anything about individuals.

## What to hand in, before 15:00
*Source: challenge (verbatim list)*

- [ ] A project name and one line on what it does.
- [ ] Who it is for, and what they would do with it.
- [ ] Where a person says yes: who checks or approves the output, and when.
- [ ] How you used the data: what you trusted, what you threw out, what you would not claim.
- [ ] Your team's public GitHub repo. *"Judges look at what you built and how it grew through the day, so push little and often."*
- [ ] A demo link, if you have one.
- [ ] If you present: a two-minute demo on your own laptop, then a minute of questions. *"No slides needed: show the thing."*

Submit from the **Team tab** on the hub. You can change it until submissions close at 15:00 (source: timeline).

## Repo
*Source: challenge and resources*

- Every team works in its own **public** GitHub repo. The projector shows each team's commit count through the day, but never the address.
- The site says to use the official data repo as a template: `https://github.com/perth-ai/hack-for-hearts-data`. **At about 10:30 it returned "Repository not found"**, both for `git ls-remote` and for the GitHub API. Our repo already holds the data.
- Paste our repo address on the hub's Team tab.

## Judging and prizes
*Source: challenge and timeline*

- There are **two awards, $500 each.**
  - **Judges' Choice:** half the booth scores, half the presentation ratings. It also comes with *"an opportunity to explore taking the project further, with support."*
  - **People's Choice:** during the presentations everyone votes on their phone for a favourite and a runner-up from the presenting teams. You can't vote for your own team.
- Judges walk the booths through the afternoon, talk to each team and score what it has built. **The booth scores decide who presents.** About 8–9 teams fit (the challenge page says nine, the timeline says eight). If there are that many teams or fewer, every team presents.
- Each presentation is 2 minutes on your own laptop through an HDMI switch, then 1 minute of questions. If a laptop doesn't connect within 15 seconds, the hosts open your repo instead.
- **Judges:** Prof Ray Mahoney (CSIRO), Alex Jenkins (WA Data Science Innovation Hub), Mario D'Orazio (Heart Foundation), Dr Sam Donegan (MLAI), Lindsey Duncan (Interfuze).

### The scoring rubric
*Source: `content.js`, the site's content bundle; [excerpt](site-snapshot/rubric-from-content-js.txt). It isn't shown on the rendered pages.*

Judges score each criterion 1–5 (3 = solid, 5 = outstanding). The weights add to 100.

| Weight | Criterion | What a 5 looks like (verbatim) |
|---:|---|---|
| **25** | Useful on Monday | "a named user could open it on Monday and act on it as it is" |
| **20** | Honest with the data | "says what it cannot show, and claims no effect without a fair comparison" |
| **20** | Safe and respectful by design | "framed by strengths, designed as if communities own their data, and shaped by Aboriginal health perspectives the team sought during the day" |
| **15** | Built and grown together | "the whole team shaped and improved it through the day, with help from mentors or specialists" |
| **10** | Clear to a non-technical reader | "a clinic manager gets the point in under a minute" |
| **10** | Ready to carry forward | "a user to partner with, and a sense of what real data would need" |

Two hints matter beyond the "5" text:
- "Safe and respectful" expects that **"the team asked a mentor or the Heart Foundation crew about the communities it serves"**. Book the domain specialist before 14:30.
- "Built" wants **"Something that works, in code or a no-code tool, not slides."**

Booths are six-seat rooms. Judges split into two groups that each walk about seven booths. The split in `content.js` is marked "CONFIRM once the room split is agreed", so it may change.

## Timeline, all AWST
*Source: timeline. "Times after the welcome are a guide"; the hub's home tab shows what's on now.*

| Time | What happens |
|---|---|
| 10:00 | Say hello and register on the hub |
| 10:20 | Welcome and how the day works |
| 10:30 | Back story: Strep A, RHD and the SToPPING ARF Skin Trial |
| 11:00 | Team formation: 3–6 people, join with a four-letter code |
| 11:20 | Teams placed, booths given |
| 11:30 | Data out, build. Mentors and domain specialists start. |
| 12:00 | Lunch in room 417 |
| 14:30 | Domain specialists finish (technical mentors stay) |
| **15:00** | **Submissions close.** Hosts pick who presents. |
| 15:15 | Presentations, and People's Choice voting |
| 16:00 | Presentations end. Expo and networking. |
| 16:45 | Winners announced after the closing keynote |

## Help on the day
*Source: timeline*

- **Technical mentors** roam the booths. Ask on the hub's **Help** tab.
- **Domain specialist** (Strep A, the SToPPING ARF trial, PoCT in remote clinics): one online call, 11:30–14:30. **Book ten minutes on the Help tab, one booking per team.** Bring questions on anything in [`data-findings.md`](data-findings.md) that needs domain judgement.

## Resources
*Source: resources*

- **Starter prompts for each level:** https://hackathon.perthai.org/prompts.html (full text in [prompts.txt](site-snapshot/prompts.txt)). They hint at what the organisers want:
  - Show **percentages with counts beside them** so small communities aren't over-read.
  - Say **what the chart can't tell us**.
  - **Account for the wet season** in before/after comparisons.
  - Explain each flag rule in one sentence a non-technical person can check.
  - Finish with an "act as a careful health-service reviewer" check for overclaiming.
- **No-code tools:** Datawrapper, Flourish, Looker Studio.
- **Background:** the AIHW national ARF/RHD figures, the Menzies ARF/RHD guideline (read the opening), CSIRO on preventing RHD, The Kids on rapid Strep A testing, the WA RHD register, the Maiam nayri Wingara principles, and the CARE principles (Monash). Links are in [resources.txt](site-snapshot/resources.txt) and on the live page.

## Venue and safety
*Source: venue*

- **Rooms:**
  - Main rooms: 434A and 434B.
  - Breakout: 419, 421, 424, study booths 427–432, and 405.
  - Food in 417, the workshop in 418, the expo in 403.
  - Summit talks are in the Tim Winton Lecture Theatres (Building 213).
- **Emergency: 000** (0000 from a Curtin internal phone). **Curtin Security and First Aid: (08) 9266 4444**, open 24/7.
- **Evacuation:** use the stairs, never the lifts. Assembly points are Atkinson Forum or Henderson Court Upper (The Pines).
- **AED** (defibrillator): Building 105, Level 2, near the east entrance.
