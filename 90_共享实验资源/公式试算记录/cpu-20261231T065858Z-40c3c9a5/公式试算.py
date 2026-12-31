"""只做公式一致性试算，不启动模型或写入论文。默认要求 CUDA，--device cpu 仅用于排错。"""
import argparse
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from uuid import uuid4

import numpy as np
import torch

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
E01 = ROOT / "90_共享实验资源/核验交接_20261231/输入"
K01 = ROOT / "90_共享实验资源/核验交接_20261231/输入/cache.json"
INPUTS = [E01/"A05.csv", E01/"H03.csv", K01]
ATOL = 1e-10
SEED = 20261231


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(path, count):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != count:
        raise ValueError(f"{path.name} 行数变化，请先核对版本")
    return rows


def a05(T):
    """A05 C24。对 202 组 (h,l,rho) 枚举三条风险直线的交点和两个端点。"""
    rows = records(INPUTS[0], 202)
    def col(k):
        return [float(Fraction(r[k])) for r in rows]
    h, l, rho = (T(col(k)) for k in ("h", "l", "rho"))
    ll = (1-rho)*l.square() + rho*l
    hl = (1-rho)*l*h + rho*torch.minimum(h, l)
    a = torch.stack([1-2*l+ll, 1-l, torch.ones_like(l)], dim=1)
    b = torch.stack([1-l, 1-(h+l)/2+hl/4, 1-h], dim=1)
    m = b-a
    i, j = [0, 0, 1], [1, 2, 2]
    den = m[:, i] - m[:, j]
    x = (a[:, j] - a[:, i]) / torch.where(den == 0, 1., den)
    feasible = (den != 0) & (x >= 0) & (x <= 1)
    # 无效交点替换为已有端点 0，避免 NaN 进入极值。
    x = torch.cat([torch.zeros_like(x[:, :1]), torch.ones_like(x[:, :1]),
                   torch.where(feasible, x, 0.)], dim=1)
    risk = (a[:, None, :] + x[:, :, None]*m[:, None, :]).amax(2).amin(1)
    return risk, np.array(col("risk"))


def h03(T):
    """H03 C11。G(rho)=(1-rho)G0+rho G1。CPU 用精确分数计算 448 棵树/信念组合的参照。"""
    rows = records(INPUTS[1], 448)
    g = [(Fraction(r["gain0"]), Fraction(r["gain1"])) for r in rows]
    rates = [Fraction(i, 100) for i in range(101)]
    expected = np.array([[float(x + r*(y-x)) for r in rates] for x, y in g])
    endpoints = T([[float(x), float(y)] for x, y in g])
    rho = T([float(r) for r in rates])
    return endpoints @ torch.stack([1-rho, rho]), expected


def cache31(T):
    """3.1 C81。按 0.2 ΔA + 0.8 sum(Δi)/g - C 核算。g=0 的净节省为零。"""
    data = json.loads(K01.read_text(encoding="utf-8"))
    if len(data) != 78:
        raise ValueError("K01 记录数变化")
    packed, ref = [], []
    for cell in data:
        g = cell["g"]
        base = cell["arms"]["base"]
        for key in ("touch", "pin"):
            arm = cell["arms"][key]
            if len(arm["ret"]) != g+1 or len(base["ret"]) != g+1 or not 0 <= g <= 12:
                raise ValueError("回访数量不符")
            d = [s["hit"]-b["hit"] for s, b in zip(arm["ret"], base["ret"])]
            packed.append([g, arm["cost"]-base["cost"], *d, *([0]*(12-g))])
            ref.append(arm["net"])
    a = T(packed)
    g = a[:, 0]
    net = .2*a[:, 2] + .8*a[:, 3:].sum(1)/g.clamp_min(1) - a[:, 1]
    return torch.where(g == 0, 0., net), np.array(ref)


