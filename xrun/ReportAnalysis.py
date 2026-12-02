#!/usr/bin/env python3
#-*-coding:UTF-8-*-
import argparse
import os
import sys
import re
import json
import threading as td
from ThreadPool import ThreadPool

class ReportAnalysis(ThreadPool) :

    'Analysis Sim Log'

    failkeywords      = [' err ',' fail ',' fatal ',' failed ','error','UVM_ERROR','UVM_FATAL']
    passkeywords      = ['TEST CASE PASSED']
    testcase_failkeywords = ['TEST CASE FAILED']
    interruptkeywords = ['Stack trace follows','Error-[NOA]']

    def __init__(self,args,src_tdl={}):
        ThreadPool.__init__(self,20,args)
        self.src_tdl = {}
        if(src_tdl):
            self.src_tdl = src_tdl
        self.lock        = td.Lock()
        self.rslts_list  = []

    def CmdWrap(self):
        cmd_lists = []
        if(self.src_tdl):
            return [self.src_tdl]
        else:
            all_tdls = self.GetJson(self.cmd_args.tdl_path,'tm_out_tdl_dicts.json')
            specify_case_dicts = self.GetJson(self.cmd_args.tdl_path,'report_job_list.json')[self.cmd_args.num]
            for db,db_info in specify_case_dicts.items():
                for case_name in db_info:
                    test_tdl = all_tdls[db]['sim'][case_name]
                    test_tdl.update({'data_base':db})
                    cmd_lists.append(test_tdl)
            return cmd_lists

    def GetTypeTimes(self,my_list):
        if(my_list):
            for atom in my_list:
                #Sim Finish Time
                if atom.strip().startswith('Time:') :
                    simtime = atom.strip()[5:].strip()
                #CPU Time
                elif atom.strip().startswith('CPU Time:') :
                    patern = re.compile(r'(CPU Time:+[ ]+)([0-9.]+)')
                    cputime = patern.findall(atom)[0][1]+' s'
        else:
            simtime = 'UNKNOW'
            cputime = 'UNKNOW'
        return simtime,cputime

    def LogAna(self,test_tdl,status_flag='NORMAL'):
        status  = 'UNKNOWN'
        simseed = 'UNKNOWN'
        simtime = 'UNKNOWN'
        cputime = 'UNKNOWN'
        errlog  = ''
        test_name = os.path.basename(test_tdl['sim_dir'])
        logdir    = f'''{test_tdl['sim_dir']}/simv.log'''
        self.CreateFolder(f'''{test_tdl['sim_dir']}/Report''')
        if(status_flag == 'COMPFAIL'):
            status = 'COMPFAIL'
            simtime,cputime = self.GetTypeTimes([])
            result = {'name':test_name,'status':status,'simseed':simseed,'simtime':simtime,'cputime':cputime}
        elif(status_flag == 'SIMERR'):
            status = 'SIMERR'
            simtime,cputime = self.GetTypeTimes([])
            result = {'name':test_name,'status':status,'simseed':simseed,'simtime':simtime,'cputime':cputime,'logdir':logdir}
        elif(status_flag == 'PRESIMERR'):
            status = 'PRESIMERR'
            simtime,cputime = self.GetTypeTimes([])
            result = {'name':test_name,'status':status,'simseed':simseed,'simtime':simtime,'cputime':cputime,'logdir':logdir}
        elif(os.path.exists(logdir)):
            with open(logdir,'r') as fpt:
                content = fpt.readlines()
            if(content):
                match = re.search(r'\+ntb_random_seed=(\d+)',content[0])
                if(match):
                    simseed = match.group(1)
                if('V C S   S i m u l a t i o n   R e p o r t' in [content[indx].strip() for indx in range(-4,0)]):
                    simtime,cputime = self.GetTypeTimes(content[-4:])
                    filtered_content = []
                    for i,line in enumerate(content):
                        if any(re.search(pattern,line) for pattern in test_tdl['dummy_log']):
                            continue
                        filtered_content.append((i,line))

                    # The base test prints the authoritative verdict after it has
                    # handled expected UVM_ERRORs and checked the final severity
                    # counts.  Prefer the last such verdict over earlier log text.
                    for i,line in reversed(filtered_content):
                        if any(re.search(pattern,line,re.I) for pattern in ReportAnalysis.passkeywords):
                            status = 'PASS'
                            break
                        if any(re.search(pattern,line,re.I) for pattern in ReportAnalysis.testcase_failkeywords):
                            errlog = f'line({i}): {line.strip()}'
                            status = 'FAIL'
                            break

                    # Logs without a testcase verdict still use the original
                    # keyword scan so genuine tool/UVM errors remain detectable.
                    if(status == 'UNKNOWN'):
                        for i,line in filtered_content:
                            if any(re.search(pattern,line,re.I) for pattern in ReportAnalysis.failkeywords):
                                errlog = f'line({i}): {line.strip()}'
                                status = 'FAIL'
                                break
                else:
                    status = 'UNFINISH'
                    for keyword in ReportAnalysis.interruptkeywords:
                        if(keyword in [content[indx].strip() for indx in range(0-len(content),0)]):
                            if(keyword == 'Stack trace follows'):
                                status = 'STACKFAIL'
                                break
                            elif(keyword == 'Error-[NOA]'):
                                status = 'NOA'
                                break
                    simtime,cputime = self.GetTypeTimes([])
                if('PASS' in status or 'UNFINISH' in status):
                    result = {'name':test_name,'status':status,'simseed':simseed,'simtime':simtime,'cputime':cputime,'logdir':logdir}
                else:
                    result = {'name':test_name,'status':status,'simseed':simseed,'simtime':simtime,'cputime':cputime,'errlog':errlog,'logdir':logdir}
            else:
                simtime,cputime = self.GetTypeTimes([])
                result = {'name':test_name,'status':status,'simseed':simseed,'simtime':simtime,'cputime':cputime,'logdir':logdir}
        else:
            status = 'NOSIM'
            simtime,cputime = self.GetTypeTimes([])
            result = {'name':test_name,'status':status,'simseed':simseed,'simtime':simtime,'cputime':cputime}
        result.update({'db':test_tdl['data_base']})
        with self.lock:
            self.rslts_list.append(result)
        with open(f'''{test_tdl['sim_dir']}/Report/result_{self.current_time}.rep''','w') as fpt:
            json.dump(result,fpt,indent=2,ensure_ascii=False)
        while(1):
            if(os.path.exists(f'''{test_tdl['sim_dir']}/Report/result_{self.current_time}.rep''')):
                break
            else:
                time.sleep(1)

    def __call__(self):
        cmds = self.CmdWrap()
        self.Map(self.LogAna,cmds)
        self.TJoin()
        return self.rslts_list

if __name__ == '__main__':

    def dict_type(s):
        try:
            return json.loads(s)
        except ValueError:
            raise argparse.ArgumentTypeError(f'Invalid dictionary format : {s}')

    parser = argparse.ArgumentParser()
    parser.add_argument('-n',dest='num'          ,action='store'      ,type=int          ,default=None  ,help='Specify number in report_job_list.json')
    parser.add_argument('-d',dest='tdl_path'     ,action='store'      ,type=str          ,default=None  ,help='Specify tdl json path')
    parser.add_argument('-t',dest='current_time' ,action='store'      ,type=str          ,default=None  ,help='Specify Log trace time')
    parser.add_argument('-l',dest='log_dir'      ,action='store'      ,type=str          ,default=None  ,help='Specify Log path')
    args = parser.parse_args()

    args.log_dir = args.tdl_path

    ra = ReportAnalysis(args)
    ra()
