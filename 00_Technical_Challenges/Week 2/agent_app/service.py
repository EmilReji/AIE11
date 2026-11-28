"""Stage 4: run the agent and shape its messages into the AskResponse contract.

`build_agent` is written for you (it just composes your three stubs). `answer_question`
is YOURS — and it is the real lesson of the week: an agent emits a sprawling list of
messages; an API promises one clean, validated object. You close that gap here.
"""

from pathlib import Path

from langchain_core.messages import HumanMessage
from langchain_core.runnables import Runnable

from .graph import build_agent_graph
from .index import build_retriever
from .schemas import AskRequest, AskResponse, Source, TraceStep
from .tools import build_web_search_tool, make_search_tool, WELLNESS_SEARCH_TOOL_NAME

import json


def build_agent(corpus_path: Path, k: int = 3) -> Runnable:
    """Compose the three stubs into one ready agent. Called ONCE at startup by api.py.

    This is the plumbing that shows how your pieces fit: an index -> a tool over it ->
    a graph that can call the tools. It will raise NotImplementedError until the three
    stubs it calls are filled in.

    The agent gets a second source for free: `build_web_search_tool()` (written for you)
    returns a Tavily tool when `TAVILY_API_KEY` is set, and `None` otherwise. We append it to
    the tool list, so the agent can reach the live web the moment you add a key — and the graph
    needs no change, because `build_agent_graph` takes the whole list.
    """
    retriever = build_retriever(corpus_path, k=k)
    search_tool = make_search_tool(retriever)
    tools = [search_tool]
    web_search = build_web_search_tool()  # None unless TAVILY_API_KEY is set
    if web_search is not None:
        tools.append(web_search)
    return build_agent_graph(tools)


# content = "[Source chunk_id=15 score=0.0]:\nChapter 6: Hydration\n\nWater is essential for virtually every bodily function."
def extract_sources(content: str, sources: list[Source]):
    """
    parse the ToolMessages. Each block the tool emitted starts with
    `[source chunk_id=<n> score=<x>]` (see tools.SOURCE_LINE), followed
    by the chunk text. Turn each block into a Source(chunk_id, score,
    preview=<first ~160 chars>). This is exactly the structured-output
    seam from the notebook: messy text in, typed objects out.
    """
    curr_loop_start = 0
    while curr_loop_start < len(content):
        start_idx = content.find("[source", curr_loop_start)
        if start_idx == -1:
            break
        closed_brace_idx = content.find("]", start_idx)
        if closed_brace_idx == -1:
            break

        source_line = content[
            start_idx + 1 : closed_brace_idx
        ]  # "source chunk_id=<n> score=<x>"

        chunk_id_text = source_line.split(" ")[1]  # chunk_id=<n>
        chunk_id = int(chunk_id_text[chunk_id_text.find("=") + 1 :])  # <n>

        score_text = source_line.split(" ")[2]  # score=<x>
        score = float(score_text[score_text.find("=") + 1 :])  # <x>

        text_start_idx = closed_brace_idx + 1
        next_start_idx = content.find("[source", text_start_idx)
        if next_start_idx == -1:  # at final source in text
            next_start_idx = len(content)

        text = content[text_start_idx:next_start_idx]
        preview_length = 160
        preview = text[:preview_length]

        source = Source(chunk_id=chunk_id, score=score, preview=preview)
        sources.append(source)

        curr_loop_start = next_start_idx
    return sources


def answer_question(request: AskRequest, agent: Runnable) -> AskResponse:
    """Run the agent for one question and build the AskResponse.

    Args:
        request: the validated AskRequest (question + k).
        agent: the compiled graph from build_agent().

    Returns:
        An AskResponse: the final answer, whether retrieval was used, the cited sources,
        and the trace.

    Walk the message list the agent returns and pull four things out of it:

      result = agent.invoke({"messages": [HumanMessage(content=request.question)]})
      messages = result["messages"]

      1. answer         -> the last message's `.content`.
      2. trace          -> one TraceStep per interesting message: an AI message with
                           `.tool_calls` is a "agent" step whose detail names the tool and
                           args; a ToolMessage is a "tools" step whose detail is its result.
      3. used_retrieval -> True if the wellness search tool appears anywhere in the trace.
                           Match it by name: `tools.WELLNESS_SEARCH_TOOL_NAME`.
      4. sources        -> parse the ToolMessages. Each block the tool emitted starts with
                           `[source chunk_id=<n> score=<x>]` (see tools.SOURCE_LINE), followed
                           by the chunk text. Turn each block into a Source(chunk_id, score,
                           preview=<first ~160 chars>). This is exactly the structured-output
                           seam from the notebook: messy text in, typed objects out.

    If web search is enabled (a `TAVILY_API_KEY` is set), its ToolMessages show up in the trace
    too — but they don't match `SOURCE_LINE`, so a parser that keys off that prefix naturally
    skips them. That's correct: `sources` cite the guide; the web step is visible in `trace`.

    Hint: message role is `getattr(msg, "type", None)` -> "human" | "ai" | "tool". Tool calls
    live on `getattr(msg, "tool_calls", None)`. A ToolMessage carries `.name` and `.content`.
    Keep this function pure data-shaping — no model or retriever calls happen here.
    """

    result = agent.invoke({"messages": [HumanMessage(content=request.question)]})
    messages = result["messages"]
    answer = messages[-1].content
    traces: list[TraceStep] = []
    used_retrieval = False
    sources: list[Source] = []

    print("invoked agent successfully and handling messages:")
    for index, message in enumerate(messages):
        tool_calls = getattr(message, "tool_calls", None)
        # find used_retrieval
        if tool_calls:
            for tool_call in tool_calls:
                if tool_call["name"] == WELLNESS_SEARCH_TOOL_NAME:
                    used_retrieval = True

        # find traces
        curr_trace = None
        if message.type == "ai" and tool_calls:
            detail = ""
            for tool_call in tool_calls:
                detail += f"Name: {tool_call["name"]} Args: {tool_call["args"]}\n"
            curr_trace = TraceStep(node="agent", detail=detail)
        elif message.type == "tool":
            detail = f"Content: {message.content}"
            curr_trace = TraceStep(node="tools", detail=detail)

            # populate sources
            if message.name == WELLNESS_SEARCH_TOOL_NAME:
                print("ToolMessage populating sources:")
                search_content = message.content
                extract_sources(search_content, sources)
                print(json.dumps(sources, indent=2, default=lambda obj: obj.__dict__))
        else:
            print("No matching cases:")
        if curr_trace:
            traces.append(curr_trace)
        print(f"Printing message number {index}:\n")
        # print(message)
        print(json.dumps(message, indent=2, default=lambda obj: obj.__dict__))
        print("\n")
    print("ending answer question:\n")

    result = AskResponse(
        answer=answer, trace=traces, used_retrieval=used_retrieval, sources=sources
    )
    print("printing return result:")
    print(json.dumps(result, indent=2, default=lambda obj: obj.__dict__))
    return result
    # raise NotImplementedError("Write answer_question() in agent_app/service.py")
