"""Generate text with a local instruction-tuned language model."""

from contextvars import ContextVar
from functools import lru_cache
import os

from config import GENERATION_MODEL


DEFAULT_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
DEFAULT_REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"

_GENERATION_TEMPERATURE: ContextVar[float] = ContextVar("_GENERATION_TEMPERATURE", default=0.0)


@lru_cache(maxsize=1)
def _load_model():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model_id = GENERATION_MODEL or DEFAULT_MODEL
    revision = DEFAULT_REVISION if model_id == DEFAULT_MODEL else None
    device = os.environ.get("GENERATION_DEVICE", "cpu")
    return (
        AutoTokenizer.from_pretrained(model_id, revision=revision),
        AutoModelForCausalLM.from_pretrained(
            model_id, revision=revision, use_safetensors=True,
            torch_dtype=torch.float16 if device == "mps" else torch.float32,
        ).eval().to(device),
    )


def set_generation_temperature(temperature: float):
    """Set temporary sampling temperature for the current execution context."""
    return _GENERATION_TEMPERATURE.set(temperature)


def reset_generation_temperature(token) -> None:
    """Restore previous sampling temperature."""
    _GENERATION_TEMPERATURE.reset(token)


def generate_text(prompt: str, max_new_tokens: int | None = None) -> str:
    import torch

    if max_new_tokens is None:
        max_new_tokens = int(os.environ.get("GENERATION_MAX_NEW_TOKENS", "512"))
    if not prompt.strip() or max_new_tokens < 1:
        raise ValueError("Provide a prompt and a positive generation limit.")

    temperature = _GENERATION_TEMPERATURE.get()
    tokenizer, model = _load_model()
    inputs = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    )
    inputs = inputs.to(model.device)

    if temperature > 0.0:
        gen_kwargs = {
            "do_sample": True,
            "temperature": temperature,
            "top_p": 0.9,
            "top_k": 50,
        }
    else:
        gen_kwargs = {
            "do_sample": False,
            "temperature": None,
            "top_p": None,
            "top_k": None,
        }

    if temperature > 0.0:
        # Reproducible sampling: same prompt + seed gives the same retry text.
        torch.manual_seed(int(os.environ.get("GENERATION_SEED", "0")))

    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=max_new_tokens, **gen_kwargs)

    return tokenizer.decode(
        output[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True,
    ).strip()