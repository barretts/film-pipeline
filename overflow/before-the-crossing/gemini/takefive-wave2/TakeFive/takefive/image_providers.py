"""Pluggable still-image backends decoupling TakeFive from FLUX.2-klein."""
from __future__ import annotations

import base64
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
from typing import Any, Protocol
import urllib.request

from .ir import StillIntent


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _ordered_refs(intent: StillIntent) -> list[tuple[str, Path]]:
    """Collect semantic image references in deterministic order."""
    refs: list[tuple[str, Path]] = []
    if intent.previous_frame:
        refs.append(("previous_frame", Path(intent.previous_frame)))
    if intent.location_plate:
        refs.append(("location", Path(intent.location_plate)))
    for p in intent.cast_refs:
        refs.append(("cast", Path(p)))
    for p in intent.prop_refs:
        refs.append(("prop", Path(p)))
    if intent.blender_clay:
        refs.append(("blender_clay", Path(intent.blender_clay)))
    return refs


def compile_prompt(intent: StillIntent) -> tuple[str, list[tuple[str, Path]]]:
    """Translate a model-agnostic StillIntent into an explicit reference-indexed prompt."""
    refs = _ordered_refs(intent)
    parts = [f"Live-action film photograph. {intent.style}", f"{intent.framing}."]
    if intent.visible_cast:
        parts.append(f"Visible cast: {', '.join(intent.visible_cast)} only.")
    else:
        parts.append("No people visible.")
    if intent.eyeline:
        parts.append(f"Subject eyeline: {intent.eyeline.to_prompt_phrase()}.")
    parts.append(intent.action_pose)
    if intent.surface_material:
        parts.append(f"Primary surface material: {intent.surface_material}.")
    parts.append(f"Location ({intent.location_name}): {intent.location_description}")
    for idx, (role, path) in enumerate(refs, 1):
        if role == "previous_frame":
            parts.append(f"Image {idx} is the opening photograph; preserve its faces, clothes, light and room.")
        elif role == "location":
            parts.append(f"Image {idx} supplies the empty location architecture and lighting.")
        elif role == "cast":
            desc = intent.cast_descriptions.get(path.stem, path.stem)
            parts.append(f"Image {idx} identifies cast member: {desc}.")
        elif role == "prop":
            desc = intent.prop_descriptions.get(path.stem, path.stem)
            parts.append(f"Image {idx} supplies prop design: {desc}.")
        elif role == "blender_clay":
            parts.append(
                f"Image {idx} is a 3D staging diagram only; match its camera angle, subject positions and scale, "
                "replacing all proxies with realistic people and materials."
            )
    parts.append("Single full-bleed cinematic frame, no text, subtitles, borders or watermarks.")
    return " ".join(p.strip() for p in parts if p.strip()), refs


class ImageProvider(Protocol):
    name: str

    def render(self, intent: StillIntent, output_path: Path) -> dict[str, Any]:
        """Generate or retrieve a cached PNG at output_path and return a provenance receipt."""
        ...


class Flux2KleinLocalProvider:
    """Default local 4-step FLUX.2-klein FP8 adapter via ComfyUI API graph."""
    name = "local:flux2-klein"

    def __init__(self, unet: str = "flux-2-klein-4b-fp8.safetensors",
                 clip: str = "qwen_3_4b.safetensors",
                 vae: str = "flux2-vae.safetensors"):
        self.unet = unet
        self.clip = clip
        self.vae = vae

    def build_graph(self, intent: StillIntent) -> tuple[dict[str, Any], str, list[tuple[str, Path]]]:
        prompt, refs = compile_prompt(intent)
        nodes: dict[str, Any] = {}

        def add(kind: str, **inputs: Any) -> list[Any]:
            key = str(len(nodes) + 1)
            nodes[key] = {"class_type": kind, "inputs": inputs}
            return [key, 0]

        model = add("UNETLoader", unet_name=self.unet, weight_dtype="default")
        clip = add("CLIPLoader", clip_name=self.clip, type="flux2", device="default")
        vae = add("VAELoader", vae_name=self.vae)
        pos = add("CLIPTextEncode", text=prompt, clip=clip)
        neg = add("ConditioningZeroOut", conditioning=pos)
        for _, ref_path in refs:
            img = add("LoadImage", image=ref_path.name)
            lat = add("VAEEncode", pixels=img, vae=vae)
            pos = add("ReferenceLatent", conditioning=pos, latent=lat)
            neg = add("ReferenceLatent", conditioning=neg, latent=lat)
        noise = add("RandomNoise", noise_seed=intent.seed)
        sampler = add("KSamplerSelect", sampler_name="euler")
        sigmas = add("Flux2Scheduler", steps=4, width=intent.width, height=intent.height)
        latent = add("EmptyFlux2LatentImage", width=intent.width, height=intent.height, batch_size=1)
        guider = add("CFGGuider", model=model, positive=pos, negative=neg, cfg=1.0)
        sample = add("SamplerCustomAdvanced", noise=noise, guider=guider, sampler=sampler,
                     sigmas=sigmas, latent_image=latent)
        decoded = add("VAEDecode", samples=sample, vae=vae)
        save = add("SaveImage", images=decoded, filename_prefix=f"look-{intent.beat_id}")
        return nodes, save[0], refs

    def render(self, intent: StillIntent, output_path: Path, *, engine: Any = None) -> dict[str, Any]:
        graph, out_node, refs = self.build_graph(intent)
        if engine is None:
            raise RuntimeError("Flux2KleinLocalProvider.render() requires an active LocalEngine instance")
        for _, ref_path in refs:
            dest = engine.inputs / ref_path.name
            if not dest.exists():
                shutil.copyfile(ref_path, dest)
        result = engine.run(graph, {out_node: ("look", intent.beat_id)})[("look", intent.beat_id)]
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(result, output_path)
        return {
            "provider": self.name,
            "sha256": _sha256_file(output_path),
            "cost_usd": 0.0,
            "refs": {p.name: _sha256_file(p) for _, p in refs if p.is_file()},
        }


