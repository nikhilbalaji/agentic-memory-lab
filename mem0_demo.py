"""
LIVE DEMO — Mem0: the three-step loop, end to end
Seminar: Agentic Memory Systems & Architecture (Aug 6 2026)

SETUP (do the day before, and again 30 min before the session):
    pip install mem0ai==0.1.118 openai tiktoken
    # NOTE: mem0ai 2.x changed search()/add() to require filters={"user_id": ...}
    # instead of a bare user_id= kwarg. Pin to 0.1.118 or rewrite this script.
    export OPENAI_API_KEY=sk-...
    python mem0_demo.py          # full dry run, confirm all 5 acts pass

RUNNING IT LIVE:
    python mem0_demo.py
    The script pauses between acts. Press Enter to advance.
    Each act prints a [SAY] line - that is your narration cue. You can read
    it verbatim; it is written to be spoken.

THE FIVE ACTS:
    1  Teach two facts conversationally      -> extraction
    2  Ask an unrelated question             -> retrieval + grounding
    3  Contradict a fact                     -> reconciliation (UPDATE)
    4  Switch to a second user               -> scoping isolation
    5  Count tokens vs replaying history     -> the economic argument

IF IT BREAKS LIVE: switch to the deck's code slide (37) and walk the code;
every act's expected output is described in the [SAY] lines below.
"""

import textwrap

from mem0 import Memory
from openai import OpenAI

USER_A = "demo-nikhil"
USER_B = "demo-second-user"
MODEL = "gpt-4o-mini"

memory = Memory()  # local vector store by default
client = OpenAI()

# Full transcript, kept only so Act 5 can price the "replay everything" baseline.
transcript: list[dict] = []


# ----------------------------------------------------------------------
# presentation helpers
# ----------------------------------------------------------------------
def act(number: int, title: str) -> None:
    print("\n" + "=" * 68)
    print(f"  ACT {number} — {title}" if number else f"  {title}")
    print("=" * 68)


def say(line: str) -> None:
    """Narration cue - read this out loud."""
    print("\n[SAY] " + textwrap.fill(line, 64, subsequent_indent="      "))


def pause() -> None:
    input("\n      [Enter to continue]")


def count_tokens(text: str) -> int:
    try:
        import tiktoken

        return len(tiktoken.get_encoding("cl100k_base").encode(text))
    except Exception:
        return len(text) // 4  # rough fallback, fine for a live comparison


def show_memories(user_id: str, label: str) -> list[str]:
    print(f"\n      --- MEMORY STORE: {user_id} ({label}) ---")
    stored = memory.get_all(user_id=user_id)
    results = stored.get("results", stored) or []
    if not results:
        print("        (empty)")
    for m in results:
        print(f"        * {m['memory']}")
    return [m["memory"] for m in results]


# ----------------------------------------------------------------------
# the loop being demonstrated
# ----------------------------------------------------------------------
def chat(user_id: str, message: str, record: bool = True) -> str:
    # 1. SEARCH — pull memories relevant to this message
    found = memory.search(query=message, user_id=user_id)
    facts = "\n".join(f"        - {m['memory']}" for m in found["results"])
    print(f"\n      [1. RETRIEVED MEMORIES]\n{facts or '        - (none)'}")

    system_prompt = (
        "You are a helpful assistant. Answer in two sentences or fewer.\n"
        f"Known facts about this user:\n{facts or '(none)'}"
    )

    # 2. GENERATE — retrieved facts land in the system prompt
    reply = (
        client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message},
            ],
        )
        .choices[0]
        .message.content
    )
    print("\n      [2. GENERATE]")
    print(f"      USER      > {message}")
    wrapped = textwrap.fill(reply, 58, subsequent_indent="                  ")
    print(f"      ASSISTANT > {wrapped}")

    # 3. ADD — extraction + reconciliation run on the exchange
    turns = [
        {"role": "user", "content": message},
        {"role": "assistant", "content": reply},
    ]
    memory.add(turns, user_id=user_id)
    print("\n      [3. ADD] extraction + reconciliation complete")

    if record:
        transcript.extend(turns)
    return reply


