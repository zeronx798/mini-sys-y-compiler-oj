#!/usr/bin/env python3
import os, shutil, subprocess as sp, glob, argparse, tempfile
import difflib, atexit, json

def load_compiler_path(cfg_file='config.json'):
    """从配置文件读取路径，并自动转换为绝对路径"""
    # 1. 检查配置文件是否存在
    if not os.path.isfile(cfg_file):
        print(f"\033[31m[Error] Config file '{cfg_file}' not found!\033[0m")
        exit(1) # 没配置还跑啥，直接退出

    # 2. 读取 JSON
    try:
        with open(cfg_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except json.JSONDecodeError:
        print(f"\033[31m[Error] '{cfg_file}' is not a valid JSON file!\033[0m")
        exit(1)

    # 3. 获取路径字符串
    raw_path = config.get("compiler_path", "")
    if not raw_path:
        print(f"\033[31m[Error] Key 'compiler_path' missing in '{cfg_file}'!\033[0m")
        exit(1)

    # 4. 自动处理相对/绝对路径
    # os.path.expanduser 处理 "~/" 这种情况
    # os.path.abspath 处理相对路径转绝对路径
    final_path = os.path.abspath(os.path.expanduser(raw_path))

    # 5. 最后检查一下这个文件到底存不存在，防患于未然
    if not os.path.isfile(final_path):
        print(f"\033[31m[Error] Compiler not found at: {final_path}\033[0m")
        print("Please check 'compiler_path' in config.json")
        exit(1)

    return final_path

# 使用函数加载路径，替换掉原来那行写死的代码
COMPILER = load_compiler_path() 
JAR      = 'mars4_5.jar'
HEADER   = 'header.c'           # 自动前置
INFILE   = 'src/'
STDIN    = 'in/'
GCC      = 'gcc'
WORKDIR  = tempfile.mkdtemp(prefix='mars_judge_')
atexit.register(shutil.rmtree, WORKDIR)

def read_text(p):
    with open(p, 'rb') as f:
        return f.read()

def write_text(p, data):
    with open(p, 'wb') as f:
        f.write(data)

def check_diff(student_path, ans_path):
    """
    比对两个文件，如果一致返回 (True, "")
    如果不一致，返回 (False, diff_text)
    """
    def get_lines(path):
        # 使用 errors='replace' 防止学生输出乱码导致评测机崩溃
        try:
            with open(path, 'r', encoding='utf-8', errors='replace') as f:
                # 模拟之前的逻辑：去除行末空格，按行分割
                lines = [l.rstrip() for l in f.read().splitlines()]
            # 去除文件末尾的空行
            while lines and not lines[-1]:
                lines.pop()
            return lines
        except Exception:
            return ["<Error reading file>"]

    stu_lines = get_lines(student_path)
    ans_lines = get_lines(ans_path)

    # 1. 如果完全一样，直接通过
    if stu_lines == ans_lines:
        return True, ""

    # 2. 如果不一样，生成 Diff
    # context=3 表示显示差异行上下的3行上下文，方便定位
    diff_gen = difflib.unified_diff(
        stu_lines, 
        ans_lines, 
        fromfile='Your Output (Mine)', 
        tofile='Standard Answer (Ref)',
        lineterm=''
    )
    
    # 将生成器转为字符串，每行前面加个缩进看起来更整洁
    diff_text = '\n'.join(diff_gen)
    return False, diff_text

def gcc_run(c_path, in_path, ans_path):
    """编译并运行c程序，输出到ans_path"""
    bin_path = os.path.join(WORKDIR, 'a.out')
    cc = sp.run([GCC, '-O2', '-std=c11', c_path, '-o', bin_path], capture_output=True)
    if cc.returncode:
        raise RuntimeError('GCC error:\n' + cc.stderr.decode())
    with open(in_path, 'rb') as fin, open(ans_path, 'wb') as fout:
        sp.run([bin_path], stdin=fin, stdout=fout, check=True)

def mars_run(mips_path, in_path, out_path):
    """MARS无头模式"""
    with open(in_path, "rb") as f_in, open(out_path, "wb") as f_out:
        sp.run(
            [
                'java', '-jar', JAR,
                'nc', mips_path,
                'me', '500000'
            ],
            check=True,
            stdin=f_in,   # 把 input.txt 接到输入口
            stdout=f_out, # 把 output.txt 接到输出口
            stderr=sp.PIPE # 错误信息单独捕获
        )

def parse_and_clean_stats():
    """解析 InstructionStatistics.txt 并删除"""
    stats_file = 'InstructionStatistics.txt'
    
    info = "N/A"
    
    if os.path.exists(stats_file):
        try:
            with open(stats_file, 'r', encoding='utf-8', errors='ignore') as f:
                # 预定义我们要累加的指令类型
                inst_keys = ['DIV', 'MULT', 'JUMP/BRANCH', 'MEM', 'OTHER']
                total_inst = 0
                cycles = 0
                
                for line in f:
                    # 每一行长这样: "MEM     : 17"
                    if ':' in line:
                        key, val = line.split(':', 1)
                        key = key.strip()
                        val = float(val.strip()) # 可能是浮点数 (59.5)
                        
                        if key in inst_keys:
                            total_inst += int(val)
                        if key == 'FinalCycle':
                            cycles = val
                
                # 生成漂亮的统计字符串
                info = f"{total_inst} insts, {cycles} cycles"
                
        except Exception:
            pass
        finally:
            # 读完立刻删掉，防止污染环境
            if os.path.exists(stats_file):
                os.remove(stats_file)
            
    return info

def judge_one(name):
    print(f'--- {name} ---')
    c_path   = f'{INFILE}{name}.c'
    in_path  = f'{STDIN}{name}.txt'
    for f in (c_path, in_path):
        if not os.path.isfile(f):
            print(f'Missing {f}, skip')
            return

    tmpdir = os.path.join(WORKDIR, name)
    os.makedirs(tmpdir, exist_ok=True)

    # 1. 生成标准答案ans.txt
    ans_path = os.path.join(tmpdir, 'ans.txt')
    if HEADER and os.path.isfile(HEADER):
        merged = read_text(HEADER) + b'\n' + read_text(c_path)
        merged_c = os.path.join(tmpdir, 'merged.c')
        write_text(merged_c, merged)
        gcc_run(merged_c, in_path, ans_path)
    else:
        gcc_run(c_path, in_path, ans_path)

    # 2. 调用学生编译器生成mips.txt
    testfile = os.path.join(tmpdir, 'testfile.txt')
    shutil.copy(c_path, testfile)
    
    # 准备一个文件来接收编译器的错误输出（stderr）
    compiler_log = os.path.join(tmpdir, 'compiler_log.txt')
    
    with open(compiler_log, 'w') as f_err:
        try:
            sp.run(
                [COMPILER], 
                cwd=tmpdir, 
                check=True,         # 如果返回值不为0，抛出 CalledProcessError
                stdin=sp.DEVNULL,   # 【关键】输入定向到空，防止学生代码试图读键盘卡死
                stdout=sp.DEVNULL,  # 【关键】标准输出定向到空，防止学生打印海量调试信息
                stderr=f_err,       # 【关键】错误输出重定向到文件，方便查错
                timeout=60          # 【关键】60秒超时，防止评测机被死循环卡死
            )
        except sp.TimeoutExpired:
            # 如果超时，抛出一个更直观的错误，会被外层 main 捕获打印
            raise RuntimeError(f"Compiler timed out (60s). Check {compiler_log} for details.")
        except sp.CalledProcessError:
            # 如果编译失败（return code != 0），抛出错误
            raise RuntimeError(f"Compiler failed. Check {compiler_log} for details.")

    # 3. MARS运行
    out_path = os.path.join(tmpdir, 'out.txt')
    mips_path = os.path.join(tmpdir, 'mips.txt')
    mars_run(mips_path, in_path, out_path)
    # 【新增】MARS 刚跑完，马上抓取统计信息
    instr_cnt = parse_and_clean_stats()

    # 4. 比对与输出
    is_passed, diff_msg = check_diff(out_path, ans_path)
    
    if is_passed:
        # 甚至可以加个颜色 \033[32mAccept\033[0m
        print(f'{name}: \033[32mAccept\033[0m (Instructions: {instr_cnt})')
    else:
        # 失败时打印详细 Diff
        print(f'{name}: Wrong Answer')
        print("-" * 40)
        print(diff_msg)
        print("-" * 40)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('prob', nargs='*', help='题号列表，空则全部')
    args = ap.parse_args()

    if args.prob:
        names = args.prob
    else:
        names = [os.path.basename(f)[:-2] for f in glob.glob(f'{INFILE}*.c')]

    for n in sorted(names):
        try:
            judge_one(n)
        except Exception as e:
            print('Error:', e)

if __name__ == '__main__':
    main()