# ComfyUI-llama-cpp

Run LLM & VLM models natively in ComfyUI based on the llama.cpp framework.  
**[[📃中文说明](./README_zh.md)]**

## Preview
最多可输入10张反推图片
## Installation

#### Install Nodes:
```bash
cd ComfyUI/custom_nodes
git clone https://github.com/heyzne/comfyui-llama-cpp.git
python -m pip install -r ComfyUI-llama-cpp/requirements.txt
```

### Model Path:
- Place downloaded `.gguf` models in the `ComfyUI/models/LLM` directory.

> Before using VLM models for image inference, make sure you have downloaded and selected the `mmproj` weight file corresponding to the main model.

## Qwen4 Support (v0.4.10+)

This plugin supports **Qwen4 multimodal models** (GGUF architecture `qwen4exp`) with **llama-cpp-python 0.4.10 or newer** — `requirements.txt` installs 0.4.10+cu132 by default. Older 0.3.49 fails with `unknown pre-tokenizer type: 'qwen4'`; upgrade is required (use Manager's update-dependencies, or reinstall requirements).

**Loader node setup:**
- `大语言模型文...`: pick the Qwen4 main model (e.g. `Qwen4-35B-A3B-Q3_K_M.gguf`)
- `视觉投影...` (mmproj): pick the matching projector, e.g. `mmproj-Qwen4-35B-A3B-f16.gguf`; **required for image inputs — do not leave as None**
- `对话模板处理器`: `Qwen4` (normal) or `Qwen4-Thinking` (thinking mode)

Qwen4 embeds its chat template inside the GGUF, so no dedicated handler class is used; the plugin passes `mmproj_path` and `chat_handler_kwargs` (including the thinking toggle) straight to the underlying library.

> **Note:** Use official standard quantized GGUFs (e.g. `Qwen4-35B-A3B-Q3_K_M.gguf`, which contains `per_layer_token_embd.weight`). Third-party distilled/merged packs may omit this tensor and fail with `check_tensor_dims: tensor 'per_layer_token_embd.weight' not found`; use the official build instead.

> **Driver:** The cu132 wheels need a recent NVIDIA driver (CUDA 13.2, 580+ recommended). On older drivers, switch to the commented cu130 / cu128 group in `requirements.txt` and reinstall.

## Features

- **LLM Text Generation** — Run any GGUF language model for text completion and chat
- **VLM Vision Understanding** — Support for LLaVA 1.5/1.6, Moondream2, nanoLLaVA, Llama3-Vision-Alpha, MiniCPM-v2.6/v4.5, Gemma3/4, Qwen2.5-VL, Qwen3-VL, Qwen3.5, Qwen4 (0.4.10+), GLM-4.1V/4.6V, LFM2-VL/LFM2.5-VL, Granite-Docling
- **Bounding Box Detection** — JSON-based object detection with bbox output compatible with ComfyUI's BBOX/SEGS/MASK pipeline
- **Video Understanding** — Process image sequences as video frames for video understanding
- **Prompt Enhancement** — Built-in prompt enhancer presets for Qwen-Image, Flux.2, Wan, Z-Image Turbo, and more
- **Multi-Platform** — Supports Windows (CUDA), Linux (CUDA), and macOS (Metal)
- **VRAM Control** — Adjustable GPU layer count for VRAM-constrained environments

## Nodes

| Node | Description |
|------|-------------|
| `Llama-cpp Model Loader` | Load GGUF models with optional mmproj for vision |
| `Llama-cpp Instruct` | Main inference node with multi-image, video, conversation, and built-in MiniMax-H3 / Qwen-Image-2.1 prompt optimization support |
| `Llama-cpp Parameters` | Configure generation parameters (temperature, top-p, etc.) |
| `Llama-cpp Unload Model` | Manually unload model to free VRAM |
| `Parse JSON` | Parse JSON strings with key extraction |
| `JSON to BBoxes` | Convert JSON detection results to BBOX format |
| `BBoxes to SEGS` | Convert BBOX to ComfyUI SEGS format |
| `BBoxes to MASK` | Convert BBOX to ComfyUI MASK format |
| `BBoxes to BBox` | Extract individual bbox from list |
| `Unpack Code Block` | Remove markdown code block formatting |
| `Prompt Enhancer Preset` | System prompt presets for various image/video generation models |

## Supported Chat Handlers

- LLaVA-1.5 / LLaVA-1.6
- Moondream2
- nanoLLaVA
- Llama3-Vision-Alpha
- MiniCPM-v2.6 / MiniCPM-v4.5 / MiniCPM-v4.5-Thinking
- Gemma3 / Gemma4
- Qwen2.5-VL / Qwen3-VL / Qwen3-VL-Thinking
- Qwen3.5 / Qwen3.5-Thinking
- Qwen4 / Qwen4-Thinking (requires llama-cpp-python >= 0.4.10)
- GLM-4.1V-Thinking / GLM-4.6V / GLM-4.6V-Thinking
- LFM2-VL / LFM2.5-VL
- Granite-Docling

## Changelog

#### v1.6.4
- **Tuned default parameters (works out of the box)**: For Qwen4 / multi-image / H3 seven-section long outputs, three frequently-adjusted defaults changed — `Model Loader` `n_ctx` 8192 → **16384** (avoids KV-cache overflow during decode), `Llama-cpp Parameters` `max_tokens` 1024 → **8192** (fits the full seven-section output), and the Instruct node's `生成模式` (generation mode) `None` → **`H3 - Auto`** (style skills / V2V skill take effect by default). All runtime `max_tokens` fallbacks are aligned to 8192.
  > Existing saved workflows keep their old values; only newly added nodes use the new defaults. If an old workflow truncates output or hits decode overflow, set `n_ctx` to 16384 manually.
- **KV-cache fitting now uses the real tokenizer**: the previous char-based estimate missed chat-template and `<think>` overhead and could still overflow. Text tokens are now measured with the active model's tokenizer, with a 256-token buffer reserved for template/boundary slack, keeping `prompt + max_tokens <= n_ctx`.

#### v1.6.3
- **Qwen4 support**: added `Qwen4` / `Qwen4-Thinking` chat handler options. Qwen4 embeds its chat template in the GGUF, so the loader skips handler construction and passes `mmproj_path` + `chat_handler_kwargs` (including the thinking toggle) directly. PLE/ngram shards next to the main GGUF are auto-detected as `model_shards`.
- **Fixed Qwen4 vision detection**: image inputs on a Qwen4 model with a loaded mmproj no longer falsely error with `not configured with a mmproj module`.
- **Dependency upgraded to llama-cpp-python 0.4.10+cu132** (JamePeng wheels, 2026-12-05): 0.3.49 cannot parse Qwen4's pre-tokenizer. `requirements.txt` defaults to cu132 (Win/Linux), keeps cu131/cu130/cu128 as commented alternatives, macOS uses Metal.
- See [README_zh.md](./README_zh.md) for the full changelog.

## Acknowledgments
- [llama-cpp-python](https://github.com/JamePeng/llama-cpp-python) @JamePeng
- [ComfyUI-llama-cpp](https://github.com/kijai/ComfyUI-llama-cpp) @kijai
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI) @comfyanonymous
