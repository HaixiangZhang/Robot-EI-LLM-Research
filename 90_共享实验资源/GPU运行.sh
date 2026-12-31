#!/usr/bin/env bash
# 本机手动入口。无参数只做 CUDA 自检，绝不自动选取或启动研究任务。
set -euo pipefail
usage() {
    printf '%s\n' 'bash GPU运行.sh [--check]                 仅检查项目环境并验证 CUDA 矩阵运算' \
                  'bash GPU运行.sh --python 脚本.py [参数…]   自检通过后才运行指定的 Python 文件'
}
target_file=''
case "${1---check}" in
    -h|--help) usage; exit 0 ;;
    --check) (( $# <= 1 )) || { usage >&2; exit 64; } ;;
    --python)
        shift
        if (( $# == 0 )) || [[ $1 != *.py || ! -f $1 || ! -r $1 ]]; then
            echo '需要指定可读的 Python 脚本路径。' >&2
            exit 64
        fi
        target_file=$(realpath -- "$1")
        shift ;;
    *) usage >&2; exit 64 ;;
esac

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
py=$(command -v "${RESEARCH_PYTHON:-python}" || true)
check="$root/90_共享实验资源/核验交接_20261231/GPU检查.py"
if [[ ! -x $py || ! -r $check ]]; then
    printf '请检查解释器和自检程序是否存在。\n%s\n%s\n' "$py" "$check" >&2
    exit 66
fi

# 默认使用当前激活环境，也可用 RESEARCH_PYTHON 指定解释器。
if "$py" -IB "$check"; then
    if [[ -n $target_file ]]; then
        exec "$py" -IB "$target_file" "$@"
    fi
    exit 0
else
    status=$?
    if [[ ! -c /dev/nvidiactl || ! -c /dev/nvidia0 || ! -c /dev/nvidia-uvm ]]; then
        echo '当前环境缺少本机所需的 NVIDIA 设备文件。请在 Ubuntu 本机普通终端检查。' >&2
    else
        echo '已发现设备文件，请查看上方 CUDA 初始化、设备选择和 PyTorch 诊断。' >&2
    fi
    echo '自检失败，未启动目标脚本。' >&2
    exit "$status"
fi