# ----------------------------------------------------------------------
# the show
# ----------------------------------------------------------------------
if __name__ == "__main__":
    memory.delete_all(user_id=USER_A)
    memory.delete_all(user_id=USER_B)

    # ---- ACT 1 ------------------------------------------------------
    act(1, "Teach the agent two facts, conversationally")
    say(
        "No 'remember this' command, no schema, no database design. I'm just "
        "talking to it the way anyone talks to a chatbot. Watch the memory "
        "store afterwards."
    )
    chat(USER_A, "Hey! Quick intro: I'm vegetarian, and I just moved to Austin.")
    show_memories(USER_A, "after Act 1")
    say(
        "Two atomic facts, not a transcript. An LLM read that sentence and "
        "distilled it. That's the extraction stage from the pipeline diagram — "
        "and it ran inside the add() call."
    )
    pause()

    # ---- ACT 2 ------------------------------------------------------
    act(2, "A fresh, unrelated question — watch the recall")
    say(
        "I'm not going to mention food preferences or my city. Watch the "
        "RETRIEVED MEMORIES block before the answer — that's the read path, "
        "and it makes zero LLM calls."
    )
    chat(USER_A, "Can you suggest a good dinner spot for me tonight?")
    say(
        "Both facts came back and grounded the answer. Note what did NOT "
        "happen: we never replayed the earlier conversation. We shipped a few "
        "distilled lines instead."
    )
    pause()

    # ---- ACT 3 ------------------------------------------------------
    act(3, "Contradict a fact — reconciliation, not duplication")
    say(
        "This is the part plain RAG never does. A vector store would happily "
        "keep both statements and retrieve them together. Watch the fact count."
    )
    chat(USER_A, "Actually, I'm not vegetarian anymore — I eat fish now.")
    facts_after = show_memories(USER_A, "after Act 3")
    say(
        "The old diet fact got retired, not left sitting there contradicting "
        "the new one. That's the UPDATE branch of the reconciliation LLM. "
        "This is the difference "
        "between an agent that keeps up and one that congratulates your client "
        "on being single six months after his wedding."
    )
    pause()

    # ---- ACT 4 ------------------------------------------------------
    act(4, "A second user against the same store — scoping")
    say(
        "Same process, same vector store, different user_id. If isolation is "
        "not enforced on every read and write, this is where a memory system "
        "leaks one customer's data into another's session."
    )
    chat(USER_B, "What do you know about my diet?", record=False)
    show_memories(USER_B, "second user")
    say(
        "Nothing from the first user. Every search and every add carries the "
        "scope key. In a multi-tenant deployment that key is your security "
        "boundary — treat it like one."
    )
    pause()

    # ---- ACT 5 ------------------------------------------------------
    act(5, "The economic argument, measured")
    probe = "What should I cook this weekend?"
    retrieved = memory.search(query=probe, user_id=USER_A)["results"]
    memory_ctx = "\n".join(f"- {m['memory']}" for m in retrieved)
    replay_ctx = "\n".join(f"{t['role']}: {t['content']}" for t in transcript)

    mem_tokens = count_tokens(memory_ctx)
    replay_tokens = count_tokens(replay_ctx)
    saved = 100 * (1 - mem_tokens / replay_tokens) if replay_tokens else 0

    print(f"\n      Memory-injected context : {mem_tokens:>5} tokens")
    print(f"      Full history replay     : {replay_tokens:>5} tokens")
    print(f"      Reduction               : {saved:>5.1f}%")
    say(
        f"On a four-turn toy conversation memory is already about {saved:.0f} "
        "percent cheaper. Now extrapolate: this gap widens every single turn, "
        "because replay grows without bound and distilled memory does not. "
        "That is the whole economic case in one number."
    )
    pause()

    # ---- CLOSE ------------------------------------------------------
    act(0, "Recap")
    say(
        "Everything you just watched — extraction, reconciliation, storage, "
        "retrieval, injection, scoping — ran behind exactly two calls: "
        "memory.search and memory.add. That's the whole integration surface."
    )
    print(f"\n      Final facts for {USER_A}:")
    for f in facts_after:
        print(f"        * {f}")
    print("\n      Back to the slides.\n")
