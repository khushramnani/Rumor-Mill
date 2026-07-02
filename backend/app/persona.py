"""The 'acting' layer — separate from cognee. Two backends:

  - AnthropicPersona: real Claude (Haiku-tier) for in-character replies and
                      biased retellings. This is where rumor MUTATION happens.
  - MockPersona     : deterministic, rule-based mutation per villager bias, so
                      the game demonstrably mutates rumors with zero API keys.

Memory (cognee) says WHAT a villager knows; the persona engine says HOW they
say it — and each villager's bias corrupts it a little on every retell.
"""
from __future__ import annotations

import re

from . import config, villagers

# ---------------------------------------------------------------------------
# mock mutation rules (one per villager bias)
# ---------------------------------------------------------------------------
def _inflate_numbers(text: str, factor: int = 3) -> str:
    return re.sub(r"\b(\d+)\b", lambda m: str(int(m.group(1)) * factor), text)


def _strip_attribution(text: str) -> str:
    # "Grum told me: X" -> "X"
    return re.sub(r"^[A-Z][a-z]+ told me:\s*", "", text).strip()


def _mangle_name(text: str) -> str:
    names = [v.name for v in villagers.VILLAGERS]
    for i, name in enumerate(names):
        if name in text:
            wrong = names[(i + 2) % len(names)]  # deterministic wrong neighbor
            return text.replace(name, wrong, 1)
    return text


def _mock_retell(bias_villager: str, text: str) -> str:
    t = _strip_attribution(text)
    vid = bias_villager
    if vid == "marta":
        return f"Oh, you simply won't believe it — {_inflate_numbers(t)} It was the most wondrous thing I ever did hear!"
    if vid == "grum":
        return f"{t} ...and I'd wager the mayor knows more than he lets on. Mark my words."
    if vid == "pip":
        return f"Gather round! Here's how it went: {t} — struck me so I nearly dropped my lute."
    if vid == "agnes":
        return f"{t} Which, now that I lay it all out, must be tangled up with that other business folk keep whispering about."
    if vid == "tom":
        mangled = _mangle_name(t)
        mangled = re.sub(r"\b(\d+)\b", lambda m: str(max(1, int(m.group(1)) + 2)), mangled, count=1)
        return f"{mangled} ...or was it? My memory's a right fog these days."
    if vid == "beatrice":
        return f"{t} Shameful, truly. As I always warned — no better than they should be."
    return t


_MOCK_VOICE = {
    "marta": ("Oh, my dear! ", "I haven't heard a whisper of that, love — but do tell me more!"),
    "grum": ("Hmph. ", "Heard nothing. And I don't like questions I've got no answer to."),
    "pip": ("Ah, a fine question! ", "That tale hasn't reached my ears yet — but it will, and I'll sing it."),
    "agnes": ("Come, sit. ", "Nothing's crossed my bar about that. Yet."),
    "tom": ("Eh? ", "Can't say I recall... slips right through me, that does."),
    "beatrice": ("If you must know. ", "I keep no such gossip. I should hope no one does."),
}


def _mock_reply(villager: str, question: str, context: list[dict]) -> str:
    prefix, empty = _MOCK_VOICE.get(villager, ("", "I don't know about that."))
    if not context:
        return prefix + empty
    top = _strip_attribution(context[0]["text"])
    return prefix + top


# ---------------------------------------------------------------------------
# real Claude backend
# ---------------------------------------------------------------------------
class AnthropicPersona:
    backend = "anthropic"

    def __init__(self) -> None:
        self._client = None

    def _c(self):
        if self._client is None:
            import anthropic  # lazy
            self._client = anthropic.AsyncAnthropic(api_key=config.PERSONA_LLM_KEY)
        return self._client

    async def _chat(self, system: str, user: str, max_tokens: int = 220) -> str:
        msg = await self._c().messages.create(
            model=config.PERSONA_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()

    async def reply(self, villager: str, question: str, context: list[dict]) -> str:
        v = villagers.get(villager)
        mem = "\n".join(f"- {c['text']}" for c in context) or "(you recall nothing relevant)"
        system = (
            f"{v.persona}\n\nYou answer ONLY from what you actually remember (below). "
            f"If your memory doesn't cover it, say so in character — never invent facts "
            f"you weren't told. Stay fully in character. Reply in 1-3 short sentences.\n\n"
            f"WHAT YOU REMEMBER:\n{mem}"
        )
        return await self._chat(system, question)

    async def retell(self, villager: str, memory_text: str) -> str:
        v = villagers.get(villager)
        system = (
            f"{v.persona}\n\nYou are gossiping — retelling a piece of news to a fellow "
            f"villager. {v.bias}\n\nOutput ONLY the retold gossip in your voice, 1-2 "
            f"sentences. No preamble, no quotation marks."
        )
        return await self._chat(system, f"Retell this: {_strip_attribution(memory_text)}", max_tokens=160)


class MockPersona:
    backend = "mock"

    async def reply(self, villager: str, question: str, context: list[dict]) -> str:
        return _mock_reply(villager, question, context)

    async def retell(self, villager: str, memory_text: str) -> str:
        return _mock_retell(villager, memory_text)


_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = AnthropicPersona() if config.LLM_BACKEND == "anthropic" else MockPersona()
    return _engine
