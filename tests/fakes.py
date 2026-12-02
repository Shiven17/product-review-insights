import json
import re


class KeywordLLM:
    """Stand in for the model: tags themes by keyword and quotes the matching words, like a real reply would."""

    RULES = [("complaints", "noise", "loud"), ("complaints", "durability", "cracked"),
             ("complaints", "battery", "battery dies"), ("complaints", "customer_service", "customer service"),
             ("requests", "design", "wish it had"), ("requests", "size_weight", "would love a bigger bin"),
             ("praise", "performance", "suction is amazing")]

    def __init__(self, fail_first=False, invent_quote=False):
        self.calls, self.fail_first, self.invent_quote = 0, fail_first, invent_quote

    def complete(self, system, user):
        self.calls += 1
        if self.fail_first and self.calls == 1:
            raise RuntimeError("rate limited")
        items = json.loads(user.split("Reviews:\n", 1)[1])
        out = []
        for it in items:
            entry = {"id": it["id"], "complaints": [], "requests": [], "praise": []}
            low = (it["title"] + " " + it["text"]).lower()
            for kind, theme, kw in self.RULES:
                if kw in low:
                    entry[kind].append({"theme": theme, "evidence": kw})
            if self.invent_quote:
                entry["complaints"].append({"theme": "safety", "evidence": "caught fire in the kitchen"})
            out.append(entry)
        return "```json\n" + json.dumps({"reviews": out}) + "\n```"
