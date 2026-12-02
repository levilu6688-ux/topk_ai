#!/usr/bin/env python3
# -*-coding:UTF-8-*-
import argparse
import os
import json
import traceback
import re
import shutil
from argparse       import Namespace
from XrunObject     import XrunObject
from ReportAnalysis import ReportAnalysis

class SimFlow(XrunObject) :

    'Sim Cmd'

    _sim_base_cmd_str = '-l simv.log'

    def __init__(self,cmd_args):
        XrunObject.__init__(self,cmd_args)
        self.src_tdls     = {}
        self.runtime_args = {}

    def GetSrcTdl(self):
        self.src_tdls = self.GetJson(self.cmd_args.tdl_path,'tm_out_tdl_dicts.json')[self.cmd_args.db_name]['sim'][self.cmd_args.case_name]
        self.src_tdls.update({'data_base':self.GetJson(self.cmd_args.tdl_path,'tm_out_tdl_dicts.json')[self.cmd_args.db_name]['compile']['data_base']})
        self.src_tdls.update({'comp_dir':self.GetJson(self.cmd_args.tdl_path,'tm_out_tdl_dicts.json')[self.cmd_args.db_name]['compile']['comp_dir']})
        self.runtime_args = self.GetJson(self.cmd_args.tdl_path,'runtime_args.json')

    def CleanForder(self):
        if(self.runtime_args['rm_sim_folder']):
            sim_dir = os.path.abspath(self.src_tdls['sim_dir'])
            if(os.path.lexists(sim_dir)):
                if(os.path.islink(sim_dir) or not os.path.isdir(sim_dir)):
                    raise RuntimeError(f'Simulation path must be a real directory: {sim_dir}')
                for entry in os.scandir(sim_dir):
                    if(entry.is_dir(follow_symlinks=False)):
                        shutil.rmtree(entry.path)
                    else:
                        os.unlink(entry.path)

    def CreateSimCmd(self):
        sim_opts_str = ' '.join(self.src_tdls['sim_opts'])
        self.simv_path = f'''{self.src_tdls['comp_dir']}/simv'''
        self.src_tdls['sim_opts'] = f'''+ntb_random_seed={self.src_tdls['seed']} {sim_opts_str}'''
        #self.src_tdls['sim_opts'] = self.src_tdls['sim_opts'].replace('${_comp_dir_}',self.src_tdls['comp_dir'])

    def CreateCmd(self):
        if(self.runtime_args['coverage'] != None):
            cov_dir = f'''{self.GetEnv('OUTPUT_DIR')}/coverage/{self.runtime_args['coverage']}/cov_{self.src_tdls['data_base'].split('/')[-1]}_{self.runtime_args['current_time']}'''
            cov_cmd_str = f''' -cm_dir {cov_dir} -cm_name {self.cmd_args.case_name} -cm line+cond+fsm+tgl+branch+assert'''
        else:
            cov_cmd_str = ''
        self.src_tdls.update({'cmd':f'''{self.simv_path}{cov_cmd_str} {SimFlow._sim_base_cmd_str} {self.src_tdls['sim_opts']}'''.strip()})

    def MakefileGen(self):
        pre_str = '\n\t'.join(self.src_tdls['pre_sim']).strip()
        pos_str = '\n\t'.join(self.src_tdls['pos_sim']).strip()
        mult_lines = f"""
all: pre_sim sim pos_sim
pre_sim:
\t{pre_str}
sim:
\t{self.src_tdls['cmd']}
sim_no_wave:
\t{self.src_tdls['cmd'].replace('+FSDB','')}
sim_wave:
\t{self.src_tdls['cmd'].replace('+FSDB','')} +FSDB
pos_sim:
\t{pos_str}
verdi:
\tbsub -Is -XF -q normal verdi -simflow -simBin {self.simv_path} -ssf wave.vf &
verdi_vnc:
\tbsub -Is -q normal verdi -simflow -simBin {self.simv_path} -ssf wave.vf &
verdi_zwd:
\tbsub -Is -XF -q normal verdi -simflow -simBin {self.simv_path} -ssf wave.zwd &
verdi_qiwc:
\tbsub -Is -XF -q normal verdi -dbdir {self.src_tdls['comp_dir']}/simv.daidir -nologo -emulation --zebu.work {self.src_tdls['comp_dir']}/zcui.work/zebu.work --input qiwc.ztdb &
convert:
\tbsub -q zebu zSimzilla -i qiwc.ztdb --zwd wave.zwd -j 50 -z {self.src_tdls['comp_dir']}/zcui.work/zebu.work -c "bsub -Is -J zSimzilla -q normal"
"""
        mult_lines = re.sub(r'\$\{?_xrun_comp_dir_\}?',self.src_tdls['comp_dir'],mult_lines)
        with open(f'{self.src_tdls["sim_dir"]}/makefile','w',encoding='utf-8') as fp:
            fp.writelines(mult_lines)

    def FinialStatus(self):
        ra = ReportAnalysis(self.cmd_args,self.src_tdls)
        result_lists = ra()
        return result_lists[0]['status']

    def ZebuWaveConvert(self):
        if(os.getenv('ZEBU_SERVER')):
            if(self.runtime_args['wave_disconvert'] == False):
                cmd = f'''cd {self.src_tdls['sim_dir']} && make convert'''
                os.system(cmd)

    def __call__(self):
        try:
            self.GetSrcTdl()
            self.CleanForder()
            self.CreateFolder(self.src_tdls['sim_dir'])
            self.CreateJson(self.src_tdls,self.src_tdls['sim_dir'],'test_tdl.json')
            self.CreateSimCmd()
            self.CreateCmd()
            self.MakefileGen()
            cmd = f'''cd {self.src_tdls["sim_dir"]} && make all'''
            os.system(cmd)
            status = self.FinialStatus()
            self.ZebuWaveConvert()
            if(status != 'PASS'):
                if(self.runtime_args['mult_case'] == False):
                    exit(1)
                else:
                    if(self.runtime_args['rerun_enable'] == True and status == 'FAIL'):
                        os.system(cmd)
                        status = self.FinialStatus()
                        if(status != 'PASS'):
                            exit(1)
        except Exception as e:
            self.BeautifulPrint('error',traceback.format_exc().splitlines())
            exit(1)

