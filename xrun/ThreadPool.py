#!/usr/bin/env python3
# -*-coding:UTF-8-*-
from concurrent.futures import ThreadPoolExecutor,as_completed
from XrunObject       import XrunObject
from compat           import tqdm
import traceback
import queue
import threading
import re
import os
import time
import sys
import signal
import subprocess
import csv

class ThreadPool(XrunObject):

    def __init__(self,max_threads,cmd_args=None):
        XrunObject.__init__(self,cmd_args)
        self.set_max_threads(max_threads)
        signal.signal(signal.SIGINT,self.handle_sigint)
        self.job_queue     = queue.Queue()
        self.lock          = threading.Lock()
        self.max_threads   = max_threads
        self.running       = False
        self.stop_event    = threading.Event()
        self.threads       = []
        self.lsf_job_id    = []
        self.lsf_job_names = {}
        self.success       = 1
        self.lsf_job_num   = 0
        self.finish_job_num = 0
        self.total_job_num  = 0
        self.active_process = None
        self.interrupting    = False

    def set_max_threads(self,max_threads):
        self.executor = ThreadPoolExecutor(max_workers=max_threads)

    def TraceBackInfo(self,func=None,args=None,kwargs=None,tb=None):
        err_info = []
        if(func):
            err_info.append(f'''Thread Exception At Function [{getattr(func, '__name__',str(func))}]''')
            err_info.append(f'''Args : {args}''')
            err_info.append(f'''Args : {kwargs}''')
        if(tb):
            traceback_info = tb.splitlines()
        else:
            traceback_info = traceback.format_exc().splitlines()
        err_info = err_info + traceback_info
        self.BeautifulPrint('error',err_info,1)

    def run_command_popen(self,cmd):
        ANSI_ESCAPE = re.compile(rb'\x1b\[[0-9;]*m')
        with open(self.log_full_path,"a",encoding="utf-8") as fpt:
            pc = subprocess.Popen(
                cmd,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=0,
                start_new_session=(os.name == 'posix')
            )
            self.active_process = pc
            try:
                while True:
                    chunk = pc.stdout.read(4096)
                    if not chunk:
                        break
                    sys.stdout.buffer.write(chunk)
                    sys.stdout.buffer.flush()
                    clean_chunk = ANSI_ESCAPE.sub(b'',chunk)         #replace ^[[33m color info
                    clean_chunk = clean_chunk.replace(b'\r',b'')     #replace
                    clean_str = clean_chunk.decode("utf-8",errors="replace")
                    fpt.write(clean_str)
                    fpt.flush()
                returncode = pc.wait()
            finally:
                self.active_process = None
        return returncode == 0

    def run_command(self,cmd,check=True,timeout=300):
        try:
            result = subprocess.run(cmd,shell=True,capture_output=True,text=True,check=check,timeout=timeout)
            return result.stdout,result.stderr
        except (KeyboardInterrupt,subprocess.CalledProcessError):
            raise

    def WrapFunc(self,func,*args,**kwargs):
        try:
            return func(*args,**kwargs)
        except Exception as e:
            #On Working print error info for debug
            e.thread_func = func
            e.thread_args = args
            e.thread_kwargs = kwargs
            e.thread_traceback = traceback.format_exc()
            #Only by raising an exception can the main thread's future.result() catch it
            raise

    def Submit(self,func,*args,**kwargs):
        t = self.executor.submit(self.WrapFunc,func,*args,**kwargs)
        self.threads.append(t)
        self.total_job_num += 1

    def SetTotalJobNum(self,cmd_lists):
        self.total_job_num = len(cmd_lists)
        self.finish_job_num = 0

    def Monitor(self,scan_time):
        self.log.error('Monitor Function Must be Reload')
        exit(1)

    def Map(self,func,args):
        for arg in args:
            self.Submit(func,arg)

    def LsfJobEnd(self):
        with self.lock:
            return 1 if(self.total_job_num == self.finish_job_num) else 0

    def LsfSafeDelJobId(self,job_id_index_lists):
        if(len(job_id_index_lists)):
            with self.lock:
                for indx in range(len(job_id_index_lists)-1,-1,-1):
                    del self.lsf_job_id[job_id_index_lists[indx]]
                self.finish_job_num = self.finish_job_num + len(job_id_index_lists)

    def JenkinsInfo(self,cmd,job_id):
        pattern = r'(-J)\s+(\w*:\w*)'
        match_str = re.findall(pattern,cmd)
        if(match_str):
            (prefix,job_name) = match_str[0]
            [db,case_name] = job_name.split(':')
            with open(f'''{self.GetTmpForder()}/lsf_info.csv''','a',encoding='utf-8',newline='') as fpt:
                writer = csv.writer(fpt)
                writer.writerow([db,case_name,job_id])
            return job_name
        return None

    def LsfRun(self,scan_time):
        while(not self.job_queue.empty() and self.running):
            with(self.lock):
                current_concurrent = len(self.lsf_job_id)
            if(current_concurrent < self.cmd_args.max_parallel):
                try:
                    cmd = self.job_queue.get_nowait()
                    stdout,stderr = self.run_command(cmd)
                    job_id = stdout.strip().split()[1][1:-1]
                    job_name = self.JenkinsInfo(cmd,job_id)
                    with self.lock:
                        if(job_name):
                            self.lsf_job_names[job_id] = job_name
                        self.lsf_job_id.append(job_id)
                except queue.Empty:
                    break
                except KeyboardInterrupt:
                    break
                except subprocess.CalledProcessError as e:
                    err = e.stderr.strip() or e.stdout.strip()
                    self.TraceBackInfo()
                    self.log.error(f"❌ Job submit fail: {err} ❌")
                    return False
                except Exception as e:
                    self.TraceBackInfo()
                    self.log.error(f"❌ Job submit fail: {str(e)} ❌")
                    return False
            else:
                time.sleep(scan_time)

    def LsfWork(self,args,scan_time=2):
        try:
            for cmd in args:
                self.job_queue.put(cmd)
            for indx in range(0,len(args)):
                if(not self.running):
                    break
                self.LsfRun(scan_time)
            self.BeautifulPrint('info',[f'⏰ ALL LSF JOB Has Been Submitted,Please Wait Finish ⏰ '])
        except Exception as e:
            #self.log.error(f"⚠️  Thread submit fail: {str(e)} ⚠️ ")
            self.TraceBackInfo()
            time.sleep(0.5)

    def LsfMap(self,args,scan_time=2):
        self.running = True
        self.SetTotalJobNum(args)
        submit_thread = threading.Thread(target=self.LsfWork,args=[args],daemon=True)
        monitor_thread = threading.Thread(target=self.Monitor,args=(scan_time,),daemon=True)
        submit_thread.start()
        monitor_thread.start()
        submit_thread.join()
        monitor_thread.join()

    def GetJobID(self):
        for future in as_completed(self.threads):
            if(self.stop_event.is_set()):
                break
            output,error = future.result()
            self.lsf_job_id.append(output.strip().split()[1][1:-1])
        self.executor.shutdown()

    def GetCwd(self,lsf_job_id):
        stdout,stderr = self.run_command(f'bjobs -l {lsf_job_id}')
        line_str = re.sub(r' {2,}|\n+', '',stdout)
        match = re.search(r'Specified CWD <(.*?)>',line_str)
        return (match.group(1))

    def GetJobName(self,lsf_job_id,retry_count=3,retry_interval=0.2):
        cached_name = self.lsf_job_names.get(lsf_job_id)
        if(cached_name):
            return cached_name
        for retry_indx in range(retry_count):
            stdout,stderr = self.run_command(f'bjobs -l {lsf_job_id}',check=False)
            line_str = re.sub(r' {2,}|\n+', '',stdout)
            match = re.search(r'Job Name <(.*?)>',line_str)
            if(match):
                job_name = match.group(1)
                self.lsf_job_names[lsf_job_id] = job_name
                return job_name
            if(retry_indx + 1 < retry_count):
                time.sleep(retry_interval)
        return None

    def GetJobStatus(self,job_id):
        stdout,stderr = self.run_command(f'bjobs -d {job_id}')
        return stdout.split('\n')[1].split()[2]

    def LsfJoin(self,scan_time=1):
        thj = threading.Thread(target=self.GetJobID)
        thj.setDaemon(True)
        thj.start()
        mon = threading.Thread(target=self.Monitor,args=(scan_time,))
        mon.setDaemon(True)
        mon.start()
        mon.join()
        self.executor = ThreadPoolExecutor(max_workers=self.max_threads)  #reset executor
        return self.success

    def LsfJobKill(self):
        self.running = False
        if(self.lsf_job_id):
            cmd = f'bkill {" ".join(self.lsf_job_id)}'
            self.run_command(cmd,False,10)
            self.BeautifulPrint('debug',[f'Kill request sent for LSF jobs: {" ".join(self.lsf_job_id)}'])
        else:
            self.BeautifulPrint('debug',[f'No tracked batch LSF job needs bkill'])

    def TJoin(self,show_percentage=0,desc='',unit=''):
        err_occur = False
        if not(self.threads):
            return
        progress_bar = tqdm(total=len(self.threads),desc=desc or 'Processing',unit=unit) if(show_percentage) else None
        try:
            for future in as_completed(self.threads):
                if(self.stop_event.is_set()):
                    break
                try:
                    #Attention : Re raise an Exception here
                    future.result()
                except Exception as e:
                    err_occur = True
                    func = getattr(e,"thread_func",None)
                    args = getattr(e,"thread_args",None)
                    kwargs = getattr(e,"thread_kwargs",None)
                    tb = getattr(e,"thread_traceback",traceback.format_exc())
                    with self.lock:
                        self.TraceBackInfo(func,args,kwargs,tb)
                if(progress_bar):
                    progress_bar.update(1)
        finally:
            if(progress_bar):
                progress_bar.close()
            self.ThreadKill()
            self.threads = []
            self.stop_event = threading.Event()
            #Rebuild executor for calling again
            self.executor = ThreadPoolExecutor(max_workers=self.max_threads)
            if(err_occur):
                exit(1)

    def ThreadKill(self,wait=True):
        if(self.stop_event.is_set()):
            #Cancel jon that has not raised
            canceled = 0
            for future in self.threads:
                if not(future.done()):
                    if future.cancel():
                        canceled += 1
            if canceled > 0:
                self.log.debug(f"Has Cancel {canceled} Tasks")
        try:
            self.executor.shutdown(wait=wait,cancel_futures=(not wait))
        except TypeError:
            self.executor.shutdown(wait=wait)

    def TerminateActiveProcess(self):
        pc = self.active_process
        if(pc == None or pc.poll() != None):
            return
        try:
            if(os.name == 'posix'):
                process_group = os.getpgid(pc.pid)
                os.killpg(process_group,signal.SIGINT)
            else:
                pc.send_signal(signal.SIGTERM)
            try:
                pc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                if(os.name == 'posix'):
                    os.killpg(process_group,signal.SIGTERM)
                else:
                    pc.terminate()
                try:
                    pc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    if(os.name == 'posix'):
                        os.killpg(process_group,signal.SIGKILL)
                    else:
                        pc.kill()
        except ProcessLookupError:
            pass

    def handle_sigint(self,signum,frame):
        if(self.interrupting):
            os._exit(130)
        self.interrupting = True
        self.BeautifulPrint('error',[f'🛑 Terminal Interrupt Occur And Kill ALL Job Or Tasks! Please Hold On.... 🛑'])
        self.stop_event.set()
        self.TerminateActiveProcess()
        self.LsfJobKill()
        self.ThreadKill(wait=False)
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(130)

if __name__ == '__main__':

    def test(delay):
        try:
            time.sleep(delay)
            print(f'delay = {delay}')
            return delay
        except:
            print(f'cancel {delay}')

    tp = ThreadPool(None,10)
    tp.Map(test,[1,4,2,5,10,6,7,3])
    tp.Join()
