# How I study when it counts

**[Open the interactive page](https://henesduran.github.io/dsa-210-personal-project/)** and try to find my nine midterms in 76 days of data.

[![Every five minutes of 76 days, rearranged to show AI use close to exams](figures/semester.gif)](https://henesduran.github.io/dsa-210-personal-project/)

My laptop, phone, music player and Claude account logged one semester. Every mark above is five minutes of it. I wanted to know what changes when an exam is close.

**I use AI more before every exam, and nearly everything else stays the same.**

| Close to an exam, compared with nearby days | Change | Exams in the same direction | p |
|---|---|---|---|
| Messages to Claude | 101 a day instead of 41 | 7 of 7 | 0.016 |
| ...about the examined course | +40 a day | 7 of 7 | 0.016 |
| AI chat on laptop | 2.7 h a day instead of 2.1 h | 7 of 7 | 0.016 |
| Coding | 1.0 h instead of 1.4 h | 6 of 7 | 0.031, but fails the fake calendar test |
| Course material | 0.9 h instead of 0.7 h | 5 of 7 | 0.11 |
| Overnight silence (a rough stand-in for sleep) | 2 minutes less | 4 of 6 | 0.62 |

Three exams on 13, 14 and 15 November count as one, so there are seven exam periods. With seven, p can't go below 0.016. All 24 measures are in [notebook 03](notebooks/03_everything_else.ipynb), including the ones that didn't move.

## How I tried to break it

- **Trend.** My AI use grew all semester, so each exam is compared only with days within ten days of it.
- **Weekends.** Most exams were on weekends. Removing each weekday's average changes nothing.
- **Fake exams.** I moved the whole exam calendar to 75 other positions. None gives as big a change in messages as the real one.
- **My own choices.** I ran 108 versions of the comparison. All of them say more AI.
- **A model** that sees only earlier days tells exam periods from ordinary days with 71% balanced accuracy. On fake calendars it gets 56% on average. A real signal, but weak.

The first version of these tests was drafted with an AI assistant and had mistakes: p-values that treated days as independent, one missing exam, and a music result caused by a change of data source. The page lists what was wrong and what changed.

## What I can't say

That AI got me my grades. My scores are all between 88 and 99, so there is almost nothing to explain. This is one person and one semester.

## Data

All of it is mine and was collected passively.

| Source | What it records | Days |
|---|---|---|
| [ActivityWatch](https://activitywatch.net/), laptop | active window, only while I'm at the keyboard | 8 Oct to 22 Dec |
| ActivityWatch, phone | app in use, unlocks, songs playing | 7 Nov to 22 Dec |
| Last.fm | songs, until the phone log took over on 18 Nov | 8 Oct to 17 Nov |
| Claude export | time of each message, labelled by course | 1 Sep to 22 Dec |
| [Exam log](data/exams.csv) | date, course, score | 9 midterms |

Window titles, messages, app and song names stay on my computer. The repo only has categories, times and counts.

## Files

- [01 Overview](notebooks/01_overview.ipynb): what data I have and what the semester looks like
- [02 AI and exams](notebooks/02_ai_and_exams.ipynb): the main result and the attempts to break it
- [03 Everything else](notebooks/03_everything_else.ipynb): all 24 measures and the model
- [Methods checklist](docs/methods.md): mistakes this kind of project invites, and what I do about each
- `src/`: pipeline and tests. `site/`: source of the page

```bash
pip install -r requirements.txt
python src/exam_model.py    # about a minute
python src/build_site.py    # writes docs/index.html
```

Hüseyin Enes Duran, DSA210, Fall 2026, Sabancı University
