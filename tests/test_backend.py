import os
from unittest.mock import Mock

import pytest

from pool_coach import settings
from pool_coach.vision import backend


@pytest.mark.parametrize(
    "size,imgsz,expected",
    [
        ((1920, 1080), 960, (544, 960)),
        ((1920, 1080), 640, (384, 640)),
        ((1080, 1920), 960, (960, 544)),
        ((640, 480), 500, (384, 512)),
        ((0, 0), 640, (640, 640)),
    ],
)
def test_input_shape(size, imgsz, expected):
    assert backend.input_shape(*size, imgsz) == expected


def fake_ncnn(*types):
    ncnn = Mock()
    ncnn.get_gpu_count.return_value = len(types)
    ncnn.get_gpu_info.side_effect = lambda i: Mock(type=lambda: types[i])
    return ncnn


def test_gpu_choice():
    assert backend.find_gpu(fake_ncnn(3, 1, 0)) == 2
    assert backend.find_gpu(fake_ncnn(3, 1)) == 1
    for types in ((), (3,)):
        with pytest.raises(RuntimeError, match="No Vulkan GPU"):
            backend.find_gpu(fake_ncnn(*types))


def test_pytorch_is_unchanged_by_default():
    yolo = Mock()
    model, options = backend.load_detector(yolo, "pytorch", None, (1920, 1080))
    yolo.assert_called_once_with(str(settings.MODEL_PATH), task="detect")
    assert model is yolo.return_value
    assert options == {}
    assert backend.load_detector(yolo, "pytorch", 640, (1920, 1080))[1] == {"imgsz": 640}


def test_unknown_backend():
    with pytest.raises(ValueError, match="Unknown backend"):
        backend.load_detector(Mock(), "cuda", None, (1920, 1080))


def test_conversion_is_cached_until_weights_change(monkeypatch, tmp_path):
    weights = tmp_path / "best.pt"
    weights.touch()
    monkeypatch.setattr(settings, "MODEL_PATH", weights)
    monkeypatch.setattr(backend.importlib.util, "find_spec", Mock())
    exports = []

    def yolo(path, task):
        def export(format, imgsz):
            exports.append(imgsz)
            output = tmp_path / os.path.dirname(path) / "best_ncnn_model"
            output.mkdir()
            (output / "metadata.yaml").touch()
            return str(output)

        return Mock(export=export)

    target = backend.converted_model(yolo, (544, 960))
    assert target == tmp_path / "best_960x544_ncnn_model"
    assert backend.converted_model(yolo, (544, 960)) == target
    assert exports == [[544, 960]]
    future = target.joinpath("metadata.yaml").stat().st_mtime + 10
    os.utime(weights, (future, future))
    backend.converted_model(yolo, (544, 960))
    assert len(exports) == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == ["best.pt", target.name]
