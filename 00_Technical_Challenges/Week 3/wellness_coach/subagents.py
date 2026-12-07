"""Pillar ③ - Delegation: specialists the coordinator can spawn.  ✏️ YOURS TO WRITE.

A single agent with "exercise + nutrition + sleep + research" crammed into one
prompt gets muddled and its context fills with everyone's tool output. The Deep
Agents answer (Task 7, Task 12) is **subagents**: the coordinator hands a sub-job
to a specialist that runs in its *own fresh context window* via the built-in
``task`` tool, and only the specialist's answer comes back - not its scratch work.

A subagent is just a dict. You return a list of them.

Reference: Deep Agents notebook, Task 7 (``research_subagent`` / ``writing_subagent``)
and Task 12 (the ``specialist(...)`` helper building three domain experts).
"""

from __future__ import annotations

from langchain_openai import ChatOpenAI
from deepagents import SubAgent

# from langchain_tavily import TavilySearch


def build_specialists(worker: ChatOpenAI, tools: list) -> list[SubAgent]:
    """Return **at least two** specialist subagent definitions.

    Each specialist is a dict with these keys:

        - ``name``:         short identifier the coordinator delegates to.
        - ``description``:  one line - *when* the coordinator should pick this one
                            (the coordinator routes on this, so make it crisp).
        - ``system_prompt``: the specialist's focused instructions, including
                            Sam's constraints (bad knee → no high-impact;
                            peanut allergy → no peanuts).
        - ``model``:        the ``worker`` model (cheap, context-isolated).
        - ``tools``:        (optional) tools this specialist may use, e.g. web
                            search or the guide tool from ``tools``.

    Args:
        worker: the cheap model to staff specialists with.
        tools: shared tools (guide search, web search) you may hand to specialists.

    Returns:
        A list of two or more such dicts. The 30-Day Challenge wants at least an
        **exercise** specialist and a **nutrition** specialist; a **mindfulness
        / sleep** one is a natural third.

    Hint:
        Keep each prompt narrow - that focus is the whole point. Copy the shape
        from Deep Agents Task 12's ``specialist(name, desc, expertise)`` helper,
        then write prompts in your own words.
    """
    # tavily = TavilySearch(max_results=3) # TODO: add tavily

    trainer_subagent: SubAgent = {
        "name": "trainer",
        "description": "Handle gathering exercise-related information.",
        "system_prompt": (
            "You are an exercise and training expert who has both complex medical knowledge and practical exercise training knowledge. "
            "You write supportive, well-structured wellness content using the tools at your disposal. "
            "Use headings and bullets. Respect the user's constraints (for example, avoid high-impact exercises for knee problems) but make the tradeoffs of said constraints clear."
        ),
        "tools": tools,
        "model": worker,
    }

    nutritionist_subagent: SubAgent = {
        "name": "nutritionist",
        "description": "Handle gathering nutrition and dietary guidance information.",
        "system_prompt": (
            "You are a nutritionist and dietician who has both complex medical knowledge and practical nutrition and diet consultation knowledge. "
            "You write supportive, well-structured wellness content using the tools at your disposal. "
            "Use headings and bullets. Respect the user's constraints (for example, a peanut allergy) but make the tradeoffs of said constraints clear."
        ),
        "tools": tools,
        "model": worker,
    }

    somnologist_subagent: SubAgent = {
        "name": "somnologist",
        "description": "Handle gathering sleep-related information.",
        "system_prompt": (
            "You are a somnologist and sleep expert who has both complex medical knowledge and practical sleep technology knowledge. "
            "You write supportive, well-structured wellness content using the tools at your disposal. "
            "Use headings and bullets. Respect the user's constraints (for example, odd working hours) but make the tradeoffs of said constraints clear."
        ),
        "tools": tools,
        "model": worker,
    }

    subagents = [trainer_subagent, nutritionist_subagent, somnologist_subagent]
    return subagents

    # raise NotImplementedError("subagents.py: implement build_specialists (Pillar ③)")
