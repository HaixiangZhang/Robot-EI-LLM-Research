"""运行或只读复核四组固定公式。默认要求 CUDA，不以 CPU 结果替代。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np


HOME = Path(__file__).resolve().parent
ROOT = HOME.parent
SCRIPT = HOME / "公式试算.py"
RUNS = HOME / "公式试算记录"
BASE = RUNS / "cpu-20261231T054458Z-5e01e5fe"
BASE_SHA = "fb7f05278ab338f77bf9dc6baf5c1d61d3401b5dd2c94be600e85a7a28a6d2a7"
SHAPES = {"A05": (202,), "H03": (448, 101), "3.1": (156,), "2.5_synthetic": (1024,)}
ATOL = 1e-10


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_record(folder, device, hashes):
    report = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    require(report["run"] == folder.name, "编号与目录不一致")
    require(report["status"] == "passed" and report["exit"] == 0,
            report.get("error", "原运行没有成功退出"))
    actual = report["device"]
    require(report["requested"] == device, "请求设备不符")
    if device == "cuda":
        require(re.fullmatch(r"cuda:[0-9]+", actual) and report.get("gpu")
                and report.get("driver") and report.get("cuda"), "缺少 CUDA 实际设备或驱动记录")
    else:
        require(actual == "cpu", "缺少 CPU 设备记录")
    require(report["sha256"] == hashes, "公式源码或输入版本与基准不一致")
    require((report["seed"], report["dtype"], report["atol"], report["rtol"])
            == (20261231, "float64", ATOL, 0), "种子、精度或误差标准不符")
    require(set(report["cases"]) == set(SHAPES), "四组公式不完整")
    require(digest(folder / SCRIPT.name) == hashes[str(SCRIPT.relative_to(ROOT))],
            "运行源码快照与基准不一致")
    values = {}
    for key, shape in SHAPES.items():
        info = report["cases"][key]
        require(info["device"] == actual and info["passed"] is True, key + " 设备或状态不符")
        f = folder / (key + ".npz")
        require(digest(f) == report["outputs"][f.name], key + " 原始输出摘要不符")
        with np.load(f, allow_pickle=False) as archive:
            v, ref = archive["computed"], archive["reference"]
        require(v.shape == ref.shape == shape == tuple(info["shape"])
                and v.size == info["count"], key + " 数量或维度不符")
        require(v.dtype == ref.dtype == np.float64 and np.isfinite(v).all()
                and np.isfinite(ref).all(), key + " 精度或有限性不符")
        err = float(np.max(np.abs(v - ref)))
        require(err == info["max_abs"] and err <= ATOL, key + " 与参照的误差不符")
        values[key] = v, ref
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=["cuda", "cpu"], default="cuda")
    parser.add_argument("--record", help="只读核对指定运行编号，省略时新建一次运行")
    args = parser.parse_args()
    baseline = BASE / "result.json"
    require(digest(baseline) == BASE_SHA, "CPU 基准记录摘要不符")
    hashes = json.loads(baseline.read_text(encoding="utf-8"))["sha256"]
    base = load_record(BASE, "cpu", hashes)
    # 校验旧布局、归档布局及共享布局。除输入目录外不允许修改冻结源码。
    frozen = (BASE / SCRIPT.name).read_bytes()
    old = "04_同行评审/全项目Q02/理论/E01"
    archive = "99_历史归档/评审记录/全项目Q02/理论/E01"
    cache = "03_在研论文/AIHT2027/补充07/K01"
    shared = "90_共享实验资源/核验交接_20261231/输入"

    def layout(e01, k01):
        def relocate(name):
            return name.replace(old, e01).replace(cache, k01)
        source = relocate(frozen.decode("utf-8")).encode("utf-8")
        expected = {relocate(name): sha for name, sha in hashes.items()}
        expected[str(SCRIPT.relative_to(ROOT))] = hashlib.sha256(source).hexdigest()
        return source, expected

    archived, migrated = layout(archive, cache)
    current, bundled = layout(shared, shared)
    require(SCRIPT.read_bytes() == current, "公式源码与冻结版不一致")
    for name, expected in bundled.items():
        require(digest(ROOT / name) == expected, "文件与基准版本不同 " + name)
    if args.record is None:
        call = subprocess.run([sys.executable, "-IB", str(SCRIPT), "--device", args.device],
                              cwd=ROOT, text=True, stdout=subprocess.PIPE)
        print(call.stdout, end="", flush=True)
        if call.returncode:
            return call.returncode
        label, status, name = call.stdout.strip().splitlines()[-1].split()
        require((label, status) == (args.device.upper(), "passed"), "没有成功结束标志")
    else:
        name = args.record
    require(re.fullmatch(args.device + r"-[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}", name),
            "运行编号与设备不匹配")
    folder = RUNS / name
    versions = {frozen: hashes, archived: migrated, current: bundled}.get(
        (folder / SCRIPT.name).read_bytes())
    require(versions is not None, "运行源码不属于受支持的冻结版本")
    data = load_record(folder, args.device, versions)
    count = 0
    for key, (v, ref) in data.items():
        cpu, original = base[key]
        require(np.array_equal(ref, original), key + " 参照值变化")
        delta = float(np.max(np.abs(v - cpu)))
        require(delta <= ATOL, key + " 与 CPU 基准差异超限")
        print(key, v.size, "与 CPU 基准的最大绝对差", delta)
        count += v.size
    print(args.device.upper(), "核对通过", name, "总数", count)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, IndexError, OSError, TypeError) as error:
        print("核验失败", error, file=sys.stderr)
        raise SystemExit(1)
