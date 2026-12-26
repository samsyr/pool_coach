"""Load the detector for PyTorch or, on GPUs without CUDA, for ncnn and Vulkan."""

from __future__ import annotations

import importlib.util
import logging
import math
import shutil
import tempfile
from pathlib import Path

from pool_coach import settings

logger = logging.getLogger(__name__)

BACKENDS = ("pytorch", "vulkan")
STRIDE = 32
VULKAN_CPU_DEVICE = 3  # VK_PHYSICAL_DEVICE_TYPE_CPU, e.g. llvmpipe


def input_shape(frame_width: float, frame_height: float, imgsz: int) -> tuple[int, int]:
    """Return (height, width) scaled to imgsz on the long side and padded to the stride."""
    if frame_width <= 0 or frame_height <= 0:
        return (math.ceil(imgsz / STRIDE) * STRIDE,) * 2
    scale = imgsz / max(frame_width, frame_height)
    return tuple(
        math.ceil(round(side * scale) / STRIDE) * STRIDE for side in (frame_height, frame_width)
    )


def find_gpu(ncnn) -> int:
    """Pick a discrete GPU if there is one, never a software renderer."""
    devices = [(ncnn.get_gpu_info(i).type(), i) for i in range(ncnn.get_gpu_count())]
    devices = [device for device in devices if device[0] != VULKAN_CPU_DEVICE]
    if not devices:
        raise RuntimeError("No Vulkan GPU found. Use --backend pytorch")
    index = min(devices)[1]  # ncnn types: 0 discrete, 1 integrated, 2 virtual
    logger.info("Vulkan GPU: %s", ncnn.get_gpu_info(index).device_name())
    return index


def converted_model(yolo, shape: tuple[int, int]) -> Path:
    """Convert the weights once per input shape. Git ignores directories under model/."""
    weights = settings.MODEL_PATH
    height, width = shape
    target = weights.parent / f"{weights.stem}_{width}x{height}_ncnn_model"
    if target.is_dir() and (target / "metadata.yaml").stat().st_mtime >= weights.stat().st_mtime:
        return target
    if importlib.util.find_spec("pnnx") is None:
        raise RuntimeError('Converting the model needs pnnx: pip install -e ".[vulkan]"')
    logger.info("Converting the model for %d x %d input (first run only)", width, height)
    with tempfile.TemporaryDirectory(dir=weights.parent, prefix=".convert-") as directory:
        copy = Path(directory, weights.name)
        shutil.copy(weights, copy)
        exported = Path(yolo(str(copy), task="detect").export(format="ncnn", imgsz=list(shape)))
        if target.is_dir():
            shutil.rmtree(target)
        exported.rename(target)
    return target


def load_detector(yolo, backend: str, imgsz: int | None, frame_size: tuple[float, float]):
    """Return the model and the extra arguments its track() calls need."""
    if backend not in BACKENDS:
        raise ValueError(f"Unknown backend {backend!r}. Choose from: {', '.join(BACKENDS)}")
    if backend == "pytorch":
        model = yolo(str(settings.MODEL_PATH), task="detect")
        return model, {"imgsz": imgsz} if imgsz else {}
    try:
        import ncnn
    except ImportError as error:
        raise RuntimeError('The vulkan backend needs ncnn: pip install -e ".[vulkan]"') from error
    gpu = find_gpu(ncnn)
    shape = input_shape(*frame_size, imgsz or settings.VULKAN_IMGSZ)
    model = yolo(str(converted_model(yolo, shape)), task="detect")
    return model, {"imgsz": list(shape), "device": f"vulkan:{gpu}"}
