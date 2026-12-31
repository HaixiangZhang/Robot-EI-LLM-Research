# 共享环境与复现

## 仅克隆 GitHub 仓库时

从仓库根目录运行。四组公式直接读[共享输入](核验交接_20261231/输入/)，不依赖论文、模型或历史归档。只读复核需要 Python 和 NumPy，重新计算还需 PyTorch。参考版本为 Python 3.12、NumPy 2.2.6、PyTorch 2.10.0。可用现有环境或下方 Conda 配置。

```bash
# 核对归档的 CUDA 数组与 CPU 基准，不需要显卡
python -IB 90_共享实验资源/核验公式.py --record cuda-20261231T064522Z-931fce7d
# 本机重新计算并保存新记录
python -IB 90_共享实验资源/核验公式.py --device cpu
# 仅在可用的 NVIDIA 环境执行
python -IB 90_共享实验资源/核验公式.py --device cuda
```

成功应显示“核对通过”和 46630。只读复核不会证明本机支持 CUDA。Linux 的 GPU运行.sh 使用当前 python，可设置 RESEARCH_PYTHON。历史命令中的绝对路径只用于追溯。协作版 [pip 清单](核验交接_20261231/pip-freeze-shared.txt) 省去两个本机可编辑项目。核验交接目录的脚本是历史快照，请使用上面顶层入口。

下方整题校验、复算和历史回放需要另行授权的 03、99 等本地资料。

本目录保存配置、程序、校验索引和公式运行记录。原 R03、R04 安装树、权重与缓存打包保存在[离线归档](../99_历史归档/迁移前复现/README.md)。不要把 site-packages、下载缓存或 Conda 前缀复制到论文目录。

## 在本机工作

从 Research 根目录运行。环境检查使用当前 python3 和 Conda 的 lerobot，后者可由 `RESEARCH_MODEL_ENV` 选择。当前理论组的环境检查与复算可用 `RESEARCH_THEORY_ENV` 指定 Conda 环境。为保留当时行为，历史回放仍由原脚本调用 python3。旧理论复算采用系统 Python 3.10.12、NumPy 1.21.5、SciPy 1.8.0。模型和通用公式用 lerobot 内的 Python 3.12.13、Torch 2.10.0+cu128、NumPy 2.2.6、Transformers 5.5.4。

```bash
python3 -B 90_共享实验资源/复现.py 环境
python3 -B 90_共享实验资源/复现.py 校验
conda run -n lerobot python -IB 90_共享实验资源/核验公式.py --device cpu
conda run -n lerobot python -IB 90_共享实验资源/核验公式.py
```

前两条不产生实验数据。后两条各保存一次独立记录，最后一条要求实际可用的 CUDA。可用 [GPU运行.sh](GPU运行.sh) 单独自检。详见[公式说明](公式试算说明.md)。不将 CPU 数据登记为 GPU 成功。

## Conda 配置

|文件|用途|
|---|---|
|[environment.yml](环境/environment.yml)|模型与数值公式的主要依赖，默认新环境名 research-model。只在需要新建环境时使用|
|[theory.yml](环境/theory.yml)|理论环境的版本基准，默认新环境名 research-theory。旧实验复算仍用原系统解释器|
|[conda-linux-64.lock](环境/conda-linux-64.lock)|lerobot 的 Linux x86-64 Conda 包精确构建清单。仅含 Conda 管理的部分，不包含 pip、模型或 NVIDIA 驱动|
|[分层版本.json](环境/分层版本.json)|记录当时的基础环境和每个增量目录的 Python 包版本。按后端查阅，不能合并为一份安装列表|
|[复现索引.json](环境/复现索引.json)|迁移时各题代码、数据和共用输入的 SHA-256 基准。新增证据另起基准并留存旧清单，不能用重新计算摘要来掩盖不一致|

新机器可按需创建独立环境，保留原环境直至验证完毕。以下操作需要对应软件源或已缓存的安装包。本次实际验证的是已有 lerobot，未在空环境安装全部包。两份 YAML 均为新建配置，不能替代下面的历史运行库。

```bash
conda env create -f 90_共享实验资源/环境/environment.yml
conda env create -f 90_共享实验资源/环境/theory.yml
RESEARCH_MODEL_ENV=research-model python3 -B 90_共享实验资源/复现.py 环境
RESEARCH_THEORY_ENV=research-theory python3 -B 90_共享实验资源/复现.py 复算 理论
```

本机尝试从锁文件离线重建时，缓存缺少 6 个 Conda 包，未完成新建。已用现有环境重算结果。切换环境后，先核对版本，再核对输出。

## 用当前文件重算 Q02

```bash
python3 -B 90_共享实验资源/复现.py 复算 理论
python3 -B 90_共享实验资源/复现.py 复算 AIHT
```

省略组名可顺序运行两组。程序按[复现索引](环境/复现索引.json)核对选中的源文件与数据，再在临时目录拼回原命令所需的相对路径。理论组复算 E01–E05，逐字节比对表格和标准输出。AIHT 组校验运行资源包，从中解出 17 个输入，在现有 Conda 环境比对主表、计时与追加核验三份记录，预留 2 GiB 临时空间。两组均使用已记录的数据，不重新训练或计时。失败的 P02 保留供追溯，正式结果核对 P03。验证结束自动移除临时目录。

## 历史复现

先执行 `python3 -B 90_共享实验资源/复现.py 校验 3.2` 检查现有材料。命令只核对文件摘要。需要验证历史实验数值时执行 `python3 -B 90_共享实验资源/复现.py 回放`。回放针对冻结批次，不会把当前稿的变更算入旧实验。若要修改旧脚本或新采数据，先按[还原步骤](../99_历史归档/迁移前复现/README.md)获取隔离工作副本。

SGLang 0.5.10 采用 Torch 2.9.1、Transformers 5.3.0。vLLM 0.17.1 使用 Torch 2.10.0、Transformers 4.57.6。两者共享 Conda 基础环境，按原 engine04.env 分别设置进程搜索路径。旧库含编译组件、模型及当时的增量安装树。不同引擎不要混入同一 Python 进程。GPU 重采还需相容的硬件、驱动和可访问的显卡设备。
