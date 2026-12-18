# Terminal Playbook — Live Mem0 Demo
**For the "Live Demo (Mem0)" block, slides 36–38, ~10:09–10:27 CT**

This is the condensed, terminal-only playbook for the demo. Keep this open in a second window (not shared on screen) while the demo terminal is what the audience sees.

---

## 1. Night-before setup (one time)

```bash
cd ~/Desktop/agentic-mem-seminar
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "mem0ai==0.1.118" openai tiktoken
```

> mem0ai's latest release (2.x) changed its API and breaks this script — stay pinned to `0.1.118`. Don't `pip install --upgrade mem0ai` for any reason before Thursday.

Store your key in a file instead of typing it raw in the terminal (typing `export OPENAI_API_KEY=sk-...` directly puts the key in your shell history):

```bash
echo 'export OPENAI_API_KEY="sk-...your-key..."' > ~/.mem0_demo_env
chmod 600 ~/.mem0_demo_env
```

---

## 2. Morning-of dry run (do this once, ~30 min before)

```bash
cd ~/Desktop/agentic-mem-seminar
source .venv/bin/activate
source ~/.mem0_demo_env
python mem0_demo_live.py
```

`mem0_demo_live.py` is the on-stage script — same demo, but it doesn't print any narration, just the mechanics (retrieved memories, generate, add, memory store). You narrate from the table below.

There's also `mem0_demo.py` (unchanged), which prints its narration inline as `[SAY]` lines — useful once beforehand if you want to rehearse timing against the script's own cues, but don't run that one on stage.

Press Enter through all 5 acts of `mem0_demo_live.py`. Confirm:
- Act 1 store shows exactly 2 facts (vegetarian, Austin)
- Act 3 store does **not** contain the word "vegetarian" as its own leftover fact alongside "eats fish" — a residual `Is vegetarian` line means reconciliation didn't fire that run (it's occasionally flaky; see Troubleshooting)
- Act 5 prints a reduction percentage in the 70–90% range

This also warms up imports and gets you today's real token numbers for Act 5, in case anyone asks.

**Terminal window prep:** font 18pt+, dark theme, sized so the full output block is visible with no scrolling.

---

## 3. Right before you switch to the terminal (on stage)

```bash
cd ~/Desktop/agentic-mem-seminar
source .venv/bin/activate
source ~/.mem0_demo_env
python mem0_demo_live.py
```

The script resets both demo users at startup (`delete_all`), so it's safe to run fresh every time — no manual cleanup needed between the dry run and the live run.

---

## 4. What to run and say, act by act

This table **is** your narration script now — the terminal itself stays silent on that front. Read from here (or from memory).

| Act | What happens on screen | Say (short version) |
|---|---|---|
| **1 — Teach** | You: *"Hey! Quick intro: I'm vegetarian, and I just moved to Austin."* Store shows 2 atomic facts. | "No 'remember this' command, no schema. I'm just talking to it. That's the extraction stage — it ran inside `add()`." |
| **2 — Recall** | You: *"Can you suggest a good dinner spot for me tonight?"* Retrieved-memories block shows both facts *before* the answer. | "I didn't mention food or my city. Watch retrieval fire before the answer — zero LLM calls on this side." |
| **3 — Contradict** | You: *"Actually, I'm not vegetarian anymore — I eat fish now."* Store shows the old fact retired. | "A plain vector store would keep both facts and let them collide. The old diet fact got retired, not left sitting there contradicting the new one." |
| **4 — Scope** | Second user asks about their diet. Store is empty. | "Same process, same vector store, different user ID. Nothing leaked. That scope key is your security boundary." |
| **5 — Economics** | Token counts print: memory-injected vs. full replay, and a % reduction. | "On a four-turn toy conversation, memory's already dramatically cheaper — and that gap only widens with more turns." |

Press **Enter** after each act's `[Enter to continue]` prompt — there are 5 of these total (one per act).

---

## 5. If it breaks live

- **Script throws an error / hangs:** don't debug on stage. `Ctrl+C`, switch to slide 37 (the code slide), and narrate from the table above — every act's expected output is described there.
- **Act 3 leaves a stale "Is vegetarian" fact alongside "Eats fish now":** this is a known occasional flake in mem0's reconciliation LLM (not your fault, not a script bug). If it happens live, just say so plainly — "sometimes reconciliation doesn't fire and you get exactly the duplication problem I just warned about; that's a real limitation worth knowing" — it actually reinforces the lesson.
- **No wifi / API down:** same fallback — slide 37 plus the table above.

---

## 6. After the session

```bash
deactivate
```

- Rotate/revoke the OpenAI key you used today — replace it in `~/.mem0_demo_env` (`chmod 600`) rather than reusing an old one long-term.
- No other cleanup needed; `.venv` can stay for next time.
