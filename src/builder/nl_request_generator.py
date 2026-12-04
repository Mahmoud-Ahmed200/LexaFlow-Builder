
"""Generate realistic natural-language requests from workflow overviews.

The module provides inference utilities for a Qwen3 model loaded externally.
It does not download or initialize the model, making it suitable for use
inside Google Colab.
"""

from __future__ import annotations

from typing import Any


SYSTEM_PROMPT = """
You are an expert at translating workflow descriptions into
realistic natural-language automation requests.

Your task is to imagine that an ordinary user wants the functionality
provided by the described workflow and express that need as a request
to an AI workflow builder.

Requirements:
1. Write from the user's perspective.
2. Describe what the user wants to accomplish.
3. Preserve the important actions, conditions, and logical requirements.
4. Use natural, clear language.
5. Do not mention n8n, workflow nodes, APIs, or implementation details.
6. Do not invent functionality that is not supported by the description.
7. Do not copy the overview word-for-word.
8. Return only one natural-language request.
9. Do not include explanations, headings, or alternative requests.
"""


def build_prompt(overview_record: dict[str, Any]) -> list[dict[str, str]]:
    """Build the chat messages from an extracted overview record."""

    overview = overview_record.get("overview", "").strip()
    use_cases = overview_record.get("target_use_cases") or []
    logical_blocks = overview_record.get("logical_blocks") or []

    if not overview and not use_cases and not logical_blocks:
        raise ValueError("The overview record contains no usable information.")

    context = [
        f"Workflow title: {overview_record.get('title', 'Unknown')}",
        f"Workflow overview: {overview or 'Not provided'}",
        "Target use cases:\n" + (
            "\n".join(f"- {item}" for item in use_cases)
            if use_cases else "Not provided"
        ),
        "Logical blocks:\n" + (
            "\n".join(f"- {item}" for item in logical_blocks)
            if logical_blocks else "Not provided"
        ),
    ]

    return [
        {"role": "system", "content": SYSTEM_PROMPT.strip()},
        {
            "role": "user",
            "content": "\n\n".join(context)
            + "\n\nGenerate the natural-language user request.",
        },
    ]


def generate_nl_request(
    overview_record: dict[str, Any],
    model: Any,
    tokenizer: Any,
    *,
    max_new_tokens: int = 256,
    temperature: float = 0.4,
    top_p: float = 0.9,
) -> str:
    """Generate one natural-language request using a loaded Qwen model."""

    import torch

    messages = build_prompt(overview_record)

    inputs = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        enable_thinking=False,
        return_tensors="pt",
        return_dict=True,
    )

    inputs = inputs.to(model.device)

    generation_kwargs = {
        "max_new_tokens": max_new_tokens,
        "pad_token_id": tokenizer.eos_token_id,
    }

    if temperature > 0:
        generation_kwargs.update({
            "do_sample": True,
            "temperature": temperature,
            "top_p": top_p,
        })
    else:
        generation_kwargs["do_sample"] = False

    model.eval()

    with torch.inference_mode():
        outputs = model.generate(
            **inputs,
            **generation_kwargs,
        )

    input_length = inputs["input_ids"].shape[1]
    generated_tokens = outputs[0][input_length:]

    request = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True,
    ).strip()

    if not request:
        raise ValueError("Qwen generated an empty natural-language request.")

    if request.startswith("<think>"):
        request = request.split("</think>", 1)[-1].strip()

    if not request:
        raise ValueError("Generated request contains no usable text.")

    return request
