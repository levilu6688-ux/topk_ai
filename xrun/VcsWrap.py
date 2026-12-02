#!/usr/bin/env python3
#-*-coding:UTF-8-*-
import argparse
import json
import time
import os
import traceback
from ThreadPool import ThreadPool

class VcsWrap(ThreadPool) :

    'Vcs Mult compile'

    def __init__(self,src_tdls,version_info,cmd_args):
        ThreadPool.__init__(self,cmd_args.max_parallel,cmd_args)
        self.src_tdls     = src_tdls
        self.version_info = version_info

    def Monitor(self,scan_time):
        self.BeautifulPrint('info',[f'🚀 Compile Is Going On! DB Number = {self.total_job_num},Hold On Please....!🚀  '])
        finish_job_num = 0
        try:
            while(self.running and not self.LsfJobEnd()):
                time.sleep(scan_time)
                finish_indx = []
                for indx in range(len(self.lsf_job_id)):
                    status = self.GetJobStatus(self.lsf_job_id[indx])
                    if(status == 'DONE'):
                        finish_job_num = finish_job_num +1
                        proc = self.MathProc(finish_job_num,self.total_job_num)
                        finish_indx.append(indx)
                        self.log.info('✔️  Current Database: {:<40}         Progress....[{:<3}%] ✔️ '.format(self.GetJobName(self.lsf_job_id[indx]),str(proc)))
                    elif(status == 'EXIT'):
                        finish_job_num = finish_job_num +1
                        proc = self.MathProc(finish_job_num,self.total_job_num)
                        finish_indx.append(indx)
                        self.log.error('❌ Error Occur! Current Database: {:<40}Progress....[{:<3}%] ❌'.format(self.GetJobName(self.lsf_job_id[indx]),str(proc)))
                self.LsfSafeDelJobId(finish_indx)
            self.BeautifulPrint('info',[f'🎉 Monitor Thread Finish 🎉  '])
        except KeyboardInterrupt:
            self.BeautifulPrint('error',[f'''🛑  {self.Monitor.__qualname__} at Terminal Interrupt! Please Hold On... 🛑  '''])
        except Exception as e:
            self.BeautifulPrint('error',traceback.format_exc().splitlines())
            time.sleep(0.5)

    def GenCmd(self):
        cmd_lists = []
        interactive = len(self.src_tdls.keys()) == 1
        zebu_sim_str = '-zs' if(self.cmd_args.zebu_sim) else ''
        for db,db_info in self.src_tdls.items():
            if(self.cmd_args.sim_only == True):
                if(os.path.exists(f'''{db_info['compile']['comp_dir']}/simv''') == False or db_info['compile']['pos_comp'] or db_info['compile']['pre_comp']):
                    lsf_cmd = self.LsfCfg(interactive,db,self.GetTmpForder())
                    cmd = f'''{lsf_cmd} python3 {self.GetEnv("TOOLS_HOME")}/VcsFlow.py -n {db} -d {self.GetTmpForder()} {zebu_sim_str}'''.strip()
                    cmd_lists.append(cmd)
            else:
                lsf_cmd = self.LsfCfg(interactive,db,self.GetTmpForder())
                cmd = f'''{lsf_cmd} python3 {self.GetEnv("TOOLS_HOME")}/VcsFlow.py -n {db} -d {self.GetTmpForder()} {zebu_sim_str}'''.strip()
                cmd_lists.append(cmd)
        return cmd_lists

    def FinialCompile(self):
        pass_status = True
        for db,db_info in self.src_tdls.items():
            file_url = f'''{db_info['compile']['comp_dir']}/status'''
            while(1):
                if(os.path.exists(file_url)):
                    break
                else:
                    self.log.warning(f'{file_url} has not been saved to the disk yet! Please Wait 2s...')
                    time.sleep(2)
            try:
                with open(file_url,'r') as fpt:
                    status = ''.join(fpt.readlines())
                    if(status == 'FAIL'):
                        self.BeautifulPrint('error',[f'''Database : [{db}] Vcs Compile Error''',f'''Path at: {db_info['compile']['comp_dir']}''',f'''Job Trace Path : {self.GetTmpJobTraceForder()}/{db}_err_trace.log'''])
                        pass_status = False
                    else:
                        self.BeautifulPrint('debug',[f'''Database : [{db}] Vcs Compile Pass'''])
            except Exception as e:
                self.BeautifulPrint('error',traceback.format_exc().splitlines())
                pass_status = False
        return pass_status

    def CmdRun(self):
        cmd_lists = self.GenCmd()
        if(self.cmd_args.sim_only == True):
            self.BeautifulPrint('info',['Simulation Only Enable!'])
            for db,db_info in self.src_tdls.items():
                if(db_info['compile']['pos_comp']):
                    self.BeautifulPrint('info',[f'DataBase[{db}] Need Post Compile Flow! Plase Wait Job End !'])
        if(len(cmd_lists) == 1 or self.cmd_args.max_parallel == 1):
            self.SetTotalJobNum(cmd_lists)
            self.BeautifulPrint('info',[f'🚀 Compile Is Going On! DB Number = {self.total_job_num},Hold On Please....!🚀  '])
            for cmd in cmd_lists:
                if(self.run_command_popen(cmd) == False):
                    self.BeautifulPrint('error',[
                        'VCS compile job submission or execution failed',
                        f'Command: {cmd}'
                    ])
                    return False
        elif(len(cmd_lists) > 1):
            self.LsfMap(cmd_lists,scan_time=0.5)
        if(self.cmd_args.filelist_gen == True):
            return True
        return True if(self.FinialCompile()) else False

    def __call__(self):
        if(self.CmdRun() == False):
            #self.DelLog()
            exit(1)
        if(self.cmd_args.filelist_gen == True):
            for db_info in self.src_tdls.values():
                self.BeautifulPrint('debug',['Generate Filelist Only',f'''Path : {db_info['compile']['comp_dir']}'''])
            exit(0)
        return self.src_tdls

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('-d' , '--dict'         ,action='store'      ,type=dict_type,help='input dictionary')
    parser.add_argument('-t' , '--time'         ,action='store'      ,type=str      ,help='Specify current time')
    parser.add_argument('-rn', '--report_indx'  ,action='store'      ,type=int      ,help='Specify filelist define for compile')
    parser.add_argument('-pd', '--print_disable',action='store_true'                ,help='Result display flag')
    args = parser.parse_args()
