"""Bundled, offline pose references; no model, download or generation involved."""
import json
import re
from functools import lru_cache
from pathlib import Path

from aiohttp import web
from PIL import Image
from server import PromptServer

from .image_input_utils import pil2tensor

RESOURCE_ROOT = Path(__file__).parent / "resources" / "pose-gallery"
IMAGE_EXTS = {".webp", ".png", ".jpg", ".jpeg"}


def _safe_relative_file(value):
    """Validate a manifest image path; return it only when it stays inside images/."""
    if not isinstance(value, str) or not value.startswith("images/"):
        return None
    name = value[len("images/"):]
    if not name or "/" in name or "\\" in name or ".." in name:
        return None
    if Path(name).suffix.lower() not in IMAGE_EXTS:
        return None
    return value


def _derive_id(label):
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", label).strip("_")
    if not slug:
        slug = "pose"
    if slug[0].isdigit():
        slug = "pose_" + slug
    return slug


def _scan_items():
    """Fallback catalog for a user-supplied image set (e.g. black-background skeletons)."""
    items, used = [], set()
    for path in sorted((RESOURCE_ROOT / "images").glob("*"), key=lambda p: p.name):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTS:
            continue
        label = re.sub(r"(?i)\.pose$", "", path.stem).strip() or path.stem
        series = re.sub(r"\s*\([0-9]+\)$", "", label).strip() or label
        base = _derive_id(label)
        identifier = base
        suffix = 2
        while identifier in used:
            identifier = f"{base}_{suffix}"
            suffix += 1
        used.add(identifier)
        items.append({
            "id": identifier,
            "system": "骨架姿态",
            "number": series,
            "category": series,
            "name": label,
            "angle": "正面",
            "file": f"images/{path.name}",
            "bytes": path.stat().st_size,
        })
    return items


@lru_cache(maxsize=1)
def catalog():
    data = json.loads((RESOURCE_ROOT / "manifest.json").read_text(encoding="utf-8"))
    if data.get("version") != 1 or not data.get("items"):
        raise ValueError("姿势目录无效，请检查插件素材是否完整。")

    seen = set()
    usable = []
    for item in data["items"]:
        identifier = item.get("id", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", identifier) or identifier in seen:
            raise ValueError("姿势目录包含无效或重复 ID。")
        relative = _safe_relative_file(item.get("file"))
        if relative is None:
            raise ValueError("姿势图片路径无效。")
        seen.add(identifier)
        if (RESOURCE_ROOT / relative).is_file():
            usable.append(dict(item, file=relative))

    # A replaced image set (e.g. pose skeleton PNGs) leaves every manifest entry
    # pointing at a missing file. Scan the image folder instead of showing an
    # empty/broken gallery.
    if not usable:
        usable = _scan_items()
    if not usable:
        raise ValueError("姿势目录无效，images 目录中没有可用图片。")
    return dict(data, items=usable, format="auto")


@lru_cache(maxsize=1)
def item_index():
    return {item["id"]: item for item in catalog()["items"]}


def selected_item(identifier):
    item = item_index().get(identifier)
    if item is None:
        raise ValueError("请打开姿势库并选择一个有效视角。")
    return item


def image_path(item):
    path = RESOURCE_ROOT / item["file"]
    if not path.is_file():
        raise FileNotFoundError("参考图缺失，请恢复插件的 pose-gallery 素材目录。")
    return path


@PromptServer.instance.routes.get("/gallery/pose-gallery/catalog")
async def get_catalog(_request):
    try:
        return web.json_response(catalog())
    except (ValueError, OSError) as error:
        return web.json_response({"error": str(error)}, status=500)


@PromptServer.instance.routes.get("/gallery/pose-gallery/image/{identifier}")
async def get_image(request):
    try:
        return web.FileResponse(image_path(selected_item(request.match_info["identifier"])))
    except (ValueError, OSError):
        raise web.HTTPNotFound(text="姿势不存在或图片缺失")


class PoseReference:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"🧍姿势ID": ("STRING", {"default": "", "multiline": False})}}

    RETURN_TYPES = ("IMAGE", "STRING", "STRING")
    RETURN_NAMES = ("🖼️姿势参考图", "📝姿势说明", "🆔姿势ID")
    FUNCTION = "load_pose"
    CATEGORY = "📚 本地图库"
    DESCRIPTION = "打开本地姿势库，选择姿势与视角。输出标准 IMAGE；不会调用模型。"

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        try:
            stat = image_path(selected_item(kwargs.get("🧍姿势ID", ""))).stat()
            return f"{stat.st_mtime_ns}:{stat.st_size}"
        except (ValueError, OSError):
            return float("nan")

    def load_pose(self, **kwargs):
        item = selected_item(kwargs.get("🧍姿势ID", ""))
        with Image.open(image_path(item)) as image:
            tensor = pil2tensor(image)
        description = f"{item['name']}；{item['system']}；{item['category']}；{item['angle']}；{item['number']}"
        return tensor, description, item["id"]


NODE_CLASS_MAPPINGS = {"PoseReference": PoseReference}
NODE_DISPLAY_NAME_MAPPINGS = {"PoseReference": "🧍 姿势图库"}
