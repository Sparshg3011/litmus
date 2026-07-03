import time

import anthropic

from agent import config

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def complete(prompt, system="", max_tokens=4096, retries=3):
    for attempt in range(retries):
        try:
            msg = _get_client().messages.create(
                model=config.MODEL,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": prompt}],
            )
            return "".join(b.text for b in msg.content if b.type == "text")
        except (anthropic.APIStatusError, anthropic.APIConnectionError):
            if attempt == retries - 1:
                raise
            time.sleep(2**attempt)
