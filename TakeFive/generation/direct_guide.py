"""Prepare a direct direction request for an editable Blender animation."""
import argparse
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import mkdtemp


MODEL = "deepseek/deepseek-v4.1-flash-1214"


BLENDER_INSTRUCTIONS = (
    "Return self-contained Blender Python source for an editable animated scene. "
    "Use the writer's brief to direct the scene, movement and cameras. "
    "Set the frame range, playback rate and active camera. "
    "If you cut between cameras, bind them to Blender timeline markers. "
    "Return only Python source. The local runner will save the Blender file. "
    "Do not save or render anything in the source you return."
)


def price(pricing, name, default=None):
    try:
        value = Decimal(str(pricing.get(name, default)))
    except (InvalidOperation, AttributeError):
        raise ValueError(f"OpenRouter did not supply a valid {name} price for {MODEL}.") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"OpenRouter supplied an unsupported {name} price for {MODEL}.")
    return value


def prepare_submission(catalog, messages, budget, max_tokens):
    rows = catalog.get("data") if isinstance(catalog, dict) else None
    if not isinstance(rows, list):
        raise ValueError("OpenRouter returned an invalid model catalog.")
    models = [model for model in rows if isinstance(model, dict) and model.get("id") == MODEL]
    if len(models) != 1:
        raise ValueError(f"Expected exactly one OpenRouter model with ID {MODEL}.")
    model = models[0]
    payload = {
        "model": MODEL,
        "messages": messages,
        "provider": {"allow_fallbacks": False, "require_parameters": True},
    }
    context = model.get("context_length")
    if budget is None and max_tokens is None:
        return payload, None
    if (not isinstance(context, int) or context < 2
            or "max_completion_tokens" not in (model.get("supported_parameters") or [])):
        raise ValueError(f"Cannot verify a completion token limit for {MODEL}.")
    if max_tokens is not None and not 0 < max_tokens < context:
        raise ValueError(f"No valid completion token limit fits the request for {MODEL}.")
    if budget is None:
        payload["max_completion_tokens"] = max_tokens
        return payload, None
    pricing = model.get("pricing")
    prompt = price(pricing, "prompt")
    completion = price(pricing, "completion")
    request = price(pricing, "request", "0")
    if (max(price(pricing, name, "0") for name in ("input_cache_read", "input_cache_write")) > prompt
            or price(pricing, "internal_reasoning", "0") > 0):
        raise ValueError(f"Cannot bound the additional token charges listed for {MODEL}.")
    # Budget for the entire input context to avoid guessing the provider's token count.
    input_ceiling = context * prompt + request
    if max_tokens is None:
        available = budget - input_ceiling
        max_tokens = context - 1
        if available < 0:
            raise ValueError("The approved cap does not cover the conservative input cost.")
        if completion > 0:
            max_tokens = int(min(max_tokens, available / completion))
    if not 0 < max_tokens < context:
        raise ValueError(f"No valid completion token limit fits the request for {MODEL}.")
    reserve = input_ceiling + max_tokens * completion
    if reserve > budget:
        raise ValueError(f"Estimated ceiling USD {reserve} exceeds the approved cap of USD {budget}.")
    payload["max_completion_tokens"] = max_tokens
    payload["provider"]["max_price"] = {
        "prompt": float(prompt * 1_000_000),
        "completion": float(completion * 1_000_000),
        "request": float(request),
    }
    return payload, reserve