class ComfyWorkflowTemplateProvider:
    """Drop-in adapter for ANY local ComfyUI API JSON workflow (FLUX.1-Dev Depth, Qwen-Image, Chroma, etc.).

    Supported placeholders inside the JSON template strings:
      {{prompt}}, {{seed}}, {{width}}, {{height}}, {{depth_image}}, {{clay_image}}, {{ref_0}}, {{ref_1}}, ...
    """
    name = "local:comfy-workflow"

    def __init__(self, template_path: Path):
        self.template_path = Path(template_path)
        self.template = json.loads(self.template_path.read_text(encoding="utf-8-sig"))

    def materialize_graph(self, intent: StillIntent) -> tuple[dict[str, Any], list[Path]]:
        prompt, refs = compile_prompt(intent)
        replacements: dict[str, Any] = {
            "{{prompt}}": prompt,
            "{{seed}}": intent.seed,
            "{{width}}": intent.width,
            "{{height}}": intent.height,
            "{{clay_image}}": Path(intent.blender_clay).name if intent.blender_clay else "",
            "{{depth_image}}": Path(intent.blender_depth).name if intent.blender_depth else "",
        }
        files_to_stage: list[Path] = []
        for idx, (_, p) in enumerate(refs):
            replacements[f"{{{{ref_{idx}}}}}"] = p.name
            files_to_stage.append(p)
        if intent.blender_depth:
            files_to_stage.append(Path(intent.blender_depth))

        def walk(obj: Any) -> Any:
            if isinstance(obj, dict):
                return {k: walk(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [walk(v) for v in obj]
            if isinstance(obj, str):
                if obj in replacements:
                    return replacements[obj]
                out = obj
                for token, val in replacements.items():
                    if token in out:
                        out = out.replace(token, str(val))
                return out
            return obj

        return walk(deepcopy(self.template)), files_to_stage

    def render(self, intent: StillIntent, output_path: Path, *, engine: Any = None,
               output_node: str = "save") -> dict[str, Any]:
        graph, files = self.materialize_graph(intent)
        if engine is None:
            raise RuntimeError("ComfyWorkflowTemplateProvider.render() requires an active LocalEngine instance")
        for src in files:
            if src.is_file():
                dest = engine.inputs / src.name
                if not dest.exists():
                    shutil.copyfile(src, dest)
        save_id = output_node if output_node in graph else next(
            k for k, v in graph.items() if v.get("class_type") == "SaveImage"
        )
        result = engine.run(graph, {save_id: ("look", intent.beat_id)})[("look", intent.beat_id)]
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(result, output_path)
        return {
            "provider": f"{self.name}:{self.template_path.name}",
            "sha256": _sha256_file(output_path),
            "cost_usd": 0.0,
        }


class OpenRouterImageProvider:
    """Opt-in cloud image provider (OpenRouter / compatible multimodal image endpoint) with local caching."""
    name = "api:image"

    def __init__(self, model: str, api_key: str | None = None,
                 endpoint: str = "https://openrouter.ai/api/v1/chat/completions"):
        self.model = model
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY", "")
        self.endpoint = endpoint

    def build_payload(self, intent: StillIntent) -> dict[str, Any]:
        prompt, refs = compile_prompt(intent)
        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        for _, path in refs:
            if path.is_file():
                b64 = base64.b64encode(path.read_bytes()).decode("ascii")
                content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}})
        return {
            "model": self.model,
            "modalities": ["image", "text"],
            "messages": [{"role": "user", "content": content}],
        }

    def render(self, intent: StillIntent, output_path: Path) -> dict[str, Any]:
        if not self.api_key:
            raise RuntimeError("Set OPENROUTER_API_KEY to use api:image")
        payload = self.build_payload(intent)
        req = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.load(resp)
        # Extract base64 data URI from OpenRouter multimodal response
        images = data["choices"][0]["message"].get("images") or []
        if not images:
            raise RuntimeError(f"Image API returned no image payload for {intent.beat_id}")
        url = images[0]["image_url"]["url"]
        _, b64_data = url.split(",", 1)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(base64.b64decode(b64_data))
        return {
            "provider": f"{self.name}:{self.model}",
            "sha256": _sha256_file(output_path),
            "cost_usd": float(data.get("usage", {}).get("cost", 0.0)),
        }


def get_image_provider(spec: str, *, workflow_path: Path | None = None, api_key: str | None = None) -> Any:
    if spec == "local:flux2-klein":
        return Flux2KleinLocalProvider()
    if spec.startswith("local:comfy-workflow"):
        path = workflow_path or Path(spec.split(":", 2)[2])
        return ComfyWorkflowTemplateProvider(path)
    if spec.startswith("api:image:"):
        return OpenRouterImageProvider(model=spec.split(":", 2)[2], api_key=api_key)
    raise ValueError(f"Unknown image provider spec: {spec!r}")
