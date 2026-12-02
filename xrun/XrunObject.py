#!/usr/bin/env python3
# -*-coding:UTF-8-*-
import json
import os
import sys
import traceback
import datetime
import time
import math
import shutil
import shlex
import subprocess as sp
from compat import Fore, Style
from Logger   import Logger

class XrunObject(object):

    _current_time = None
    _log_name     = None
    _log_dir      = None
    _log_full_path = None
    _logger        = None
    server_type    = 'LOGIN_SERVER'

    log_build_enable = True

    def __init__(self,cmd_args=None):
        self.cmd_args = cmd_args
        if(hasattr(cmd_args,'log_dir')):
            if(cmd_args.log_dir):
                self.SetLog()
            else:
                self.GetLog()
        else:
            self.GetLog()

    def GreateTmpForder(self):
        self.CreateFolder(f'''{os.path.abspath(self.GetEnv('OUTPUT_DIR'))}/xrun_tmp/{XrunObject._current_time}''')
        self.CreateFolder(f'''{os.path.abspath(self.GetEnv('OUTPUT_DIR'))}/xrun_tmp/{XrunObject._current_time}/job_err_log_trace''')

    def GetTmpForder(self):
        return f'''{os.path.abspath(self.GetEnv('OUTPUT_DIR'))}/xrun_tmp/{XrunObject._current_time}'''

    def GetTmpJobTraceForder(self):
        return f'''{os.path.abspath(self.GetEnv('OUTPUT_DIR'))}/xrun_tmp/{XrunObject._current_time}/job_err_log_trace'''

    def GetLsfTracePaths(self,job_name):
        trace_dir = self.GetTmpJobTraceForder()
        return (f'{trace_dir}/{job_name}_out_trace.log',
                f'{trace_dir}/{job_name}_err_trace.log')

    def GetLog(self):
        if(XrunObject._logger == None):
            if(hasattr(self.cmd_args,'current_time')):
                if(self.cmd_args.current_time):
                    XrunObject._current_time = self.cmd_args.current_time
                else:
                    XrunObject._current_time = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            XrunObject._log_name = f'xrun_{XrunObject._current_time}.log'
            XrunObject._log_dir  = f'{self.GetTmpForder()}'
            XrunObject._log_full_path = f'{XrunObject._log_dir}/{XrunObject._log_name}'
            self.GreateTmpForder()
            XrunObject._logger = Logger(XrunObject._log_dir,XrunObject._log_name)
        self.current_time = XrunObject._current_time
        self.log_name     = XrunObject._log_name
        self.log_dir      = XrunObject._log_dir
        self.log_full_path = XrunObject._log_full_path
        self.log           = XrunObject._logger.logger

    def GetLoginfo(self):
        if(None in [XrunObject._current_time,XrunObject._log_name,XrunObject._log_dir,XrunObject._logger]):
            print(Fore.RED+'GetLoginfo Fail! GetLog has not been called!'+Style.RESET_ALL)
            exit(1)
        else:
            return XrunObject._current_time,XrunObject._log_name,XrunObject._log_dir,XrunObject._logger

    def SetLog(self):
        XrunObject._log_dir  = self.cmd_args.log_dir
        XrunObject._current_time = os.path.basename(XrunObject._log_dir)
        XrunObject._log_name = f'xrun_{XrunObject._current_time}.log'
        XrunObject._log_full_path = f'{XrunObject._log_dir}/{XrunObject._log_name}'
        XrunObject._logger = Logger(XrunObject._log_dir,XrunObject._log_name)
        self.current_time = XrunObject._current_time
        self.log_name     = XrunObject._log_name
        self.log_dir      = XrunObject._log_dir
        self.log_full_path = XrunObject._log_full_path
        self.log           = XrunObject._logger.logger

    def DelLog(self):
        cmd = f'rm -rf {self.log_full_path}'
        os.system(cmd)

    def GetPassJson(self,parser,args,keep_keys=None):
        args_dict = vars(args)
        # Whitelist filtering
        if keep_keys is not None:
            filtered_args = {k: v for k, v in args_dict.items() if k in keep_keys}
        else:
            filtered_args = {k: v for k, v in args_dict.items() if k not in ['help', 'h']}
        parser_meta = []
        for action in parser._actions:
            if (keep_keys and action.dest not in keep_keys) or not action.dest:
                continue
            meta = {
                "opt": action.option_strings,
                "dest": action.dest,
                "type": action.type.__name__ if action.type else None,
                "req": False,
                "def": action.default,
                "nargs": action.nargs
            }
            parser_meta.append(meta)
        pass_data = {"meta": parser_meta, "val": filtered_args}
        pass_json = json.dumps(
            pass_data,
            ensure_ascii=False,
            sort_keys=False,
            skipkeys=True
        )
        return pass_json

    def BeautifulPrint(self,verb,src_lists,depth=2):
        slash_num_lists = []
        trace_info = traceback.format_stack()[0-depth].split(',')
        file_name = trace_info[0].split('/')[-1]
        line_num = trace_info[1].strip()
        icon_flag = ''
        if(verb == 'info'):
            print_point = self.log.info
            info_size = 4
        elif(verb == 'error'):
            print_point = self.log.error
            info_size = 5
            icon_flag = '❌'
        elif(verb == 'debug'):
            print_point = self.log.debug
            info_size = 5
            icon_flag = ''
        elif(verb == 'warning'):
            info_size = 7
            icon_flag = '⚠️'
            print_point = self.log.warning
        for item in src_lists:
            slash_num_lists.append(len(item))
        src_list_max_slash = max(slash_num_lists)
        terminal_display_max_size = shutil.get_terminal_size().columns - 21 - len(file_name) - len(line_num) - info_size
        rslt_max_slash = terminal_display_max_size if (src_list_max_slash > terminal_display_max_size) else src_list_max_slash
        log_kwargs = {'stacklevel':depth} if(sys.version_info >= (3,8)) else {}
        print_point(icon_flag+'-'*rslt_max_slash+icon_flag,**log_kwargs)
        for item in src_lists:
            print_point(item,**log_kwargs)
        print_point(icon_flag+'-'*rslt_max_slash+icon_flag,**log_kwargs)

    def DelFile(self,file_url) :
        if os.path.exists(file_url) == True :
            cmd = 'rm -rf '+file_url
            self.BeautifulPrint('info',[cmd])
            os.system(cmd)

    def ServerCheck(self):
        res = os.getenv('ZEBU_SERVER') # for add tdef ZEBU
        if(res != None):
            XrunObject.server_type = 'ZEBU_SERVER'
        else:
            XrunObject.server_type = 'LOGIN_SERVER'

    def BaseCmdArgsCfg(self):
        if((self.cmd_args.wave_en or self.cmd_args.wave_force) and
           'WAVE' not in self.cmd_args.tdef_lists):
            self.cmd_args.tdef_lists.append('WAVE')
        if(XrunObject.server_type == 'ZEBU_SERVER'):
            self.log.info('Zebu Server Selected')
            if('ZEBU' not in self.cmd_args.tdef_lists):
                self.cmd_args.tdef_lists.append('ZEBU')
            self.cmd_args.max_parallel = 1 if(self.cmd_args.zebu_sim) else 10
            self.BeautifulPrint('debug',[f'ServerType[{XrunObject.server_type}] : Mux Parallel Degree Is {self.cmd_args.max_parallel}','Disable -p Args'])
        else:
            self.log.info('Login Server Selected')
            if(self.cmd_args.max_parallel > 1000):
                self.BeautifulPrint('error',['-p must be less than 1000'])
                self.DelFile(self.log_full_path)
                exit(1)
            else:
                self.BeautifulPrint('debug',[f'ServerType[{XrunObject.server_type}] : Mux Parallel Degree Is {self.cmd_args.max_parallel}'])
            self.BeautifulPrint('debug',[f'ServerType:{XrunObject.server_type}',f'Zebu Flow Enable:{self.cmd_args.zebu_sim}'])

    def GetEnv(self,env_val):
        res = os.getenv(env_val)
        if(res != None):
            res = os.path.abspath(res)
        else:
            self.BeautifulPrint('error',[f'Environment {env_val} Var is None'],3)
            self.DelFile(self.log_full_path)
            return False
        return res

    def CreateFolder(self,folder_dir):
        os.makedirs(folder_dir,exist_ok=True)
        time_out = 200
        while(time_out):
            if(os.path.exists(folder_dir) == False):
                time.sleep(1)
                time_out = time_out - 1
            else:
                break

    def GetFileContents(self,file_dir):
        if(os.path.exists(file_dir)):
            if(os.path.isfile(file_dir)):
                with open(file_dir,'r') as fpt:
                    content_lists = fpt.readlines()
                    contend_indx_lists = list(range(len(content_lists)))
                return content_lists,contend_indx_lists
            else:
                self.BeautifulPrint('error',[f'{file_dir} is a draction not a file'],3)
                return False,False
        else:
            self.BeautifulPrint('error',[f'{file_dir} dose not exists'],3)
            return False,False

    def DisplayDict(self,dicts):
        for dict_atom in dicts :
            print(f'{dict_atom}')
            print(dicts[dict_atom])

    def CreateJson(self,src_dict,file_dir=None,file_name=None):
        file_dir = '.' if(file_dir == None) else file_dir
        file_name = 'test_tdl.json' if(file_name == None) else file_name
        out_file_path = f'{os.path.abspath(file_dir)}/{file_name}'
        with open(out_file_path,'w') as fpt:
            json.dump(src_dict,fpt,indent=2,ensure_ascii=False)

    def GetJson(self,file_dir=None,file_name=None):
        file_dir = '.' if(file_dir == None) else file_dir
        file_name = 'test_tdl.json' if(file_name == None) else file_name
        out_file_path = f'{os.path.abspath(file_dir)}/{file_name}'
        with open(out_file_path,'r') as fpt:
            rslt_dict = json.load(fpt)
        return rslt_dict

    def LsfCfg(self,interactive,job_name,job_work_dir=None,lsf_force=False):
        if(XrunObject.server_type == 'LOGIN_SERVER' or lsf_force == True or (XrunObject.server_type == 'ZEBU_SERVER' and self.cmd_args.zebu_sim == False)):
            base_cmd_str = 'bsub -Is -R' if(interactive == True) else 'bsub -R'
            stdout_trace,stderr_trace = self.GetLsfTracePaths(job_name)
            trace_log    = '' if(interactive == True) else f' -o {stdout_trace} -e {stderr_trace} '
            mem_size     = '5000' if(self.cmd_args.lsf_mem_size == None) else self.cmd_args.lsf_mem_size
            mem_size_str = f' "rusage[mem={mem_size}]"'
            queue_str    = '' if(self.cmd_args.lsf_queue == None) else f' -q {self.cmd_args.lsf_queue}'
            job_host_str = '' if(self.cmd_args.lsf_job_host == None) else f' -m {self.cmd_args.lsf_job_host}'
            job_work_dir = f' -cwd {job_work_dir}' if(job_work_dir != None) else ''
            cmd_lists    = f'{base_cmd_str} {mem_size_str} {queue_str} {job_host_str} {trace_log}-J {job_name} {job_work_dir}'.split()
            return ' '.join(cmd_lists)
        elif(XrunObject.server_type == 'ZEBU_SERVER' and self.cmd_args.zebu_sim):
            return ''

    def MathProc(self,dividend,divisor):
        return math.floor(dividend/divisor * 100)

    def AlignedStr(self,string,str_len):
        if(len(string) <= str_len):
            return string.ljust(str_len)
        else:
            return string[0:str_len-3] + '...'

    def VersionRecorder(self,rtl_dir,ver_dir):
        res = {}
        if(os.path.exists(rtl_dir) == False):
            self.log.error('RTL_PATH env variable not exists')
            self.DelLog()
            exit(1)
        if(os.path.exists(ver_dir) == False):
            self.log.error('IP_VERIFY_DIR env variable not exists')
            self.DelLog()
            exit(1)
        git_cmd = 'git log -1'
        for version_name,source_dir in [('rtl',rtl_dir),('ver',ver_dir)]:
            cmd = f'cd {source_dir} && {git_cmd}'
            result = sp.run(cmd,shell=True,capture_output=True,text=True)
            stdout_out = result.stdout.split()
            if(len(stdout_out) < 2):
                self.log.warning(f'{source_dir} is not a Git worktree; record {version_name} version as snapshot-no-git')
                res.update({version_name:'snapshot-no-git'})
            else:
                res.update({version_name:stdout_out[1]})
        return res

    def RunScript(self,file_lists=None,cmd=None):
        if(file_lists != None):
            for file_item in file_lists:
                with open(f'{self.GetEnv("SCRIPT_PATH")}/{file_item}','r') as fpt:
                    script_lists = fpt.readlines()
                    for indx in range(len(script_lists)):
                        if(os.system(script_lists[indx])):
                            self.BeautifulPrint('error',['Preceding xrun script error : '+f'{self.GetEnv("SCRIPT_PATH")}/{file_item}',f'Line({indx}) : {script_lists[indx]}'])
                            self.DelFile(self.log_full_path)
                            exit(1)
                        else:
                            self.BeautifulPrint('info',['Preceding xrun script : '+f'{self.GetEnv("SCRIPT_PATH")}/{file_item}',f'Line({indx}) : {script_lists[indx]}'])
        if(cmd != None):
            if(os.system(cmd)):
                self.BeautifulPrint('error',['Preceding xrun script error : ',f'{cmd}'])
                self.DelFile(self.log_full_path)
                exit(1)

    def RunFunction(self,target):
        res = target()
        if(res == False):
            #self.DelFile(self.log_full_path)
            exit(1)
        return res
