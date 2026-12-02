#!/usr/bin/env python3
# -*-coding:UTF-8-*-
import os
import sys
import datetime
import shutil
import math
import json
import argparse
import traceback
from XrunObject    import XrunObject
from Logger        import Logger
from TdlManager    import TdlManager
from GenFilelist   import GenFilelist
from AnalysisRptWrap import AnalysisRptWrap
from ReadReport    import ReadReport
from VcsWrap       import VcsWrap
from SimWrap       import SimWrap
from Coverage      import Coverage

def GetEnvWrap(xtools,env_val):
    res = xtools.GetEnv(env_val)
    if(res):
        return res
    else:
        exit()

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('-f'  ,dest='filelists'      ,action='store'      ,type=str,nargs='+',default=[]  ,help='Specify filelist for compile')
    parser.add_argument('-fd' ,dest='fdef_lists'     ,action='store'      ,type=str,nargs='+',default=[]  ,help='Specify filelist define for compile')
    parser.add_argument('-fo' ,dest='filelist_gen'   ,action='store_true'                    ,default=False,help='Only generate filelist')
    parser.add_argument('-psf',dest='pre_script_file',action='store'      ,type=str,nargs='+',default=None,help='Specify script file with shell cmd before xrun')
    parser.add_argument('-ps' ,dest='pre_script'     ,action='store'      ,type=str          ,default=None,help='Specify shell cmd before xrun')
    parser.add_argument('-t'  ,dest='tdl_names'      ,action='store'      ,type=str,nargs='+',default=[]  ,help='Specify tdl files')
    parser.add_argument('-ext',dest='exclude_tdl_names',action='store'    ,type=str,nargs='+',default=[]  ,help='Exclude specify tdl files')
    parser.add_argument('-n'  ,dest='test_names'     ,action='store'      ,type=str,nargs='+',default=[]  ,help='Specify test case tdl path or file')
    parser.add_argument('-ln' ,dest='list_test_names',action='store_true'                    ,default=False,help='List all case name')
    parser.add_argument('-p'  ,dest='max_parallel'   ,action='store'      ,type=int          ,default=256 ,help='Specify max parallel degree for simulation, default is 256')
    parser.add_argument('-r'  ,dest='lsf_mem_size'   ,action='store'      ,type=str          ,default=None,help='Specify lsf max mem size')
    parser.add_argument('-q'  ,dest='lsf_queue'      ,action='store'      ,type=str          ,default='normal',help='Specify lsf queue, default is normal')
    parser.add_argument('-m'  ,dest='lsf_job_host'   ,action='store'      ,type=str          ,default=None,help='Specify lsf job host for excute')
    parser.add_argument('-lb' ,dest='lsf_bypass'     ,action='store_true'                    ,default=False,help='Disable lsf cmd')
    parser.add_argument('-vho',dest='vhdl_opts'      ,action='store'      ,type=str,nargs='+',default=[]  ,help='Specify vhdl args for compile')
    parser.add_argument('-vlo',dest='vlog_opts'      ,action='store'      ,type=str,nargs='+',default=[]  ,help='Specify vlog args for compile')
    parser.add_argument('-vco',dest='vcs_opts'       ,action='store'      ,type=str,nargs='+',default=[]  ,help='Specify vcs args for compile')
    parser.add_argument('-sio',dest='sim_opts'       ,action='store'      ,type=str,nargs='+',default=[]  ,help='Specify sim args for simulation')
    parser.add_argument('-d'  ,dest='db_sim'         ,action='store'      ,type=str,nargs='+',default=None,help='Specify data base name for sim')
    parser.add_argument('-o'  ,dest='db_root_dir'    ,action='store'      ,type=str          ,default=None,help='Specify data base root path')
    parser.add_argument('-sd' ,dest='sim_root_dir'   ,action='store'      ,type=str          ,default=None,help='Replace the default sim directory with the specified name')
    parser.add_argument('-c'  ,dest='clean_comp_dir' ,action='store_true'                    ,default=False,help='Delete compile folder and ignore -bv')
    parser.add_argument('-cs' ,dest='rm_sim_folder'  ,action='store_true'                    ,default=False,help='Delete sim folder')
    parser.add_argument('-cov',dest='coverage'       ,action='store'      ,type=str          ,default=None,help='Enable coverage and specify coverage database')
    parser.add_argument('--cov-post-script',dest='coverage_post_script',action='store'      ,type=str          ,default=None,help='Run a back-annotation script after a successful coverage merge')
    parser.add_argument('--cov-post-log-root',dest='coverage_post_log_root',action='store'   ,type=str          ,default=None,help='Pass a regression log root to the coverage post script')
    parser.add_argument('-ncm',dest='no_cov_merge'   ,action='store_true'                    ,default=False,help='Disable automatic coverage merge')
    parser.add_argument('-ls' ,dest='last_seed'      ,action='store_true'                    ,default=False,help='Use last sim seed if no define -s arg')
    parser.add_argument('-s'  ,dest='seed'           ,action='store'      ,type=str          ,default=None,help='Specify sim seed, if -ls is specified at the same time, ignore -ls')
    parser.add_argument('-rt' ,dest='regress_times'  ,action='store'      ,type=str          ,default=None,help='Specify times for simulation and overlap +rt defined in TDLs')
    parser.add_argument('-sf' ,dest='seed_suffix'    ,action='store_true'                    ,default=False,help='Force the sim name to be seed suffix instead of ordinal suffix')
    parser.add_argument('-w'  ,dest='wave_en'        ,action='store_true'                    ,default=False,help='Enable dump wave')
    parser.add_argument('-wf' ,dest='wave_force'     ,action='store_true'                    ,default=False,help='Force dump wave for all parallel sim')
    parser.add_argument('-re' ,dest='rerun_enable'   ,action='store_true'                    ,default=False,help='Enable rerun with wave after sim failed')
    parser.add_argument('-rf' ,dest='rerun_fail_case',action='store_true'                    ,default=False,help='Rerun fail case after log analysis without -al')
    parser.add_argument('-st' ,dest='start_time'     ,action='store'      ,type=str          ,default=None,help='Specify start time to dump wave')
    parser.add_argument('-et' ,dest='end_time'       ,action='store'      ,type=str          ,default=None,help='Specify end time to dump wave')
    parser.add_argument('-so' ,dest='sim_only'       ,action='store_true'                    ,default=False,help='Bypass vcs compile to simulate dirictly')
    parser.add_argument('-ns' ,dest='no_sim'         ,action='store_true'                    ,default=False,help='Bypass vcs simulation for vcs compile only')
    parser.add_argument('-al' ,dest='analysis_log'   ,action='store_true'                    ,default=False,help='Only analysis log in list and ignore -rf')
    parser.add_argument('-rn' ,dest='report_indx'    ,action='store'      ,type=int          ,default=-1  ,help='Specify the index of the previous report')
    parser.add_argument('-td' ,dest='tdef_lists'     ,action='store'      ,type=str,nargs='+',default=[]  ,help='Specify TDL define for test description')
    parser.add_argument('-zs' ,dest='zebu_sim'       ,action='store_true'                    ,default=False,help='Enable zebu flow for sim or synthetic and bypass vcs compile flow')
    parser.add_argument('-wdc',dest='wave_disconvert',action='store_true'                    ,default=False,help='Disable wave convert')
    parser.add_argument('-ct' ,dest='current_time'   ,action='store'      ,type=str          ,default=None,help='Specify current_time of log and report')
    args = parser.parse_args()

    xtools = XrunObject(args)
    current_time,log_name,log_dir,log = xtools.GetLoginfo()
    xtools.ServerCheck()
    xtools.BaseCmdArgsCfg()

    base_run_path  = GetEnvWrap(xtools,'OUTPUT_DIR')
    tdl_base_path  = GetEnvWrap(xtools,'TEST_DIR')
    file_list_path = GetEnvWrap(xtools,'FILELIST_DIR')
    script_dir     = GetEnvWrap(xtools,'SCRIPT_PATH')
    rtl_dir        = GetEnvWrap(xtools,'RTL_DIR')
    ver_dir        = GetEnvWrap(xtools,'IP_VERIFY_DIR')
    version_info = xtools.VersionRecorder(rtl_dir,ver_dir)
    if(version_info == False):
        exit(1)

    try:
        xtools.RunScript(args.pre_script_file,args.pre_script)

        #TDL Handle
        tm = TdlManager(tdl_base_path,base_run_path,args)
        tm_out_tdl_dicts     = xtools.RunFunction(tm)
        to_file_def_args     = TdlManager.GetDefArgs()
        to_file_compile_args = TdlManager.GetCompArgs()
        tm.CreateJson(tm_out_tdl_dicts,tm.GetTmpForder(),'tm_out_tdl_dicts.json')
        tm.PrintAllTestName()

        arw = AnalysisRptWrap(tm_out_tdl_dicts,200,version_info,args)
        fail_case_tdl_dicts = arw()
        #arw.CreateJson(fail_case_tdl_dicts,None,'fail_case_tdl_dicts.json')

        vw = VcsWrap(tm_out_tdl_dicts,version_info,args)
        comp_tdl_dict = vw()
        #vw.CreateJson(comp_tdl_dict,None,'comp_tdl_dict.json')

        sw = SimWrap(comp_tdl_dict,version_info,args)
        sim_base_tdl_dict = sw()
        #sw.CreateJson(sim_base_tdl_dict,None,'sim_base_tdl_dict.json')

        args.rerun_fail_case = False      #for ReadReport display report
        rp = ReadReport(tm_out_tdl_dicts,200,20,version_info,args)
        rp()

        all_cases_passed = rp.AllCasesPassed()
        coverage = Coverage(all_cases_passed,args)
        coverage()

    except KeyboardInterrupt:
        xtools.BeautifulPrint('error',[f'❌ FLOW STOP ❌'])
    except Exception as e:
        xtools.BeautifulPrint('error',[f'❌ FLOW STOP ❌']+traceback.format_exc().splitlines()+[f'❌ FLOW STOP ❌'])
