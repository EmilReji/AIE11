# Decisions

One row, one decision. Week 1 was retrieval; this week is the agent and its boundary. By
Week 5 this file explains the decisions you made across the whole bootcamp.

## Agentic search, week 2

**What I changed**

> One sentence. Your Step 4 augmentation (loop cap, scope router, structured output,
> streaming, memory, reranking, …).

My step 4 augmentation was to add real similarity scores into `agent_app/tools.py`.

**Why**

> Which of your 10 failures it targeted, and the before/after — not a mood, a measurement.

While I believe adding real similarity scores should help every question pick more accurate chunks, it was targeted towards my 2nd question. The 2nd question asked a couple varying questions that would hit multiple chunks. Beforehand, only one tool call was made which meant that the 3 chunks that were chosen didn't fully answer the varying questions. After the scores were added, one tool call was made per question which lead to 9 chunks getting used to answer the questions.

**What would change my mind**

> The condition under which you would undo it.

While I don't think there is any downside to having scores, I am uncertain about if the scores are what caused the 2nd question's answer to improve. Its possible that another change such as forcibly splitting multiple questions and making tool calls per question might be the better approach. If thats the case, I would probably change the step 4 augmentation.

---

## Structured I/O: dataclass vs. Pydantic (answer this one too)

**The call:** the API contract in `schemas.py` is Pydantic, not a `@dataclass` like Week 1's `Hit`.

> In one or two lines: what does Pydantic give a FastAPI app that a dataclass does not, and
> where (if anywhere) would a plain dataclass still have been the right tool here?

Pydantic handles runtime concerns such as validation of incoming values which makes it important for APIs.

`@dataclass` handles reducing boilerplate code you need to write by generating special methods like __init__ for the class you put it above. `@dataclass` doesn't handle any runtime concerns.

You would use `@dataclass` over Pydantic for a tool that doesn't require runtime validations. Pydantic adds overhead that might not be needed for a simple internal tool.

## Questions

| Question | Expectation | Actual |
| --- | --- | --- |
| How can I reduce attack vectors on my react redux front end UI? How can I reduce attack vectors on my RAG application? | This question should hit multiple chunks to cover the two separate questions. | As expected, this question hit multiple chunks. However it also made 2 sets of tool calls per question (total of 4 tool calls with 3 chunks per tool call). While this wasn't what I predicted, I believe its the better outcome. |
| How do HTTPS and TLS relate? How should code with concurrency need to be kept safe? How should UUIDs be used? | Same as first question. | This question worked closer to my initial estimation. However unlike the first question, it didn't make multiple requests, likely because my questions were a bit more specific. It also seems like given the chunks retrieved that the model filled in most of the details. |
| What cybersecurity vulnerabilities were disclosed this week? | This question requires updated information not present in the data source so a web search should be triggered after retrieval. | This question worked as expected. |
| What is the last remote code execution vulnerability that occured? | Same as question 3. | This question worked as expected. |
| How do I avoid SQL injection attacks when writing JavaScript code? | Not 100% certain if it will trigger a web search or not since the LLM may be able to provide this information itself after not finding it in the data source. The question shouldn't be rejected since its software development related. | This question ended up using the LLM's knowledge on JS to give specific examples in conjunction with the general SQL injection information from the data source. |
| How do I write a for loop in Python? | Same as question 5. However since this isn't security related at all like question 5, it falls under software development far more. | Same as question 5. |
| Hi, how are you doing? | This question should fall into the category of a simple LLM answer without RAG. | This question worked as expected. |
| How many digits does pi have? | Same as question 7. | This question worked as expected. |
| What year is it? | Same as question 7 although it may do a web search since it would ideally require up to date information. | No web search was done. However it got the correct year. This may be a case where forcing a web search would be more useful |
| Where am I located? | Should say that it doesn't know. | This question worked as expected. |
