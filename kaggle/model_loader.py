"""
GPU verification and Qwen3-4B model loader for Kaggle notebooks.
Checks actual GPU availability and VRAM at runtime:
- Prefers FP16 on Tesla T4 (faster in hardware), BF16 when natively supported & >=10 GB VRAM
- Falls back to 4-bit quantization (bitsandbytes) if VRAM < 10 GB or on OOM
- Starts with 4096 token context length
"""
import os
import re
import gc
import logging
from typing import Dict, Any, Optional, Tuple

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

logger = logging.getLogger(__name__)

DEFAULT_MODEL_ID = os.getenv("QWEN_MODEL_PATH", "Qwen/Qwen3-4B")
DEFAULT_CONTEXT_LENGTH = 4096


def inspect_gpu() -> Dict[str, Any]:
    """Verify CUDA availability, GPU model, and free VRAM at runtime."""
    if not torch.cuda.is_available():
        return {
            "cuda_available": False,
            "gpu_name": "CPU",
            "device_count": 0,
            "total_vram_gb": 0.0,
            "free_vram_gb": 0.0,
            "bf16_supported": False,
            "torch_dtype": "float32",
            "load_in_4bit": False,
            "context_length": DEFAULT_CONTEXT_LENGTH,
        }

    torch.cuda.empty_cache()
    device_count = torch.cuda.device_count()
    gpu_name = torch.cuda.get_device_name(0)
    free_bytes, total_bytes = torch.cuda.mem_get_info(0)
    free_gb = round(free_bytes / (1024 ** 3), 2)
    total_gb = round(total_bytes / (1024 ** 3), 2)
    bf16_supported = torch.cuda.is_bf16_supported()

    # T4 tensor cores are optimized for FP16 rather than software-emulated BF16
    is_t4 = "T4" in gpu_name.upper()

    if free_gb >= 10.0:
        load_in_4bit = False
        if bf16_supported and not is_t4:
            torch_dtype = "bfloat16"
        else:
            torch_dtype = "float16"
    elif free_gb >= 6.0:
        load_in_4bit = True
        torch_dtype = "float16"
    else:
        load_in_4bit = True
        torch_dtype = "float16"

    return {
        "cuda_available": True,
        "gpu_name": gpu_name,
        "device_count": device_count,
        "total_vram_gb": total_gb,
        "free_vram_gb": free_gb,
        "bf16_supported": bf16_supported,
        "torch_dtype": torch_dtype,
        "load_in_4bit": load_in_4bit,
        "context_length": DEFAULT_CONTEXT_LENGTH,
    }


def load_qwen_model(model_id: str = DEFAULT_MODEL_ID) -> Tuple[Any, Any, Dict[str, Any]]:
    """
    Load Qwen3-4B locally with automatic precision & 4-bit OOM fallback.
    Supports local Kaggle Model cache paths via QWEN_MODEL_PATH env var.
    """
    gpu_info = inspect_gpu()
    logger.info(f"GPU inspection: {gpu_info}")

    if not gpu_info["cuda_available"]:
        raise RuntimeError(
            "No CUDA GPU detected in Kaggle session. Enable GPU accelerator before running Qwen3-4B."
        )

    tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
    dtype_map = {
        "bfloat16": torch.bfloat16,
        "float16": torch.float16,
        "float32": torch.float32,
    }
    selected_dtype = dtype_map[gpu_info["torch_dtype"]]

    def _load(use_4bit: bool):
        kwargs: Dict[str, Any] = {
            "device_map": "auto",
            "trust_remote_code": True,
        }
        if use_4bit:
            from transformers import BitsAndBytesConfig
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type="nf4",
            )
        else:
            kwargs["torch_dtype"] = selected_dtype

        return AutoModelForCausalLM.from_pretrained(model_id, **kwargs)

    try:
        model = _load(use_4bit=gpu_info["load_in_4bit"])
    except torch.cuda.OutOfMemoryError:
        logger.warning("CUDA OOM during standard load — falling back to 4-bit quantization.")
        gc.collect()
        torch.cuda.empty_cache()
        gpu_info["load_in_4bit"] = True
        gpu_info["torch_dtype"] = "float16"
        model = _load(use_4bit=True)

    model.eval()
    return model, tokenizer, gpu_info


def parse_qwen3_output(raw: str) -> Dict[str, str]:
    """Strip <think>...</think> reasoning block from Qwen3 output."""
    think_match = re.search(r"<think>(.*?)</think>", raw, re.DOTALL)
    thinking = think_match.group(1).strip() if think_match else ""
    clean = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    return {"thinking": thinking, "response": clean}


def generate_text(
    model: Any,
    tokenizer: Any,
    prompt: str,
    enable_thinking: bool = False,
    max_new_tokens: int = 1024,
    context_length: int = DEFAULT_CONTEXT_LENGTH,
) -> Dict[str, str]:
    """Run local Qwen3-4B inference with 4K context cap."""
    messages = [{"role": "user", "content": prompt}]
    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=enable_thinking,
    )

    inputs = tokenizer(
        [text],
        return_tensors="pt",
        truncation=True,
        max_length=context_length,
    ).to(model.device)

    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            temperature=None,
            top_p=None,
            pad_token_id=tokenizer.eos_token_id,
        )

    raw = tokenizer.decode(
        output[0][inputs.input_ids.shape[-1]:],
        skip_special_tokens=True,
    )
    return parse_qwen3_output(raw)
