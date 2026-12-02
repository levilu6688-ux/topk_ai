#!/usr/bin/env python3
# -*-coding:UTF-8-*-
import argparse
import os
import time
import textwrap
import inspect
import json
import re
from argparse   import Namespace
from XrunObject import XrunObject
from GenFilelist import GenFilelist

class VcsFlow(XrunObject) :

    'Vcs Cmd'

    _vhdlan_base_cmd_str = 'vhdlan -full64 -nc -vhdl08 -q -l vhdlan.log -f filelist_vhdl.f'
    _vlogan_base_cmd_str = 'vlogan +v2k -nc -q -full64 -sverilog +libext+.v -l vlogan.log'
    _elab_base_cmd_str   = 'vcs -full64 -q -CFLAGS -DVCS -l vcs.log -notice +error+100 +vpi'

    def __init__(self,cmd_args):
        XrunObject.__init__(self,cmd_args)
        self.src_tdls     = {}
        self.runtime_args = {}
        self.cov_dir      = ''

    def GetSrcTdl(self):
        self.src_tdls     = self.GetJson(self.cmd_args.tdl_path,'tm_out_tdl_dicts.json')[self.cmd_args.db_name]['compile']
        self.runtime_args = self.GetJson(self.cmd_args.tdl_path,'runtime_args.json')

    def CleanForder(self):
        if(self.runtime_args['clean_comp_dir'] == True):
            os.system(f'''rm -rf {self.src_tdls['comp_dir']}''')

    def CreateFilelists(self):
        gf_dicts = {}
        if(self.runtime_args['filelists']):
            filelist_dir_list = []
            for item in self.runtime_args['filelists']:
                filelist_dir_list.append(f'{self.GetEnv("FILELIST_DIR")}/{item}')
        else:
            filelist_dir_list = [f'{self.GetEnv("FILELIST_DIR")}/asic.f']
        gf_dicts.update({'filelists':filelist_dir_list})
        gf_dicts.update({'outdir':self.src_tdls['comp_dir']})
        gf_dicts.update({'fdef_lists':self.src_tdls['fdef']})
        gf = GenFilelist(self.cmd_args,gf_dicts)
        if(self.runtime_args['sim_only'] == False or os.path.exists(f'''{self.src_tdls['comp_dir']}/simv''') == False):
            if(gf() == False):
                self.FinialStatus("FAIL")
                exit(1)
        tool = f'python3 {self.GetEnv("TOOLS_HOME")}/GenFilelist.py'
        return f'''{tool} -f {' '.join(filelist_dir_list)} -o {self.src_tdls["comp_dir"]}'''

    def CreateVhdlCmd(self):
        if(self.src_tdls['vhdl_opts']):
            vhdl_opts_str = ' '.join(self.src_tdls['vhdl_opts'])
            self.src_tdls['vhdl_opts'] = f'{VcsFlow._vhdlan_base_cmd_str} {vhdl_opts_str} &&'.strip()
            return True
        else:
            self.src_tdls['vhdl_opts'] = ''
            return False

    def CreateVlogCmd(self):
        if(self.src_tdls['vlog_opts']):
            vlog_opts_str = ' '.join(self.src_tdls['vlog_opts'])
            uvm_pkg_vlog_str = '' if('VCS_UVM_HOME' in os.environ) else f'{VcsFlow._vlogan_base_cmd_str} {vlog_opts_str} && '
            self.src_tdls['vlog_opts'] = f'{uvm_pkg_vlog_str}{VcsFlow._vlogan_base_cmd_str} {vlog_opts_str} -f filelist.f &&'
            return True
        else:
            self.src_tdls['vlog_opts'] = ''
            return False
        #self.CreateJson(self.src_tdls,None,"vlog_cmd.json")

    def CreateElabCmd(self,uum_mode):
        if(self.src_tdls['vcs_opts']):
            elab_opts_str = ' '.join(self.src_tdls['vcs_opts'])
            filelist_cmd = f' ' if(uum_mode) else ' -f filelist.f '
            if(self.runtime_args['coverage'] != None):
                self.cov_dir = f'''{self.GetEnv('OUTPUT_DIR')}/coverage/{self.runtime_args['coverage']}/cov_{self.src_tdls['data_base'].split('/')[-1]}_{self.runtime_args['current_time']}'''
                cov_dir = f'-cm_dir {self.cov_dir}'
                cm_log  = '-cm_log /dev/null'
                cm_opts = '-cm line+cond+fsm+tgl+branch+assert'
                cm_cmd  = f'{cm_opts} {cov_dir} {cm_log}'
                self.src_tdls['vcs_opts'] = f'{VcsFlow._elab_base_cmd_str}{filelist_cmd}{cm_cmd} {elab_opts_str}'.strip()
            else:
                self.src_tdls['vcs_opts'] = f'{VcsFlow._elab_base_cmd_str}{filelist_cmd}{elab_opts_str}'.strip()
        else:
            self.BeautifulPrint('error',[f'DB[{data_base_name}] Vcs opts can\'t be get. Please check TDL file'])
            return False
        #self.CreateJson(self.src_tdls,None,"vcs_cmd.json")
        return True

    def CreateCmd(self):
        self.src_tdls.update({'cmd':f'{self.src_tdls["vhdl_opts"]} {self.src_tdls["vlog_opts"]} {self.src_tdls["vcs_opts"]}'.strip()})

    def MakefileGen(self):
        pre_str = '\n\t'.join(self.src_tdls['pre_comp'])
        pos_str = '\n\t'.join(self.src_tdls['pos_comp'])
        gen_filelist_str = self.CreateFilelists()
        mult_lines = f"""
all: pre_comp comp pos_comp
zebu : pre_comp pos_comp
pre_comp:
\t{pre_str}
gen_filelist:
\t{gen_filelist_str}
comp:
\t{self.src_tdls['cmd']}
pos_comp:
\t{pos_str}
verdi:
\tbsub -Is -XF -q normal verdi -simflow -simBin simv &
verdi_f:
\tbsub -Is -XF -q normal verdi -f filelist_verdi.f -sv -uvm -top tb_top &
verdi_v:
\tbsub -Is -q normal verdi -simflow -simBin simv &
verdi_f_v:
\tbsub -Is -q normal verdi -f filelist_verdi.f -sv -uvm -top tb_top &
"""
        mult_lines = re.sub(r'\$\{?_xrun_comp_dir_\}?',self.src_tdls['comp_dir'],mult_lines)
        with open(f'{self.src_tdls["comp_dir"]}/makefile','w',encoding='utf-8') as fp:
            fp.writelines(mult_lines)

    def CovDBCp(self):
        if(self.runtime_args['coverage'] != None):
            part_lib_dir = f'{self.cov_dir}.vdb/partitionlib/verilog'
            if(os.path.exists(part_lib_dir)):
                cmd = f'rm -rf {part_lib_dir}/*'
                os.system(cmd)
                vdb_dir = f'''{self.src_tdls['comp_dir']}/partitionlib'''
                forlder_lists = os.listdir(vdb_dir)
                for folder in forlder_lists:
                    src_dir = f'{vdb_dir}/{folder}/simv.vdb'
                    if(os.path.exists(src_dir)):
                        cmd = f'cp {src_dir} {part_lib_dir}/{folder}.vdb -a'
                        self.log.info(cmd)
                        os.system(cmd)

    def StatusCheck(self):
        path = f'''{self.src_tdls["comp_dir"]}/status'''
        if(os.path.exists(path)):
            os.system(f'rm -rf {path}')

    def FinialStatus(self,status):
        path = f'''{self.src_tdls["comp_dir"]}/status'''
        while(1):
            if(os.path.exists(path) == False):
                break
            else:
                time.sleep(2)
        with open(path,'w',encoding='utf-8') as fp:
            fp.writelines([status])

    def __call__(self):
        self.GetSrcTdl()
        self.CleanForder()
        self.CreateFolder(self.src_tdls['comp_dir'])
        vlhd_cmd = self.CreateVhdlCmd()
        vlog_cmd = self.CreateVlogCmd()
        if(self.CreateElabCmd(vlhd_cmd or vlog_cmd) == False):
            exit(1)
        self.CreateCmd()
        self.MakefileGen()
        if(self.runtime_args['filelist_gen'] == True):
            exit(0)
        cmd = ''
        if(self.cmd_args.zebu_sim == False):
            if(self.runtime_args['sim_only'] == True):
                if(os.path.exists(f'''{self.src_tdls['comp_dir']}/simv''')):
                    if(self.src_tdls['pos_comp']):
                        cmd = f'''cd {self.src_tdls["comp_dir"]} && make pos_comp'''
                    else:
                        cmd = f'''cd {self.src_tdls["comp_dir"]} && make all'''
            else:
                cmd = f'''cd {self.src_tdls["comp_dir"]} && make all'''
        else:
            cmd = f'''cd {self.src_tdls["comp_dir"]} && make zebu'''
        if(cmd):
            self.StatusCheck()
            res = os.system(cmd)
            if(res):
                self.FinialStatus("FAIL")
                exit(res)
            else:
                self.CovDBCp()
                self.FinialStatus("PASS")
                exit(0)

if __name__ == '__main__':

    def build_main_args_directly(pass_data):
        if not pass_data:
            return Namespace()
        parser_meta = pass_data.get("meta", [])
        args_value = pass_data.get("val", {})
        #init dict from meta
        default_dict = {}
        for meta in parser_meta:
            dest = meta.get("dest")
            if not dest:
                continue
            default_dict[dest] = meta.get("def")  # like filelist_gen->False, filelists->[]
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
    parser.add_argument('-d',dest='tdl_path'   ,action='store'      ,type=str      ,default=None  ,help='Specify tdl json path')
    parser.add_argument('-l',dest='log_dir'    ,action='store'      ,type=str      ,default=None  ,help='Specify Log path')
    parser.add_argument('-zs',dest='zebu_sim'  ,action='store_true'                ,default=False ,help='Zebu vcs compile and sim')
    args = parser.parse_args()

    #tdls = args.dict.copy()
    #args = build_main_args_directly(args.args)
    args.log_dir = args.tdl_path

    vf = VcsFlow(args)
    vf()
