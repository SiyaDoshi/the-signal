"""Producer: turns the written edition into a script for the ear.

Written newsletter prose read aloud sounds stiff. The Producer rewrites the whole
edition as a calm spoken briefing with an opening, transitions and a close; each
story is its own segment so the player can show chapters.
"""
from ..models import Script

TASK = """Write the audio script for this edition of The Signal. It will be read by a calm text-to-speech voice
to someone commuting in the morning. Cover EVERY story in the edition, in order.

- First segment (story_id null): greet briefly, say the date and the day in one line. Max 40 words.
- One segment per story with its story_id. Essentials: 70-110 words: what happened, why it matters, and who it
  affects when given. "For your work" stories: 45-70 words. Also noticed: one segment, one sentence per item.
- Last segment (story_id null): a short calm close. Max 25 words.
- Spoken style: short sentences, plain words, numbers written as they are said ("2.5 billion dollars"),
  expand acronyms once, no URLs, no bullet points, no emoji, no exclamation marks, no hype.
- Use only facts in the edition. Keep attributions ("the company says")."""


def script(llm, edition_payload):
    return llm.generate("producer", TASK, edition_payload, Script, max_tokens=3000)
