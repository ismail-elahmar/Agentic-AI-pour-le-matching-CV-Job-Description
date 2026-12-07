import json
import re


def normalize_llm_content(content) -> str:

    if content is None:
        return ""

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):

        parts = []

        for block in content:

            if isinstance(block, str):
                parts.append(block)

            elif isinstance(block, dict):
                if block.get("type") == "text":
                    parts.append(block.get("text", ""))

        return "\n".join(parts).strip()

    raise TypeError(
        f"Format LLM non supporté : {type(content)}"
    )


def parse_json(raw) -> dict:

    raw = normalize_llm_content(raw)

    raw = re.sub(
        r"<think>.*?</think>",
        "",
        raw,
        flags=re.S
    ).strip()

    raw = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        raw,
        flags=re.M | re.I
    ).strip()

    if not raw:
        raise ValueError("Réponse vide du LLM.")

    try:
        return json.loads(raw)

    except json.JSONDecodeError:

        start = raw.find("{")
        end = raw.rfind("}")

        if start != -1 and end > start:
            return json.loads(raw[start:end + 1])

        raise