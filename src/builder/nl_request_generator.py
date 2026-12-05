
"""Generate realistic natural-language requests from workflow overviews.

The module provides inference utilities for a Qwen3 model loaded externally.
It does not download or initialize the model, making it suitable for use
inside Google Colab.
"""


import json
from pathlib import Path
from typing import Any

import torch


SYSTEM_PROMPT = """
You are an expert at converting automation descriptions into realistic
natural-language requests written by ordinary users.

Your task is to generate ONE natural-language request that describes
what the user wants the automation to accomplish.

Rules:
1. Write naturally, as if a real person is requesting an automation.
2. Focus on the desired outcome and observable behavior.
3. Include the trigger, important processing steps, conditions,
   and expected results when supported by the provided context.
4. Do not mention n8n, workflow nodes, node types, JSON, or
   implementation details.
5. Do not invent features, integrations, or requirements.
6. Do not simply copy the title or overview.
7. Use clear, concise language, normally 1-3 sentences.
8. Return ONLY the natural-language request.
9. Do not include explanations, headings, or quotation marks.
"""


def build_user_prompt(context: dict[str, Any]) -> str:
    """Build the user prompt from a workflow context."""

    return f"""
Create a natural-language request for the following automation.

Title:
{context["title"]}

Overview:
{context["overview"]}

Logical blocks:
{json.dumps(context["logical_blocks"], ensure_ascii=False, indent=2)}

Generate the user's request.
"""


def generate_request(
    context: dict[str, Any],
    model,
    tokenizer,
    max_new_tokens: int = 220,
) -> str:
    """
    Generate one natural-language request from a workflow context.

    Args:
        context: Workflow information.
        model: Loaded Hugging Face model.
        tokenizer: Corresponding tokenizer.
        max_new_tokens: Maximum generated tokens.

    Returns:
        Generated natural-language request.
    """

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_prompt(context)},
    ]

    try:
        prompt = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
    except TypeError:
        prompt = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )

    input_device = model.get_input_embeddings().weight.device

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
    ).to(input_device)

    pad_token_id = (
        tokenizer.pad_token_id
        if tokenizer.pad_token_id is not None
        else tokenizer.eos_token_id
    )

    model.eval()

    with torch.inference_mode():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            repetition_penalty=1.05,
            eos_token_id=tokenizer.eos_token_id,
            pad_token_id=pad_token_id,
        )

    generated_tokens = outputs[0][
        inputs["input_ids"].shape[-1]:
    ]

    result = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True,
    ).strip()

    return result


def generate_requests(
    contexts: list[dict[str, Any]],
    model,
    tokenizer,
    output_file: str | Path,
    max_new_tokens: int = 220,
    resume: bool = True,
) -> list[dict[str, str]]:
    """
    Generate and save natural-language requests for multiple workflows.

    Output format: JSONL
    Each record contains workflow_id and nl_request.
    """

    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # Avoid generating requests for already processed workflows.
    processed_ids = set()

    if resume and output_file.exists():
        with open(output_file, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue

                record = json.loads(line)
                processed_ids.add(record["workflow_id"])

    generated_records = []

    for index, context in enumerate(contexts, start=1):

        workflow_id = context["workflow_id"]

        if workflow_id in processed_ids:
            continue

        try:
            nl_request = generate_request(
                context=context,
                model=model,
                tokenizer=tokenizer,
                max_new_tokens=max_new_tokens,
            )

            if not nl_request:
                print(f"Empty generation: {workflow_id}")
                continue

            record = {
                "workflow_id": workflow_id,
                "nl_request": nl_request,
            }

            # Save immediately after successful generation.
            with open(output_file, "a", encoding="utf-8") as f:
                f.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )
                f.flush()

            generated_records.append(record)
            processed_ids.add(workflow_id)

            print(f"[{index}/{len(contexts)}] Saved: {workflow_id}")

        except Exception as e:
            print(f"Error with {workflow_id}: {e}")

    print(
        f"\nGenerated: {len(generated_records)} new requests"
    )
    print(f"Output: {output_file}")

    return generated_records
