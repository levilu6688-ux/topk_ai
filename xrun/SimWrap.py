#!/usr/bin/env python3
# -*-coding:UTF-8-*-
import argparse
import json
import time
import traceback
from ThreadPool import ThreadPool

class SimWrap(ThreadPool) :

    'Vcs Mult compile'

    def __init__(self,src_tdls,version_info,cmd_args):
        ThreadPool.__init__(self,cmd_args.max_parallel,cmd_args)
        self.src_tdls     = src_tdls
        self.version_info = version_info

    def Monitor(self,scan_time):
        self.BeautifulPrint('info',[f'🚀 Simulation Is Going On! Case Number = {self.total_job_num},Hold On Please....!🚀  '])
        finish_job_num = 0
        try:
            while(self.running and not self.LsfJobEnd()):
                time.sleep(scan_time)
                finish_indx = []
                for indx in range(len(self.lsf_job_id)):
                    job_id = self.lsf_job_id[indx]
                    status = self.GetJobStatus(job_id)
                    job_name = self.GetJobName(job_id)
                    if(job_name and ':' in job_name):
                        [db_name,test_name] = job_name.split(':',1)
                    else:
                        db_name = 'unknown'
                        test_name = f'lsf_job_{job_id}'
                        self.log.warning(f'LSF job name is temporarily unavailable for job {job_id}; continue monitoring by job id')
                    if(status == 'DONE'):
                        finish_job_num = finish_job_num +1
                        proc = self.MathProc(finish_job_num,self.total_job_num)
                        finish_indx.append(indx)
                        self.log.info('✔️  Current Database: {:<30}         {:<50} Progress...................[{:<3}%] ✔️ '.format(db_name,test_name,str(proc)))
                    elif(status == 'EXIT'):
                        finish_job_num = finish_job_num +1
                        proc = self.MathProc(finish_job_num,self.total_job_num)
                        finish_indx.append(indx)
                        self.log.error('❌ Error Occur! Current Database: {:<40}{:<50} Progress....[{:<3}%] ❌'.format(db_name,test_name,str(proc)))
                        if(job_name):
                            stdout_trace,stderr_trace = self.GetLsfTracePaths(job_name)
                            self.log.error(f'LSF stdout log: {stdout_trace}')
                            self.log.error(f'LSF stderr log: {stderr_trace}')
                self.LsfSafeDelJobId(finish_indx)
            self.BeautifulPrint('info',[f'🎉 Monitor Thread Finish 🎉  '])
        except KeyboardInterrupt:
            self.log.BeautifulPrint('error',[f'''🛑  {self.Monitor.__qualname__} at Terminal Interrupt! Please Hold On... 🛑  '''])
        except Exception as e:
            self.BeautifulPrint('error',traceback.format_exc().splitlines())
            time.sleep(0.5)

    def GenCmd(self):
        cmd_lists = []
        case_num  = 0
        for db_info in self.src_tdls.values():
            case_num = case_num + len(db_info['sim'].keys())
        interactive = True if(case_num == 1) else False
        lsf_interactive_mode = ' -i' if(case_num == 1) else ''
        for db,db_info in self.src_tdls.items():
            for case,case_info in db_info['sim'].items():
                lsf_cmd = self.LsfCfg(interactive,f'{db}:{case}',self.GetTmpForder())
                cmd = f'''{lsf_cmd} python3 {self.GetEnv("TOOLS_HOME")}/SimFlow.py -n {db} -c {case} -d {self.GetTmpForder()}{lsf_interactive_mode}'''
                cmd_lists.append(cmd)
        return cmd_lists

    def CmdRun(self):
        cmd_lists = self.GenCmd()
        if(len(cmd_lists) == 1):
            self.SetTotalJobNum(cmd_lists)
            self.BeautifulPrint('info',[f'🚀 Simulation Is Going On! Case Number = {self.total_job_num},Hold On Please....!🚀  '])
            finish_job_num = 0
            for cmd in cmd_lists:
                if(self.run_command_popen(cmd) == False):
                    return False
                if(len(cmd_lists)>1):
                    finish_job_num = finish_job_num +1
                    proc = self.MathProc(finish_job_num,self.total_job_num)
                    self.log.info('✔️  Total Case: {:<30}Finish Case: {:<50} Progress...................[{:<3}%] ✔️ '.format(self.total_job_num,finish_job_num,str(proc)))
            return True
        elif(len(cmd_lists) > 1):
            self.LsfMap(cmd_lists,scan_time=0.5)
            return True
        else:
            return True

    def __call__(self):
        if(self.cmd_args.no_sim == False):
            if(self.CmdRun() == False):
                return False
        else:
            self.BeautifulPrint('info',[f'''⚠️  Compile Only Enable!⚠️  '''])
            exit()
        return self.src_tdls

if __name__ == '__main__' :

    parser = argparse.ArgumentParser()
    #parser.add_argument('-d' , '--dict'         ,action='store'      ,type=dict_type,help='input dictionary')
    #parser.add_argument('-t' , '--time'         ,action='store'      ,type=str      ,help='Specify current time')
    #parser.add_argument('-rn', '--report_indx'  ,action='store'      ,type=int      ,help='Specify filelist define for compile')
    #parser.add_argument('-pd', '--print_disable',action='store_true'                ,help='Result display flag')
    args = parser.parse_args()