if __name__ == '__main__':

    def build_main_args_directly(pass_data):
        if not pass_data:
            return Namespace()
        parser_meta = pass_data.get("meta",[])
        args_value = pass_data.get("val",{})
        #init dict from meta
        default_dict = {}
        for meta in parser_meta:
            dest = meta.get("dest")
            if not dest:
                continue
            default_dict[dest] = meta.get("def")  #like filelist_gen->False, filelists->[]
        #change default value to val
        final_dict = default_dict.copy()
        for key, value in args_value.items():
            if key in final_dict:  #overlap args from keep_keys
                final_dict[key] = value
        #build Namespace obj
        return Namespace(**final_dict)

    def dict_type(s):
        try:
            return json.loads(s)
        except ValueError:
            raise argparse.ArgumentTypeError(f'Invalid dictionary format : {s}')

    parser = argparse.ArgumentParser()
    #parser.add_argument('-d',dest='dict'       ,action='store'      ,type=dict_type,default={}    ,help='input dictionary')
    #parser.add_argument('-a',dest='args'       ,action='store'      ,type=dict_type,default={}    ,help='input cmd args')
    parser.add_argument('-n',dest='db_name'    ,action='store'      ,type=str      ,default=None  ,help='Specify data base name')
    parser.add_argument('-c',dest='case_name'  ,action='store'      ,type=str      ,default=None  ,help='Specify case name')
    parser.add_argument('-d',dest='tdl_path'   ,action='store'      ,type=str      ,default=None  ,help='Specify tdl json path')
    parser.add_argument('-l',dest='log_dir'    ,action='store'      ,type=str      ,default=None  ,help='Specify Log path')
    parser.add_argument('-i',dest='interactive',action='store_true'                ,default=False ,help='Interactive mode for lsf')
    args = parser.parse_args()

    #tdls = args.dict.copy()
    #args = build_main_args_directly(args.args)
    args.log_dir = args.tdl_path

    sf = SimFlow(args)
    sf()
