#!/usr/bin/env python3
import os, shutil, subprocess as sp, glob, argparse, tempfile
import difflib, atexit, json

def load_compiler_path(cfg_file='config.json'):
    """
    Read the path from the configuration file 
    and automatically convert it to an absolute path.
    """
    # Check if the configuration file exists
    if not os.path.isfile(cfg_file):
        print(f"\033[31m[Error] Config file '{cfg_file}' not found!\033[0m")
        exit(1) # No conf, exit immediately

    # Read config.json
    try:
        with open(cfg_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except json.JSONDecodeError:
        print(f"\033[31m[Error] '{cfg_file}' is not a valid JSON file!\033[0m")
        exit(1)

    # Get path string
    raw_path = config.get("compiler_path", "")
    if not raw_path:
        print(f"\033[31m[Error] Key 'compiler_path' missing in '{cfg_file}'!\033[0m")
        exit(1)

    # Automatically handle relative/absolute paths
    # os.path.expanduser handles cases like "~/"
    # os.path.abspath converts relative paths to absolute paths
    final_path = os.path.abspath(os.path.expanduser(raw_path))

    # Finally, check whether this file actually exists to prevent any potential problems.
    if not os.path.isfile(final_path):
        print(f"\033[31m[Error] Compiler not found at: {final_path}\033[0m")
        print("Please check 'compiler_path' in config.json")
        exit(1)

    return final_path

COMPILER = load_compiler_path() # Load path using a function
JAR      = 'mars4_5.jar'
HEADER   = 'header.c'           # Auto preloading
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
    Compare two files. 
    If they are the same, return (True, ""). 
    If they are different, return (False, diff_text)
    """
    def get_lines(path):
        # Use errors='replace' to prevent output crash the grading machine
        # due to garbled characters
        try:
            with open(path, 'r', encoding='utf-8', errors='replace') as f:
                # Remove trailing spaces and split by lines
                lines = [l.rstrip() for l in f.read().splitlines()]
            # Remove the trailing blank lines from the file
            while lines and not lines[-1]:
                lines.pop()
            return lines
        except Exception:
            return ["<Error reading file>"]

    stu_lines = get_lines(student_path)
    ans_lines = get_lines(ans_path)

    # Identical, approve it.
    if stu_lines == ans_lines:
        return True, ""

    # Not match, generate Diff.
    # context=3 means displaying 3 lines of context above and below the different lines, 
    # making it easier to locate them.
    diff_gen = difflib.unified_diff(
        stu_lines, 
        ans_lines, 
        fromfile='Your Output (Mine)', 
        tofile='Standard Answer (Ref)',
        lineterm=''
    )
    
    # Convert the generator to a string and add an indentation 
    # at the beginning of each line to make it look neater.
    diff_text = '\n'.join(diff_gen)
    return False, diff_text

def gcc_run(c_path, in_path, ans_path):
    """Compile and run the C program, output to ans_path"""
    bin_path = os.path.join(WORKDIR, 'a.out')
    cc = sp.run([GCC, '-O2', '-std=c11', c_path, '-o', bin_path], capture_output=True)
    if cc.returncode:
        raise RuntimeError('GCC error:\n' + cc.stderr.decode())
    with open(in_path, 'rb') as fin, open(ans_path, 'wb') as fout:
        sp.run([bin_path], stdin=fin, stdout=fout, check=True)

def mars_run(mips_path, in_path, out_path):
    """MARS Headless Mode"""
    with open(in_path, "rb") as f_in, open(out_path, "wb") as f_out:
        sp.run(
            [
                'java', '-jar', JAR,
                'nc', mips_path,
                'me', '500000'
            ],
            check=True,
            stdin=f_in,    # Redirect input.txt to the input port
            stdout=f_out,  # Redirect output.txt to the output port
            stderr=sp.PIPE # Capture error messages separately
        )

def parse_and_clean_stats():
    """Parse InstructionStatistics.txt and delete it"""
    stats_file = 'InstructionStatistics.txt'
    
    info = "N/A"
    
    if os.path.exists(stats_file):
        try:
            with open(stats_file, 'r', encoding='utf-8', errors='ignore') as f:
                # Predefine the types of instructions to accumulate
                inst_keys = ['DIV', 'MULT', 'JUMP/BRANCH', 'MEM', 'OTHER']
                total_inst = 0
                cycles = 0
                
                for line in f:
                    # Line format: "MEM     : 17"
                    if ':' in line:
                        key, val = line.split(':', 1)
                        key = key.strip()
                        val = float(val.strip()) # may floating point
                        
                        if key in inst_keys:
                            total_inst += int(val)
                        if key == 'FinalCycle':
                            cycles = val
                
                # Generate statistical string
                info = f"{total_inst} insts, {cycles} cycles"
                
        except Exception:
            pass
        finally:
            # Delete it immediately after reading 
            # to prevent environmental contamination.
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

    # Generate standard answer ans.txt
    ans_path = os.path.join(tmpdir, 'ans.txt')
    if HEADER and os.path.isfile(HEADER):
        merged = read_text(HEADER) + b'\n' + read_text(c_path)
        merged_c = os.path.join(tmpdir, 'merged.c')
        write_text(merged_c, merged)
        gcc_run(merged_c, in_path, ans_path)
    else:
        gcc_run(c_path, in_path, ans_path)

    # Use the compiler to generate mips.txt
    testfile = os.path.join(tmpdir, 'testfile.txt')
    shutil.copy(c_path, testfile)
    
    # Prepare a file to receive the compiler's error output (stderr)
    compiler_log = os.path.join(tmpdir, 'compiler_log.txt')
    
    with open(compiler_log, 'w') as f_err:
        try:
            sp.run(
                [COMPILER], 
                cwd=tmpdir, 
                check=True,         # If the return value is not 0, throw a CalledProcessError.
                stdin=sp.DEVNULL,   # Redirect input to null to prevent trying to read from the keyboard.
                stdout=sp.DEVNULL,  # Redirect standard output to null to prevent printing massive info.
                stderr=f_err,       # Redirect error output to a file for easier troubleshooting.
                timeout=60          # 60-second timeout to prevent the evaluation machine stuck.
            )
        except sp.TimeoutExpired:
            # If it times out, throw a more intuitive error,
            # which will be caught and printed by the outer main.
            raise RuntimeError(f"Compiler timed out (60s). Check {compiler_log} for details.")
        except sp.CalledProcessError:
            # If the compilation fails (return code != 0), throw an error
            raise RuntimeError(f"Compiler failed. Check {compiler_log} for details.")

    # MARS Running
    out_path = os.path.join(tmpdir, 'out.txt')
    mips_path = os.path.join(tmpdir, 'mips.txt')
    mars_run(mips_path, in_path, out_path)
    # MARS just finished running
    # immediately retrieving statistical information
    instr_cnt = parse_and_clean_stats()

    # Comparison and Output
    is_passed, diff_msg = check_diff(out_path, ans_path)
    
    if is_passed:
        # Add fancy color
        print(f'{name}: \033[32mAccept\033[0m (Instructions: {instr_cnt})')
    else:
        # Print detailed diff on failure
        print(f'{name}: Wrong Answer')
        print("-" * 40)
        print(diff_msg)
        print("-" * 40)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('prob', nargs='*', help='Question number list; leave blank for all')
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