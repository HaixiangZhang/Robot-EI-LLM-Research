"""只读诊断。用配置了 Torch 的 Python 运行，有可见 CUDA 设备时执行浮点乘法校验。"""
import ctypes as c
from pathlib import Path
import os,platform,sys,shutil,subprocess,re
print('kernel',platform.release(),'python',sys.executable,'cpu',len(os.sched_getaffinity(0)))
print('free disk GiB',shutil.disk_usage('.').free//2**30)
def fields(path,pattern):
    p=Path(path)
    if p.is_file():
        print(*[r.strip() for r in p.read_text().splitlines() if re.match(pattern,r)],sep='\n')
fields('/proc/meminfo','Mem(Total|Available):')
fields('/proc/driver/nvidia/version','NVRM version:')
for f in Path('/proc/driver/nvidia/gpus').glob('*/information'):
    fields(f,'Model:|Device Minor:|GPU Excluded:|Bus Location:')
print('modules',[x.name for x in Path('/sys/module').glob('nvidia*')])
for k in ('CUDA_VISIBLE_DEVICES','NVIDIA_VISIBLE_DEVICES'):
    v=os.getenv(k)
    print(k, ('set' if v and re.search('GPU|MIG',v) else repr(v)))
for f in ['/dev/nvidia0','/dev/nvidiactl','/dev/nvidia-uvm','/dev/dri']:
    print(f,os.path.exists(f),'read/write',os.access(f,os.R_OK|os.W_OK))
for lib in ('libcuda.so.1','libnvidia-ml.so.1'):
    print((Path('/usr/lib/x86_64-linux-gnu')/lib).resolve())
if shutil.which('nvidia-smi'):
    try:
        r=subprocess.run(['nvidia-smi','--query-gpu=name,driver_version,memory.total,memory.free,utilization.gpu','--format=csv'],capture_output=True,text=True,timeout=12)
        print('smi',r.returncode,(r.stdout+r.stderr).strip())
    except subprocess.TimeoutExpired:print('smi timeout')
try:
    drv=c.CDLL('libcuda.so.1')
    code=drv.cuInit(0)
    name=c.c_char_p()
    drv.cuGetErrorName(code,c.byref(name))
    print('cuInit',code,name.value)
except OSError as e: print(e)
import torch
print('Torch',torch.__version__,'CUDA',torch.version.cuda,torch.cuda.is_available(),'count',torch.cuda.device_count())
if not torch.cuda.is_available():
    print('SKIP CUDA 设备不可见')
    sys.exit(2)
print('CUDA memory free,total',torch.cuda.mem_get_info())
a=torch.ones(128,128,device='cuda')
b=a@a
torch.cuda.synchronize()
assert (b==128).all().item()
print('CUDA check passed',torch.cuda.get_device_name())
