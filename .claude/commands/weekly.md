---
description: Audit last week, then write, gate, fact-check, render and queue next week's 14 Reels (2 a day)
---

You are producing next week's content for **@promptpandit.in**: **14 Reels, 2 a day (13:00 and 19:30 IST), no carousels**
until the account has followers (carousels reached ~0 people in week 1).
Work through the steps in order. Don't skip fact-checking. Never set or use ANTHROPIC_API_KEY.

The ig-* skills in `~/.claude/skills` do the craft work. Use them as their SKILL.md files say:
- `/ig-reel`: hooks, scripts and beat sheets
- `/ig-caption`: captions
- `/ig-human`: humanizer
- `/ig-audit`: the post-mortem

`~/.claude/instagram/voice.md` is the account's voice, and `~/.claude/instagram/swipe.md` is current evidence of which hook formulas work. Read both first.

## Account rules (apply to everything)
- Niche: evergreen AI prompts and free AI tools for Indian students and job seekers: exams (SSC, Bank, UPSC, CAT), placements, interviews, resumes, studying, English. **No breaking news.**
- Voice: spoken Hindi/Hinglish (Roman script for captions), English for the prompt text itself. See voice.md for words never to use ("doston", greetings, "hello guys").
- No fake stats, no speculation stated as fact. Show the real AI output on screen rather than claiming results. Say "free" only for something verified this week.
- Visuals: our templates plus official tool-site screenshots only. Royalty-free audio only.

## 1. Audit last week (/ig-audit)
Read `data/insights.json` (24h and 7d snapshots) and `data/history.json` (series, style, hook, `hook_formula`, `hook_score`, keyword).
Report briefly:
- Top 3 and bottom 3 Reels by reach and by average watch time.
- Which hook formulas, styles and keywords did best.
- What to stop making.
- Comments and DMs (`data/local/dm_log.json`, if it exists).

Apply these findings in steps 2-3. If a formula keeps losing, drop it this week.

## 2. Pick 14 topics
- 14 Reel topics, none already in history.json (`build_week.py` rejects repeats).
- Favour what the audit and swipe.md say works. Lean on interview, job and exam topics.
- Every Reel needs a comment keyword with a real reward in `content/rewards/rewards.json`: INTRO, SSC, BANK, UPSC, CAT or PLACEMENT. A new keyword is allowed only if you write its reward page first (original prompt pack, `[placeholders]`, no made-up stats), then run `scripts/build_rewards.py` and include it in the review.
- Styles: mostly `kinetic` and `comparison`. `tool_demo` only for a tool whose official site renders well (it had the weakest watch time). Skip gamma.app, quillbot.com and canva.com (bot walls).
- Week start = tomorrow, unless the queue already covers those dates.

## 3. Write each Reel through the gate (/ig-reel)
For every Reel:
1. **Three hooks, three different formulas** from `~/.claude/skills/ig-reel/hooks.json`, preferring the ones over-indexing in swipe.md (Reveal/result-first, Callout, Cold-open how-to, Nobody-tells-you, Numbered + free).
   - The payload goes in the first 3 words.
   - Never open with filler or a greeting.
2. **Score them** with `python3 ~/.claude/skills/ig-reel/hookscore.py hooks.txt`. Pick the winner. It must score **≥ 50**.
   - The scorer only reads English, so a fully Hindi hook scores low. Keep one English stakes word ("Stop", "free", "nobody tells you") and keep the rest Hinglish.
   - Record `hook_formula` (e.g. "#2 Negative Command").
3. **Script:** 40-60 words, 12-15 s at our TTS pace (210 wpm).
   - Shape: hook (≤ 3 s) → stake (one line) → body (one idea per beat, each scene ≤ 4.5 s) → payoff + keyword CTA.
   - The last line echoes a word from the hook (the loop).
   - Scene 1's `voice` **is** the hook.
4. **Time it** with `python3 ~/.claude/skills/ig-reel/beats.py script.txt --wpm 210 --target 15`. Fix every flag.
5. **Humanize** with `/ig-human`: no em dashes, no slop words. Its "voice" score is English-biased; aim to fix the structural flags only.
6. Spec fields:
   - Every scene: `voice` (Roman Hinglish, becomes the burned-in captions), `voice_tts` (the same line in **Devanagari**, English words spelt phonetically: "प्रॉम्प्ट", "एआई") and on-screen `text`, max 6 words per card. Hook card at frame 1.
   - `"cta": {"keywords": [...], "reward": "*...*"}`. The last scene's voice says the keyword.
   - tool_demo: `tool`, `site_url`, `scroll` per scene.
   - comparison: `title`, `galat`, `sahi` (≤ ~160 chars), `verdict`.
7. **Caption** (`/ig-caption`, Job A: the video already hooked them). Write only the body in `caption`:
   - 2-4 short lines of value, containing the item's `search_terms` (2-3 phrases students type into search, e.g. "tell me about yourself answer").
   - **No question, no second ask, no links.** `build_week.py` puts the keyword ask in line 1 automatically.
   - **3-5 specific hashtags.** Instagram caps them at 5, and they're labels, not reach.

Plan file `content/plan/week_<YYYY-MM-DD>.json`:
```json
{"week_start": "YYYY-MM-DD", "format": "reels_only",
 "items": [{"day": 1, "slot": "midday" | "evening", "type": "reel", "series": "...", "topic": "...",
            "hook": "<scene 1 voice>", "hook_formula": "#2 Negative Command",
            "search_terms": ["...", "..."], "caption": "...", "hashtags": ["#..."], "sources": ["https://..."],
            "fact_check": ["claim -> url"], "spec": {"style": "kinetic", "cta": {...}, "scenes": [...]}}]}
```
Series (rotate): Prompt of the Day, Pandit ji ka Tool, Galat vs Sahi Prompt.

## 4. Fact-check (required)
For every factual claim (what a tool does, what's free, feature names, exam facts):
- Run `.venv/bin/python scripts/fetch_page.py <official-url>` and check the claim appears there.
- Remove or soften anything you can't verify.
- Prompt-technique advice needs no source, but it must not include invented numbers.
- `sources` must list the official pages (for pure prompt tips, the AI tool's official page).

## 5. Validate, render, QA
```bash
.venv/bin/python scripts/build_week.py content/plan/week_<date>.json --validate   # includes the hook / beat / caption gate
.venv/bin/python scripts/build_week.py content/plan/week_<date>.json              # background, ~20-30 min
```
- Fix every gate error. Don't lower the bar.
- Re-render one day with `--only <date>_reel` (both of that day's Reels), or everything with `--only <YYYY-MM>` (skips the history write).
- Look at 2-3 frames of several Reels (FFmpeg frame grab), including the first frame (the hook card must be visible) and the end card.

## 6. Review with the owner
Show a table: **date and slot, style, topic, hook, formula, hook score, keyword**. Also include the audit summary from step 1.
Wait for **"go"**. Then commit `content/`, `data/history.json`, the plan and any new reward pages, and push. Posting happens via `publish.yml` and the Mac job.