def grad25(T):
    """2.5 的缩小算例。Z=(X ⊙ v)W，对 16 个标签的平均交叉熵求通道梯度。"""
    rng = np.random.default_rng(SEED)
    x = rng.standard_normal((16, 1024))
    w = rng.standard_normal((1024, 128))/32
    y = rng.integers(0, 128, size=16)
    v = T(np.ones(1024)).requires_grad_()
    z = (T(x)*v) @ T(w)
    labels = torch.as_tensor(y, device=v.device, dtype=torch.long)
    loss = torch.nn.functional.cross_entropy(z, labels)
    grad, = torch.autograd.grad(loss, v)
    # 独立 NumPy 解析梯度，v 初始为 1。使用合成投影，不加载 Qwen 权重。
    logits = x @ w
    p = np.exp(logits - logits.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    p[np.arange(len(y)), y] -= 1.
    return grad, (x * (p @ w.T)).mean(axis=0)


CASES = {"A05": a05, "H03": h03, "3.1": cache31, "2.5_synthetic": grad25}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=["cuda", "cpu"], default="cuda")
    args = parser.parse_args()
    started = time.perf_counter()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run = HERE.parent/"公式试算记录"/f"{args.device}-{stamp}-{uuid4().hex[:8]}"
    run.mkdir(parents=True, exist_ok=False)
    print("记录目录", run, flush=True)
    result = dict(run=run.name, requested=args.device, started_utc=stamp, cwd=os.getcwd(),
                  argv=sys.orig_argv, python=sys.version, interpreter=sys.executable,
                  platform=platform.platform(), torch=str(torch.__version__), cuda=torch.version.cuda,
                  numpy=np.__version__, seed=SEED, dtype="float64", atol=ATOL, rtol=0,
                  cases={}, status="failed", exit=1)
    try:
        (run/HERE.name).write_bytes(HERE.read_bytes())
        result["sha256"] = {str(f.relative_to(ROOT)):sha(f) for f in [HERE, *INPUTS]}
        if args.device == "cuda":
            if not torch.cuda.is_available():
                raise RuntimeError("当前进程无法使用 CUDA，已停止。请核对本机设备访问权限。")
            device = torch.device("cuda", torch.cuda.current_device())
            result["gpu"] = torch.cuda.get_device_name(device)
            result["capability"] = list(torch.cuda.get_device_capability(device))
            result["driver"] = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
                text=True, timeout=12).strip()
        else:
            device = torch.device("cpu")
        result["device"] = str(device)
        print("执行设备", device, result.get("gpu", ""), flush=True)
        def tensor(a):
            return torch.as_tensor(a, dtype=torch.float64, device=device)
        for name, fn in CASES.items():
            t0 = time.perf_counter()
            actual, expected = fn(tensor)
            if device.type == "cuda":
                torch.cuda.synchronize(device)
            if actual.device != device or actual.dtype != torch.float64:
                raise RuntimeError(f"{name} 设备或精度不符")
            values = actual.detach().cpu().numpy()
            if values.shape != expected.shape or not values.size:
                raise ValueError(f"{name} 输出维度不符")
            np.savez_compressed(run/(name+".npz"), computed=values, reference=expected)
            diff = np.abs(values-expected)
            finite = bool(np.isfinite(diff).all())
            err = float(diff.max()) if finite else None
            passed = finite and err <= ATOL
            result["cases"][name] = dict(count=values.size, shape=list(values.shape),
                 device=str(actual.device), max_abs=err, passed=passed,
                 elapsed_s=time.perf_counter()-t0)
            print(name, values.size, "max_abs", err, "PASS" if passed else "FAIL", flush=True)
        if not all(value["passed"] for value in result["cases"].values()):
            raise ValueError("有公式未通过数值核对")
        result.update(status="passed", exit=0)
    except Exception as exc:
        result["error"] = str(exc)
        (run/"error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        print("FAIL", exc, file=sys.stderr)
    finally:
        result["elapsed_s"] = time.perf_counter()-started
        result["outputs"] = {p.name:sha(p) for p in run.iterdir() if p.is_file()}
        (run/"result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2,
            allow_nan=False)+"\n", encoding="utf-8")
    print(args.device.upper(), result["status"], run.name, flush=True)
    return result["exit"]


if __name__ == "__main__":
    raise SystemExit(main())
