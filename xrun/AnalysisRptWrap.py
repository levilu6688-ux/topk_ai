#!/usr/bin/env python3
#-*-coding:UTF-8-*-
import argparse
import json
import time
from ThreadPool import ThreadPool
from ReadReport import ReadReport

class AnalysisRptWrap(ThreadPool) :

    'Analysis Sim Log'

    def __init__(self,src_tdls,slice_size,version_info,cmd_args):
        ThreadPool.__init__(self,cmd_args.max_parallel,cmd_args)
        self.src_tdls          = src_tdls
        self.slice_size        = slice_size
        self.version_info      = version_info
        self.err_flag          = False
        self.max_parallel_temp = 0

    def ParllelOverwrite(self,recover = 0):
        if(AnalysisRptWrap._server_type == 'ZEBU_SERVER'):
            if(recover):
                self.cmd_args.max_parallel = self.max_parallel_temp
            else:
                self.max_parallel_temp = self.cmd_args.max_parallel
                self.cmd_args.max_parallel = 100

    def SplitLog(self):
        slice_lists = []
        total_case_num = 0
        total_db_num = 0
        total_jobs_num = 0
        db_dicts = {f'''{self.src_tdls[db]['compile']['data_base']}''':list(self.src_tdls[db]['sim'].keys()) for db in self.src_tdls}
        for db in db_dicts:
            split_list = []
            split_list = [db_dicts[db][indx:indx+self.slice_size] for indx in range(0,len(db_dicts[db]),self.slice_size)]
            for group in split_list:
                slice_lists.append({db:group})
                total_case_num = total_case_num + len(group)
            total_jobs_num = total_jobs_num + 1
        total_db_num = total_db_num + 1
        self.CreateJson(slice_lists,f'''{self.GetTmpForder()}''','report_job_list.json')
        return slice_lists,total_case_num,total_db_num,total_jobs_num

    def CmdWrap(self,src):
        cmd_lists = []
        tool = f'''python3 {self.GetEnv('TOOLS_HOME')}/ReportAnalysis.py'''
        for indx in range(len(src)):
            (data_base,case_list), = src[indx].items()
            lsf_cmd = self.LsfCfg(False,data_base,None,True)
            cmd_lists.append(f'''{lsf_cmd} {tool} -n {indx} -d {self.GetTmpForder()} -t {self.current_time}''')
        return cmd_lists

    def Monitor(self,scan_time):
        self.log.info(f'🚀 Hold On Please....! Logs Are Being Analyzed 🚀')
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
                        self.log.info(f'✔️  Current Progress......................[{proc}%] ✔️ ')
                    elif(status == 'EXIT'):
                        finish_job_num = finish_job_num +1
                        proc = self.MathProc(finish_job_num,self.total_job_num)
                        finish_indx.append(indx)
                        self.log.error(f'❌ Error Occur! Job_id = {self.lsf_job_id[indx]} Current Progress....[{proc}%] ❌')
                        self.err_flag = True
                self.LsfSafeDelJobId(finish_indx)
            if(self.err_flag):
                self.BeautifulPrint('error',[f'❌ Please Check Lsf flow_trace.txt to debug ❌'])
            else:
                self.log.info(f'🎉 Monitor Thread Finish 🎉')
        except Exception as e:
            print(traceback.format_exc())
            self.BeautifulPrint('error',traceback.format_exc().splitlines())
            time.sleep(0.5)

    def get_fail_tdl(self,fun):
        return fun.get_fail_tdl()

    def __call__(self):
        #print(f'{json.dumps(vars(self.cmd_args))}')
        if(self.cmd_args.analysis_log or self.cmd_args.rerun_fail_case or self.cmd_args.report_indx != -1):
            if(self.cmd_args.report_indx == -1):
                db_split_lists,total_case_num,total_db_num,total_jobs_num = self.SplitLog()
                self.BeautifulPrint('debug',[f'EACH JOB HANDLES MAX {self.slice_size} ISSUES',
                                             f'TOTAL CASE NUM: {total_case_num}',
                                             f'TOTAL DATA BASE NUM : {total_db_num}',
                                             f'TOTAL JOBs NUM : {total_jobs_num}'])

                cmd_lists = self.CmdWrap(db_split_lists)
                self.ParllelOverwrite()
                self.LsfMap(cmd_lists,scan_time=0.5)
                self.ParllelOverwrite(1)
            if not(self.err_flag):
                rp = ReadReport(self.src_tdls,self.slice_size,20,self.version_info,self.cmd_args)
                fail_case_tdl_tmp = rp()
                if(self.cmd_args.analysis_log or self.cmd_args.report_indx != -1):
                    exit()
                fail_case_tdl = {}
                for db,db_info in fail_case_tdl_tmp.items():
                    if(db_info['sim']):
                        fail_case_tdl.update({db:db_info})
                if(fail_case_tdl):
                    err_case_num = 0
                    for db,db_info in fail_case_tdl.items():
                        err_case_num = err_case_num + len(db_info['sim'])
                    self.BeautifulPrint('info',[f'TOTAL CASE NUM: {total_case_num}',f'NEED RERUN CASE NUM : {err_case_num}'])
                    return fail_case_tdl
                else:
                    self.BeautifulPrint('info',['All Case Passed! No Need Rerun'])
                    rp.DisplayReport()
                    exit()
            else:
                exit(1)
        else:
            return {}

if __name__ == '__main__':

    def dict_type(s):
        try:
            return json.loads(s)
        except ValueError:
            raise argparse.ArgumentTypeError(f'Invalid dictionary format : {s}')

    parser = argparse.ArgumentParser()
    parser.add_argument('-d' , '--dict'         ,action='store'      ,type=dict_type,help='input dictionary')
    parser.add_argument('-t' , '--time'         ,action='store'      ,type=str      ,help='Specify current time')
    parser.add_argument('-rn', '--report_indx'  ,action='store'      ,type=int      ,help='Specify filelist define for compile')
    parser.add_argument('-pd', '--print_disable',action='store_true'                ,help='Result display flag')
    args = parser.parse_args()
