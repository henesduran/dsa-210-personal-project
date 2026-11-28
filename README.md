# How I Study When It Counts

**A semester of my own attention, sleep, music and AI use, measured across three devices.**

DSA210 Fall 2026 term project · Hüseyin Enes Duran · Sabancı University

> Status: project proposal. Data collection is ongoing; analysis has not started yet.

## Why this project

Since October I have been passively logging everything I do on my laptop and phone, plus every song I listen to. Midterm season landed right in the middle of it: five exams between November 14 and 30, all with known dates and scores.

That gives me something most personal-data projects lack: real outcomes. Instead of asking "how much screen time do I have", I can ask how my behaviour actually changes when an exam is coming, and whether any of it lines up with how I did.

One early observation shaped the direction. Skimming the raw exports, a large share of my desktop time goes to chatting with AI assistants, and my messages to Claude went from a few dozen a week in early October to several hundred a week by late November. So AI use is not a side variable here. It sits at the centre of the project.

## Research questions

1. **AI use.** When did my AI use change, how sharply, and does it line up with the exam calendar? Does the mix of AI chat vs. reading course material differ between courses, and does that relate to my results?
2. **Attention.** Before an exam, does my work get more focused (longer uninterrupted blocks, fewer app switches) or more fragmented? How often does my phone interrupt a focused desktop session, and how long do I take to come back?
3. **Sleep.** I don't wear a sleep tracker. Can I estimate when I fall asleep and wake up from the moment all three devices go quiet, and do I sleep less before exams?
4. **Music.** Does *how* I listen (session length, repeat rate, new vs. familiar artists, silence) change between deep work, idle time and exam periods?

## Data

All data belongs to me and was collected passively.

| Source | What it records | Coverage |
|---|---|---|
| [ActivityWatch](https://activitywatch.net/) (Windows laptop) | Active window (app + title), AFK status | Oct 8 → present, 52 days |
| ActivityWatch (Android phone) | Foreground app, screen unlocks, media, browser | Nov 7 → present, 22 days |
| Last.fm via Pano Scrobbler | Every track played (YouTube Music) | Oct 8 → present, ~4.8k scrobbles |
| Claude data export | Timestamps and topics of my conversations | Sep 1 → present, ~3.4k of my messages |
| Google Takeout | Chrome history, Gemini activity, YouTube history, calendar | requested |
| Exam log (manual) | Date, course, score | 5 midterms, finals to be added |

Collection continues through the final exam period, which should roughly double the number of exam events.

## Planned approach

- **One timeline.** Merge all sources into a single event table on a shared clock, with laptop usage clipped to non-AFK periods (the raw window log overstates usage because the PC often sits on the lock screen).
- **Two-axis labels.** Every event gets an *activity* (AI chat, coding, course material, social, short video, ...) and a *context* (which course, research, career, other), using rules plus manual corrections on the titles that cover most of the time.
- **Derived variables.** Focus blocks, app-switch rate, cross-device interruptions, estimated sleep window, listening sessions.
- **Analysis.** Exam windows vs. ordinary days, change-point detection on AI usage, comparisons across courses. With only a handful of exams, I will focus on day and hour level patterns and treat exam-level comparisons as descriptive.

