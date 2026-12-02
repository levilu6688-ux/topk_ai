#!/usr/bin/env python3
#-*-coding:UTF-8-*-
import argparse
import json
import os
import math
import time
import threading as td
from compat import Fore, Style
from ThreadPool import ThreadPool

class ReadReport(ThreadPool) :

    'Display Report Information'

    def __init__(self,src_tdls,max_log_num_in_thread,max_thread_num,version_info,cmd_args):
        ThreadPool.__init__(self,max_thread_num,cmd_args)
        self.src_tdls              = src_tdls
        self.max_log_num_in_thread = max_log_num_in_thread
        self.version_info          = version_info
        self.lock                  = td.Lock()
        self.result                = {}
        self.tofile_lists          = []
        self.print_max_limit       = 20
        self.base_run_path         = self.GetEnv('OUTPUT_DIR')

    def SplitLog(self):
        all_log_dir_lists = []
        for db in self.src_tdls:
            for test_tdl in self.src_tdls[db]['sim'].values():
                all_log_dir_lists.append(f'''{test_tdl['sim_dir']}/Report/result_{self.current_time}.rep''')
        slice_size = math.ceil(len(all_log_dir_lists)/self.max_log_num_in_thread)
        if(slice_size):
            return [all_log_dir_lists[indx:indx+slice_size] for indx in range(0,len(all_log_dir_lists),slice_size)]
        else:
            self.log.error('There is no case for read')
            return False

    def AllCasesPassed(self):
        return bool(self.result) and all(not result['FAIL'] for result in self.result.values())

    def GetResult(self,rep_dir_lists):
        group_rpt = {}
        for item in rep_dir_lists:
            safe_cnt = 0
            rpt      = {}
            while not(self.stop_event.is_set()):
                if(os.path.exists(item)):
                    with open(item,'r') as fpt:
                        rpt = json.load(fpt)
                    break
                else:
                    if(safe_cnt == 30):
                        self.log.error(f'''❌ {item} can't be store to disk''')
                        break
                    self.log.warning(f'''{item} has not been saved to the disk yet! Please wait 2s''')
                    time.sleep(2)
                    safe_cnt = safe_cnt+1
            if(rpt):
                if(rpt['db'] not in group_rpt):
                    group_rpt.update({rpt['db']:{'PASS':[],'FAIL':[]}})
                if(rpt['status'] == 'PASS'):
                    group_rpt[rpt['db']]['PASS'].append(rpt)
                else:
                    group_rpt[rpt['db']]['FAIL'].append(rpt)
        if(group_rpt):
            with self.lock:
                for db,status in group_rpt.items():
                    if(db not in self.result):
                        self.result.update({rpt['db']:{'PASS':[],'FAIL':[]}})
                    self.result[db]['PASS'] = self.result[db]['PASS'] + status['PASS']
                    self.result[db]['FAIL'] = self.result[db]['FAIL'] + status['FAIL']
        else:
            exit(1)

    def ReportSave(self,db,result_info):
        report_path = f'{self.base_run_path}/{db}/Report'
        self.CreateFolder(report_path)
        file_name = f'json_{self.current_time}.json'
        result_info.update(self.version_info)
        self.CreateJson(result_info,report_path,file_name)

    def ColourPrint(self,string_list,color=Fore.GREEN,tofile_en=1,printen=1):
        if(printen):
            for string in string_list:
                print(color+f'{string}'+Style.RESET_ALL)
        if(tofile_en):
            for string in string_list:
                self.tofile_lists.append(string+'\n')

    def PrintBeautiful(self,flag,string):
        slash = [flag for indx in range(len(string))]
        beautiful_line = ''.join(slash)
        return ['',beautiful_line,string,beautiful_line,'']

    def PrintReport(self,db,result_info,tofile_en,print_en):
        result_info.update(self.version_info)
        if(len(result_info['PASS'])):
            tital = self.PrintBeautiful('-','DataBase: {:<20}      Pass Case:'.format(db.split('/')[-1]))
            self.ColourPrint(tital,Fore.BLUE,tofile_en,print_en)
            for test in result_info['PASS']:
                self.ColourPrint(['{:<80}STATUS={:<10}SIMSEED={:<10}SIMTIME={:<24}CPUTIME={}'.format(test['name'],test['status'],test['simseed'],test['simtime'],test['cputime'])],Fore.GREEN,tofile_en,print_en)
        if(len(result_info['FAIL'])):
            tital = self.PrintBeautiful('-','DataBase: {:<20}      FAIL Case:'.format(db.split('/')[-1]))
            self.ColourPrint(tital,Fore.RED,tofile_en,print_en)
            for test in result_info['FAIL']:
                self.ColourPrint(['{:<80}STATUS={:<10}SIMSEED={:<10}SIMTIME={:<24}CPUTIME={}'.format(test['name'],test['status'],test['simseed'],test['simtime'],test['cputime'])],Fore.RED,tofile_en,print_en)

        log_results = [test for test in result_info['PASS'] + result_info['FAIL'] if 'logdir' in test]
        if(log_results):
            tital = self.PrintBeautiful('-','DataBase: {:<20}      Simv Log:'.format(db.split('/')[-1]))
            self.ColourPrint(tital,Fore.BLUE,tofile_en,print_en)
            for test in log_results:
                color = Fore.GREEN if test['status'] == 'PASS' else Fore.RED
                self.ColourPrint([test['logdir']],color,tofile_en,print_en)

    def WriteBeautifulReport(self,db):
        report_path = f'{self.base_run_path}/{db}/Report'
        file_name = f'print_{self.current_time}.rep'
        file_path = f'{report_path}/{file_name}'
        with open(file_path,'w') as fpt:
            fpt.writelines(self.tofile_lists)

    def DisplayReport(self):
        print_rep_dir_list = []
        for db in self.result:
            print_rep_dir = f'{self.base_run_path}/{db}/Report/print_{self.current_time}.rep'
            print_rep_dir_list.append(print_rep_dir)
            case_num = len(self.result[db]['PASS']) + len(self.result[db]['FAIL'])
            if(case_num >= self.print_max_limit):
                self.BeautifulPrint('debug',[f'''DataBase: {db.split('/')[-1]}''',f'Case num is more than {self.print_max_limit}, please check the final report diraction!'])
                self.PrintReport(db,self.result[db],1,0)
            else:
                self.PrintReport(db,self.result[db],1,1)
            tital = self.PrintBeautiful('-',f'''DataBase: {db.split('/')[-1]}       Simulation Summary''')
            if(self.result[db]['FAIL']):
                self.ColourPrint(tital,Fore.RED,1,1)
                self.ColourPrint([f"total_case = {case_num}   pass_case = {len(self.result[db]['PASS'])}   fail_case = {len(self.result[db]['FAIL'])}   pass_rate = {self.MathProc(len(self.result[db]['PASS']),case_num)}%"],Fore.RED,1,1)
            else:
                self.ColourPrint(tital,Fore.BLUE,1,1)
                self.ColourPrint([f"total_case = {case_num}   pass_case = {len(self.result[db]['PASS'])}   fail_case = {len(self.result[db]['FAIL'])}   pass_rate = 100%"],Fore.GREEN,1,1)
            tital = self.PrintBeautiful('-','Version Infomation')
            self.ColourPrint(tital,Fore.BLUE,1,1)
            self.ColourPrint([f"rtl commit : {self.result[db]['rtl']}        verify commit : {self.result[db]['ver']}"],Fore.GREEN,1,1)
            self.WriteBeautifulReport(db)
        if(print_rep_dir_list):
            tital = self.PrintBeautiful('-','Report Url : ')
            self.ColourPrint(tital,Fore.BLUE,0,1)
            self.ColourPrint(print_rep_dir_list,Fore.GREEN,0,1)
        else:
            self.BeautifulPrint('error',['Has no case report!'])
        print()

    def FindResult(self):
        db_lists = []
        db_lists = list(self.src_tdls.keys())
        for db in db_lists:
            rep_dir = f'{self.base_run_path}/{db}/Report'
            file_lists = os.listdir(rep_dir)
            rep_file_lists = []
            for item in file_lists:
                if('print_' in item and (item.startswith('.') == False)):
                    rep_file_lists.append(item)
            rep_file_lists.sort()
            indx = len(rep_file_lists) if(self.cmd_args.report_indx > len(rep_file_lists)) else self.cmd_args.report_indx
            rep_path = f'{rep_dir}/{rep_file_lists[0-indx]}'
            tital = self.PrintBeautiful('-',f'DateBase : {db}      Report Url : ')
            self.ColourPrint(tital,Fore.BLUE,0,1)
            self.ColourPrint([rep_path],Fore.GREEN,0,1)
            print()

    def GetFailTdl(self):
        result_tdl = self.src_tdls
        for db,info in result_tdl.items():
            for test in info['PASS']:
                if(test['name'] in result_tdl[db]['sim']):
                    del result_tdl[db]['sim'][test['name']]
        for db in result_tdl:
            file_names = list(result_tdl[db]['sim'].keys())
            num = len(file_names)
            self.BeautifulPrint('debug',[f'DateBase : {db} Has {num} Cases Need Rerun!'])
            for test in result_tdl[db]['sim']:
                tdl_file = f'{result_tdl[db]["sim"][test]["sim_dir"]}/test_tdl.json'
                if(os.path.exists(tdl_file)):
                    with open(tdl_file,'r') as fpt:
                        test_tdl = json.load(fpt)
                    result_tdl[db]['sim'][test]['seed'] = test_tdl['seed']
        return result_tdl

    def __call__(self):
        if(self.cmd_args.filelist_gen == False):
            if(self.cmd_args.report_indx == -1):
                slice_lists = self.SplitLog()
                if not slice_lists:
                    return {}
                self.BeautifulPrint('debug',[f'Reading Report With Mult Thread After Sleep 3s.....! Plase Hold on!',f'Max Thread Num {self.max_threads}',f'Each Thread Processes {self.max_log_num_in_thread} Log'])
                for indx in range(3,0,-1):
                    self.log.info(f'Countdown is on {indx}')
                    time.sleep(1)
                self.Map(self.GetResult,slice_lists)
                self.TJoin(show_percentage=1,desc='GetResult',unit='')
                for db in self.result:
                    self.Submit(self.ReportSave,db,self.result[db])
                self.TJoin(show_percentage=1,desc='ReportSave',unit='')
                if(self.cmd_args.rerun_fail_case == False):
                    self.DisplayReport()
                    return {}
                else:
                    return self.GetFailTdl()
            else:
                self.FindResult()
                return {}
        else:
            return {}

if __name__ == '__main__':

    cmd_line_opts = {'rt':None,'rf':None}
    log = Logger('a','w+',level='info')
    current_time = 'cur'
    string = '{"gzip": [{"name": "gzip_dma_test", "status": "PASS", "simseed": "55299", "simtime": "2906393912 ps", "cputime": "14.340 s", "simdir": "/output/yangxiaobing/mc20e/gzip20e_verif/gzip/sim/gzip_dma_test/simv.log", "db": "gzip"}]}'
    result_dict = json.loads(string)
    rd = ReadReport(log,cmd_line_opts,result_dict,current_time,)
    rd()
