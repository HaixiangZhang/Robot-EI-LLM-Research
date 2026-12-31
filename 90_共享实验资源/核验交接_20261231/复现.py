"""从项目根目录运行。校验在当前目录只读执行，历史回放在全新目录执行。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CONF = ROOT / '90_共享实验资源/环境'
STORE = Path(os.environ.get('RESEARCH_STORE', ROOT / '99_历史归档/迁移前复现')).expanduser().resolve()
SNAPSHOTS = {
    '原布局.tar.zst': '97f7e55681b3fad352d1470bd4e9571ea9964241ba4785562221420c0ea90f1a',
    '运行资源.tar.zst': '82284393b7c177de9a07df63d8ca8dbb892cf72a5c63009dc922f848dc4404d9',
}
CONDA = os.environ.get('CONDA_EXE') or shutil.which('conda') or str(Path.home()/'miniconda3/bin/conda')
THEORY = os.environ.get('RESEARCH_THEORY_ENV')
MODEL = os.environ.get('RESEARCH_MODEL_ENV', 'lerobot')
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OMP_NUM_THREADS='1',
           OPENBLAS_NUM_THREADS='1', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for b in iter(lambda: handle.read(2**20), b''):
            h.update(b)
    return h.hexdigest()


def verify(path, expected):
    if sha(path) != expected:
        raise ValueError('文件摘要不符 ' + str(path))


def run(cmd, cwd=ROOT, *, compare=None, env=None):
    result = subprocess.run(cmd, cwd=cwd, check=True, env=env or ENV,
                            stdout=subprocess.PIPE if compare else None)
    if compare and result.stdout != (cwd / compare).read_bytes():
        raise ValueError('复算输出与记录不符 ' + compare)
    if compare:
        print('一致', compare, flush=True)


def model(*args):
    return [CONDA, 'run', '--no-capture-output', '-n', MODEL, 'python', '-IB', *args]


def index():
    return json.loads((CONF / '复现索引.json').read_text(encoding='utf-8'))


def theory(*args):
    if THEORY:
        return [CONDA, 'run', '--no-capture-output', '-n', THEORY, 'python', '-IB', *args]
    return ['python3', '-IB', *args]


def check(subject):
    data = index()['课题']
    if subject and subject not in data:
        raise ValueError('未知题号 ' + subject)
    total = 0
    for key, files in data.items():
        if subject and key != subject:
            continue
        for path, expected in files.items():
            verify(ROOT / path, expected)
        total += len(files)
        print(key, '复现材料校验通过', len(files))
    print('校验项合计', total, '含跨题共用项')


def restore(where):
    if where.exists() or where.is_symlink():
        raise ValueError('目标必须是尚不存在的新目录，防止覆盖 ' + str(where))
    if not shutil.which('zstd') or not shutil.which('tar'):
        raise ValueError('恢复需要 tar 与 zstd')
    for name, expected in SNAPSHOTS.items():
        verify(STORE / name, expected)
    where.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(where.parent).free < 9 * 2**30:
        raise ValueError('目标卷建议至少留出 9 GiB 解包及核验空间')
    where.mkdir(mode=0o700)
    for name in SNAPSHOTS:
        run(['tar', '--zstd', '--no-same-owner', '-xf', str(STORE / name)], where)
    # 旧布局的文献链接只供查阅。独立复制受冻结清单引用的 Q02 增量包。
    lib = where / '02_选题与文献/文献库'
    if not lib.exists() and (ROOT/'02_选题与文献/文献库').is_dir():
        lib.symlink_to(ROOT/'02_选题与文献/文献库', target_is_directory=True)
    arc = Path('99_历史归档/项目快照/Q02增量_20261231.tgz')
    if (ROOT/arc).is_file():
        (where/arc).parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/arc,where/arc)
    backup = where / '99_历史归档/本地备份'
    for wd, name in [(backup,'R03.sha256'), (backup/'R04依赖','../R04.sha256'),
                     (where,'04_同行评审/全项目Q02/本轮.sha256')]:
        run(['sha256sum','--quiet','-c',name],wd)
        print('原清单通过',name,flush=True)
    print('已恢复原工作目录',where,flush=True)


def check_aiht(r, e):
    ai = r/'03_在研论文/AIHT2027'
    run(['sha256sum','--quiet','-c','补充07/冻结.sha256','补充07/计时冻结.sha256','补充07/留出冻结.sha256'],ai)
    for args, ref in [(['补充07/check.py','lang','refresh','diffusion','lite','cache'],'复算02.txt'),
                      (['补充07/check.py','timing'],'计时复算.txt'),
                      (['补充07/verify_more.py'],'追加核验.txt')]:
        run(model(*args), ai, compare='补充07/'+ref, env=e)


def recalculate(group):
    """从本次整理后的实际源码和结果生成临时运行目录。仅取所需的外部权重和代码。"""
    data = index()
    with tempfile.TemporaryDirectory(prefix='research-q02-') as tmp:
        r = Path(tmp)
        e = dict(ENV, TMPDIR=tmp)
        for name in ([group] if group else ['理论', 'AIHT']):
            print('从当前文件复算 Q02', name, flush=True)
            for dest, (src, digest) in data['复算'][name].items():
                if not (r/dest).resolve().is_relative_to(r) or not (ROOT/src).resolve().is_relative_to(ROOT):
                    raise ValueError('复算路径越界')
                verify(ROOT/src, digest)
                (r/dest).parent.mkdir(exist_ok=True, parents=True)
                shutil.copy2(ROOT/src, r/dest)
            if name == '理论':
                run(theory('04_同行评审/全项目Q02/理论/重算.py'), r, env=e)
            else:
                if shutil.disk_usage(tmp).free < 2 * 2**30:
                    raise ValueError('AIHT 复算需要至少 2 GiB 临时空间')
                arc = '运行资源.tar.zst'
                verify(STORE/arc, SNAPSHOTS[arc])
                run(['tar', '--zstd', '--no-same-owner', '-xf', str(STORE/arc), '--',
                     *data['AIHT外部输入']], r)
                (r/'03_在研论文/本地备份').symlink_to(r/'90_共享实验资源/环境依赖', target_is_directory=True)
                check_aiht(r, e)
            print(name, 'Q02 复算一致', flush=True)


def replay():
    # 仅复核历史输出。原脚本中的相对路径和校验值保持不动。
    with tempfile.TemporaryDirectory(prefix='research-') as tmp:
        r = Path(tmp) / 'Research'
        restore(r)
        e = dict(ENV,TMPDIR=tmp)
        for command in (['bash','04_同行评审/全项目Q01/核验/基线.sh'],
                        ['bash','04_同行评审/全项目Q02/核验/复跑.sh'],
                        ['python3','-IB','04_同行评审/全项目Q02/理论/重算.py']):
            run(command, r, env=e)
        check_aiht(r, e)
        print('全部历史离线复核通过。未采集新模型或 GPU 数据。')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='task',required=True)
    sub.add_parser('校验',help='检查当前复现材料的摘要').add_argument('subject',nargs='?')
    sub.add_parser('复算',help='使用现有代码和数据重算 Q02 表格，默认覆盖两组').add_argument(
        'group', nargs='?', choices=['理论', 'AIHT'])
    sub.add_parser('环境',help='用 Conda 检查模型环境，核对理论环境')
    sub.add_parser('还原',help='恢复旧路径和运行资源，不运行实验').add_argument('path',type=Path)
    sub.add_parser('回放',help='在临时目录运行旧版的离线复算，结束时移除临时目录')
    opts = ap.parse_args()
    if opts.task == '校验':
        check(opts.subject)
    elif opts.task == '复算':
        recalculate(opts.group)
    elif opts.task == '环境':
        run(theory('-c','import sys,numpy,scipy;print(sys.executable,sys.version.split()[0],numpy.__version__,scipy.__version__)'))
        run(model('-c','import sys,torch,transformers,numpy,diffusers;print(sys.executable,sys.version.split()[0],torch.__version__,transformers.__version__,numpy.__version__,diffusers.__version__, "CUDA",torch.cuda.is_available())'))
    elif opts.task == '还原':
        restore(opts.path.expanduser().absolute())
    else:
        replay()


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit('复现中止，未通过核验。' + str(exc))