def submit(router, folder, payload, budget, reserve):
    from steering.openrouter_client import safe_message, save

    receipt = {
        "requested_model": MODEL,
        "budget_usd": str(budget) if budget is not None else None,
        "estimated_ceiling_usd": str(reserve) if reserve is not None else None,
        "http_status": None,
        "request_id": None,
        "finish_reason": None,
        "usage": None,
        "cost_usd": None,
    }
    receipt_path = folder / "receipt.json"
    save(folder / "request.json", payload)
    save(receipt_path, receipt)
    raw = folder / "response-body.bin"
    try:
        with router.open("/chat/completions", payload, retain_http_error=True, timeout=600) as response:
            receipt["http_status"] = response.getcode()
            receipt["request_id"] = response.headers.get("x-request-id") or response.headers.get("x-generation-id")
            with raw.open("wb") as output:
                shutil.copyfileobj(response, output, length=8192)
        reply = json.loads(raw.read_bytes())
        if not isinstance(reply, dict):
            raise ValueError("OpenRouter returned an unexpected response body.")
        usage = reply.get("usage")
        receipt.update(response_id=reply.get("id"), model=reply.get("model"), provider=reply.get("provider"),
                       usage=usage, cost_usd=usage.get("cost") if isinstance(usage, dict) else None)
        choices = reply.get("choices") or []
        choice = choices[0] if len(choices) == 1 and isinstance(choices, list) else {}
        if not isinstance(choice, dict):
            raise ValueError("OpenRouter returned a malformed choice.")
        receipt["finish_reason"] = choice.get("finish_reason")
        error = reply.get("error") or choice.get("error")
        if error or receipt["http_status"] != 200:
            detail = error.get("message", error) if isinstance(error, dict) else error
            raise ValueError(f"OpenRouter HTTP {receipt['http_status']}. {safe_message(detail or 'See the saved response body.')}")
        message = choice.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"OpenRouter returned no source. Finish reason {receipt['finish_reason']!r}.")
        content = content.strip()
        fence = re.fullmatch(r"```(?:python|py)?[ \t]*\r?\n(.*?)\r?\n```", content, re.IGNORECASE | re.DOTALL)
        source = folder / "generated.py"
        source.write_text(fence.group(1) if fence else content, encoding="utf-8")
        if receipt["model"] != MODEL or receipt["finish_reason"] != "stop":
            raise ValueError(f"OpenRouter reported model {receipt['model']!r} and finish reason {receipt['finish_reason']!r}.")
        if receipt["cost_usd"] is not None:
            try:
                charged = Decimal(str(receipt["cost_usd"]))
            except InvalidOperation:
                charged = Decimal("NaN")
            if not charged.is_finite() or charged < 0 or (budget is not None and charged > budget):
                raise ValueError(f"OpenRouter reported an invalid or over-budget charge of USD {receipt['cost_usd']!r}.")
        try:
            compile(source.read_bytes(), source.name, "exec")
        except SyntaxError as exc:
            raise ValueError(f"Generated Python has a syntax error on line {exc.lineno}. {exc.msg}") from None
        return source
    except json.JSONDecodeError:
        receipt["error"] = f"OpenRouter HTTP {receipt['http_status']} returned a non-JSON response."
        raise ValueError(receipt["error"]) from None
    except (OSError, HTTPException, ValueError) as exc:
        receipt["error"] = safe_message(exc)
        raise ValueError(receipt["error"]) from None
    finally:
        save(receipt_path, receipt)


def budget_amount(value):
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise argparse.ArgumentTypeError("Expected a decimal amount in USD.") from None
    if not amount.is_finite() or amount <= 0:
        raise argparse.ArgumentTypeError("Expected a finite positive amount in USD.")
    return amount


def options(parser):
    parser.add_argument("--submit", action="store_true", help="Submit one paid request to the pinned DeepSeek model")
    spend = parser.add_mutually_exclusive_group()
    spend.add_argument("--budget-usd", type=budget_amount, help="Approved ceiling for this submission in USD")
    spend.add_argument("--uncapped", action="store_true", help="Explicit authorization to submit without a USD ceiling")
    parser.add_argument("--max-output-tokens", type=int, help="Optional lower limit on completion tokens")
    parser.add_argument("--env-file", "--director-key-file", type=Path, help="Read the OpenRouter key from this file")


def from_text(prompt, args, parser):
    if args.submit and args.budget_usd is None and not args.uncapped:
        parser.error("--submit requires --budget-usd or explicit --uncapped authorization")
    if not prompt.strip():
        parser.error("Supply a nonempty UTF-8 script.")

    brief = Path(__file__).resolve().parents[2]/".agents/skills/takefive-blender/references/direct-animation.md"
    messages = [
        {"role": "system", "content": BLENDER_INSTRUCTIONS + "\n" + brief.read_text(encoding="utf8")},
        {"role": "user", "content": prompt},
    ]
    if not args.submit:
        print(json.dumps({"messages": messages}, indent=2))
        return

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from steering.openrouter_client import OpenRouter, safe_message
    from takefive.script import WORK

    try:
        router = OpenRouter(args.env_file)
        payload, reserve = prepare_submission(
            router.json("/models"), messages, args.budget_usd, args.max_output_tokens
        )
        runs = WORK / "direct-guide"
        runs.mkdir(parents=True, exist_ok=True)
        folder = Path(mkdtemp(prefix="run-", dir=runs))
        print(f"Run folder {folder}", flush=True)
        print(f"Submitting once to {MODEL}.", flush=True)
        if reserve is not None:
            print(f"At most {payload['max_completion_tokens']:,} completion tokens. Estimated ceiling USD {reserve}.",
                  flush=True)
        source = submit(router, folder, payload, args.budget_usd, reserve)
    except (OSError, HTTPException, RuntimeError, ValueError) as exc:
        parser.exit(1, f"{safe_message(exc)}\n")
    print(f"Generated source {source}")
    return source


def main():
    parser = argparse.ArgumentParser(
        description="Preview the proposed DeepSeek messages for a Blender guide or submit one budgeted request."
    )
    parser.add_argument("script", type=Path, help="The writer's UTF-8 prompt file")
    options(parser)
    args = parser.parse_args()
    try:
        prompt = args.script.read_bytes().decode("utf-8")
    except (OSError, UnicodeError) as exc:
        parser.error(f"Could not read {args.script} as UTF-8. {exc}")
    from_text(prompt, args, parser)


if __name__ == "__main__":
    main()
