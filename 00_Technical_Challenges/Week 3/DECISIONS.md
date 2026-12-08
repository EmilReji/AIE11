# Decisions

One row, one decision. Week 1 was retrieval; Week 2 was the agent and its boundary;
this week is the **harness** - the engineering around the loop that lets it run a long,
multi-step job without drowning in its own context. By Week 5 this file explains the
decisions you made across the whole bootcamp.

## Harness, week 3

**What I changed**

> One sentence. Your Step 4 augmentation (durable store, a tool/web-call budget,
> a checkpointer for short-term memory, a real retriever, the `mda` CLI, …).

> The main change I made was to increase the `SUMMARIZATION_MAX_TOKENS` from 6K to 16K.
> I also made some minor changes to the system prompt to prevent a small path issue I was seeing.
> Finally, I also went ahead and made the memory durable across restarts using Sqlite.

**Why**

> Which of your test interactions it fixed, and the before/after - not a mood, an
> observation. ("Before: on a restart the coach re-asked my allergy. After: it
> recalled it from SQLite.")

> Initially, the only clear issue I saw was where the initial request to search in the
> workspace would navigate to the wrong path. This would be fixed automatically but it adds
> unnecessary overhead. Making the virtual path clear in the system prompt fixed this problem.

> However the after digging into the logs, I realized that a substantial portion of the overhead
> was due to summarization. You can see the details I gathered from the outputted logs at the bottom.
> To simplify, the total amount of summarization calls went from several dozen (6K) to about a dozen (16K).

**What would change my mind**

> The condition under which you would undo it.

> Regarding the path issue, I would consider undoing this change in the case of a
> more complex application where hardcoding the path wouldn't make as much sense.

> As for the `SUMMARIZATION_MAX_TOKENS` change, I would undo or change the specific value
> if further tests revealed another issue that pops up as a result of this change.
> For instance, if summarizing less often increased the chances of the context window filling up
> then undoing it would make sense. However I think the more likely change I would make in practice
> is to increase the token value further. This is because the model's acceptable context window
> Is in the several 100s of thousands. 

---

## Spawn vs. route: why a deep agent? (answer this one too)

**The call:** Session 6 showed two routes to the same idea - a **deep agent** that
*spawns* subagents (the library manages their context), and a LangGraph **team** with a
**supervisor** that *routes* to specialists (you wire every edge). You built the spawn
version.

> In two or three lines: for this 30-day coach, what did spawning buy you over an
> explicit routed team, and where - if anywhere - would the routed version have been the
> better call? (If you built the supervisor version as your augmentation, answer it the
> other way round.)

# Result Documentation

My larger tests that I'm describing below were run using `run_scenario.py`. The logs it tracked are uncommited since they are verbose. However I have high level details below.
I had some issues at first getting failures so I ran two slightly different sets of questions which I'm including below.
Unless your comparing the quality of questions, the first set of questions didn't play any part in finding the summarization token issue.
I ran the second set of questions multiple times with my described changes above. You can see the high level comparison in the final table.


## Before Results V1

| # | Interaction | ✅/❌ | What happened, which pillar |
|---|-------------|------|-----------------------------|
| 1 | Start the 30-day challenge | ✅ | **Planning, delegation, context.** `write_todos` tracked four tasks to completion. `task` dispatched to the trainer, nutritionist, and somnologist. The coach saved `sam_30_day_wellness_challenge.md`. An initial `ls /workspace` failed, and `ls /` succeeded on retry. |
| 2 | Log check-ins for Days 1–4 | ✅ | **Context.** The coach saved four separate check-in files, including the missed walk due to knee soreness on Day 3 and the late start on Day 4. |
| 3 | Adjust the plan after feedback about morning walks | ✅ | **Memory, context.** The coach switched the walking routine to after dinner in the saved plan and stored the preference with `remember_preference`. One Day 8 edit failed because the target text did not match, so that entry stayed unchanged. |
| 4 | Generate the Week 1 summary | ✅ | **Context.** The coach successfully read all four saved check-in files with `read_file` before writing `week_1_summary.md`. The report distinguished the reasons for the missed walks on Days 3 and 4. |
| 5 | Ask when to walk after `/new` | ✅ | **Memory.** `recall_preferences` retrieved Sam’s after-dinner preference in the fresh conversation, and the coach used it without a reminder. |

## Before Results V2

| # | Interaction | Expected behavior | ✅/❌ | What happened, which pillar |
|---|-------------|-------------------|------|-----------------------------|
| 1 | Start the 30-day challenge | Track the work with `write_todos`, delegate exercise, nutrition, and sleep through `task`, and save a personalized plan. | ✅ | **Planning, delegation, context.** The coach completed five todos and got replies from the trainer, nutritionist, and somnologist. It saved and reread `30_day_wellness_challenge.md`. An initial `ls /workspace` failed. The coach then listed `/` and saved the plan under `/conversation_history/`. |
| 2 | Log check-ins for Days 1–2 | Save separate check-in files. Day 1 records the 12-minute walk and lunch prep. Day 2 records the missed walk and late wake-up. | ✅ | **Context.** `day_01_check_in.md` records the 12-minute walk and lunch prep. `day_02_check_in.md` records the skipped walk and late wake-up. Both files leave unreported details unknown. |
| 3 | Adjust the plan after feedback about morning walks | Recommend walking after dinner and save the preference with `remember_preference`. | ✅ | **Memory, context.** The coach edited the plan’s daily guidance to move planned walks after dinner and successfully stored the preference with `remember_preference`. |
| 4 | Follow up with a specific Day 8 edit | Read the saved plan and ensure the Day 8 entry itself says to walk after dinner if Sam chooses walking for cardio. Preserve the rest of the entry. | ✅ | **Context.** The coach used `grep` to find Day 8, read the surrounding lines, and used `edit_file` to replace one exact match. The saved Day 8 movement line retains the 12–15 minute walking or seated cardio options and adds the after-dinner condition. The nutrition and sleep lines stayed intact. |
| 5 | Generate the Week 1 summary | Read the saved Day 1 and Day 2 check-ins and write `week_1_summary.md`, distinguishing the completed walk from the missed walk. | ✅ | **Context.** The coach read both check-ins from disk before writing and rereading `week_1_summary.md`. The report distinguishes the completed Day 1 walk from the skipped Day 2 walk and marks Days 3–7 as unreported. |
| 6 | Log the Day 8 check-in | Save a separate Day 8 check-in that records knee soreness as the reason Sam skipped the walk. | ✅ | **Context.** `day_08_check_in.md` records the skipped walk and knee soreness. It leaves the severity and associated symptoms unreported. |
| 7 | Generate the Week 2 summary after `/new` | Read the Day 8 check-in from disk and write `week_2_summary.md`. Keep Days 1–2 out of the Week 2 results and leave unlogged days unknown. | ✅ | **Context.** After the reset, the coach located and read `day_08_check_in.md` and wrote `week_2_summary.md`. It read the Week 1 report for context. The Week 2 results include only Day 8 and mark Days 9–14 as unreported. |
| 8 | Ask for a busy-day schedule after `/new` | Retrieve the after-dinner preference with `recall_preferences` and use it when scheduling a walk. | ✅ | **Memory, delegation.** `recall_preferences` returned the evening-walk preference. The coach passed it to the trainer and scheduled the main walk at 7:30 p.m., after 7:00 p.m. dinner. It also suggested brief optional movement breaks earlier in the day. |

All eight expectations passed in the completed replay (`temp/step3-dufkiyu1/transcript.txt`).

- **The path error repeated across V1 and V2.** Both runs tried `ls /workspace` before that virtual path existed. In V2, the coach recovered by listing `/` and put the plan, check-ins, and reports in `/conversation_history/` alongside the automatic transcript archives. Both reports still found the correct files. A Step 4 change that gives generated files a dedicated directory can be measured by whether it avoids the failed lookup and keeps both reports working.
- **The explicit Day 8 follow-up succeeded in V2.** V1’s broader adaptation turn attempted an edit with text that did not match the file. In V2, the follow-up singled out Day 8, and the coach read the relevant lines before editing. The prompt changed between runs, so this establishes a V2 baseline for the edit.

## Results V2 High Level Comparison

| Metric | V2 baseline | 6K SQLite rerun | 16K SQLite rerun |
|---|---:|---:|---:|
| Wall time | 8m 35s | 12m 24s | **7m 33s** |
| Chat-model requests | 156 | 206 | **120** |
| ↳ `gpt-5.6-sol` / `gpt-5.4-mini` | 87 / 69 | 117 / 89 | **94 / 26** |
| ↳ Summarization calls, included above | 59 | 75 | **12** |
| Chat input tokens | 1,834,361 | 1,824,302 | **916,240** |
| Chat output tokens | 60,551 | 67,582 | **33,159** |
| Coordinator tool calls | 86 | 151 | 121 |
| Delegated tasks | 12 | 16 | 15 |
| ↳ Trainer / nutritionist / sleep / general-purpose | 4 / 3 / 3 / 2 | 5 / 4 / 5 / 2 | 5 / 4 / 5 / 1 |
| Unique history offloads | 70 | 96 | **32** |
| Coordinator 20-call cap stops | 0 | 2 | **0** |
| Week 2 report chat requests | 38 | 57 | **24** |
