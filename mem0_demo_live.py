"""
LIVE DEMO — Mem0: the three-step loop, end to end (clean run, no narration)
Seminar: Agentic Memory Systems & Architecture (Aug 6 2026)

This is the on-stage version: no [SAY] lines printed. Narration comes from
you, using terminal-playbook.md / teaching-notes.md. The terminal only shows
the mechanics — retrieved memories, generation, adds, and the memory store.

SETUP (do the day before, and again 30 min before the session):
    pip install mem0ai==0.1.118 openai tiktoken
    # NOTE: mem0ai 2.x changed search()/add() to require filters={"user_id": ...}
    # instead of a bare user_id= kwarg. Pin to 0.1.118 or rewrite this script.
    export OPENAI_API_KEY=sk-...
    python mem0_demo_live.py     # full dry run, confirm all 5 acts pass

RUNNING IT LIVE:
    python mem0_demo_live.py
    The script pauses between acts. Press Enter to advance.

THE FIVE ACTS:
    1  Teach two facts conversationally      -> extraction
    2  Ask an unrelated question             -> retrieval + grounding
    3  Contradict a fact                     -> reconciliation (UPDATE)
    4  Switch to a second user               -> scoping isolation
    5  Count tokens vs replaying history     -> the economic argument

IF IT BREAKS LIVE: switch to the deck's code slide (37) and walk the code;
terminal-playbook.md has the narration table you'd otherwise be reading here.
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
    chat(USER_A, "Hey! Quick intro: I'm vegetarian, and I just moved to Austin.")
    show_memories(USER_A, "after Act 1")
    pause()

    # ---- ACT 2 ------------------------------------------------------
    act(2, "A fresh, unrelated question — watch the recall")
    chat(USER_A, "Can you suggest a good dinner spot for me tonight?")
    pause()

    # ---- ACT 3 ------------------------------------------------------
    act(3, "Contradict a fact — reconciliation, not duplication")
    chat(USER_A, "Actually, I'm not vegetarian anymore — I eat fish now.")
    facts_after = show_memories(USER_A, "after Act 3")
    pause()

    # ---- ACT 4 ------------------------------------------------------
    act(4, "A second user against the same store — scoping")
    chat(USER_B, "What do you know about my diet?", record=False)
    show_memories(USER_B, "second user")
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
    pause()

    # ---- CLOSE ------------------------------------------------------
    act(0, "Recap")
    print(f"\n      Final facts for {USER_A}:")
    for f in facts_after:
        print(f"        * {f}")
    print("\n      Back to the slides.\n")
