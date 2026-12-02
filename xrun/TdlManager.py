#!/usr/bin/env python3
#-*-coding:UTF-8-*-
import argparse
import os
import copy
import random
from DefContentEx import DefContentEx

class TdlManager(DefContentEx):

    'Creat Test description!'

    case_valid_rules                      = ['test','template']
    opt_valid_rules                       = ['+vhdl_opts','+vlog_opts','+vcs_opts','+sim_opts','+pre_comp','+pos_comp','+pre_sim','+pos_sim','+data_base','+seed','+rt','+fdef','`ifdef','`ifndef','`else','`elsif','`endif','+dummy_log']
    comp_phase_args_lists                 = ['extends_name','pre_comp','pos_comp','data_base','vhdl_opts','vlog_opts','vcs_opts','fdef','comp_dir']
    sim_phase_args_lists                  = ['file_url','rt','seed','pre_sim','pos_sim','sim_opts','dummy_log','sim_dir']
    opts_def_sort_rules                   = ['vhdl_opts','vlog_opts','vcs_opts','pre_comp','pos_comp']
    tdl_need_merge_opts_lists             = ['vhdl_opts','vlog_opts','vcs_opts','sim_opts','dummy_log','fdef']
    tdl_need_merge_bottom2top_opts_lists  = ['pre_comp','pos_comp','pre_sim','pos_sim']
    tdl_need_merge_top2buttom_opts_lists  = ['data_base','rt','seed']

    def_opts        = {}
    comp_args_dicts = {}

    def __init__(self,tdl_default_path,base_run_path,cmd_args):
        DefContentEx.__init__(self,cmd_args)
        self.tdl_default_path  = tdl_default_path
        self.base_run_path     = base_run_path
        self.test_names        = cmd_args.test_names
        self.specify_tdl_paths = []
        self.cmdline_dicts     = {'vhdl_opts':cmd_args.vhdl_opts,'vlog_opts':cmd_args.vlog_opts,'vcs_opts':cmd_args.vcs_opts,'sim_opts':cmd_args.sim_opts,'fdef':cmd_args.fdef_lists}
        self.rslt_tdl_dict     = {}

    def CheckRules(self,file_path,file_contents) :
        start_cnt       = 0
        end_cnt         = 0
        case_start_flag = 0
        for indx in range(0,len(file_contents)):
            line_lists = file_contents[indx].strip().split()
            if(len(line_lists)>0) :
                if(line_lists[0] in TdlManager.case_valid_rules) :
                    if(line_lists[-1][-1] != '{'):
                        self.BeautifulPrint('error',[f'{os.path.abspath(file_path)} line({indx+1}) Syntax Error expect "{{" '])
                        return False
                    else :
                        case_start_flag = 1
                        start_cnt = start_cnt + 1
                    if(len(line_lists) > 3):
                        if(line_lists[2] != 'extends'):
                            self.BeautifulPrint('error',[f'{os.path.abspath(file_path)} line({indx+1}) Syntax Error,please check keyword ({line_lists[2]}) or invalid format'])
                            return False
                elif(line_lists[0] == '}'):
                    end_cnt = end_cnt + 1
                    case_start_flag = 0
                else:
                    if(line_lists[0] not in TdlManager.opt_valid_rules):
                        self.BeautifulPrint('error',[f'{os.path.abspath(file_path)} line({indx+1}) Syntax Error',f'{line_lists[0]} is not valid tdl args'])
                        return False
                    if(case_start_flag == 0):
                        self.BeautifulPrint('error',[f'{os.path.abspath(file_path)} line({indx+1}) Syntax Error',f'{file_contents[indx].strip()} is not in test description'])
                        return False
        if(start_cnt != end_cnt):
            self.BeautifulPrint('error',[f'Syntax Error tdl {{ }} not match',f'please check {os.path.abspath(file_path)}'])
            return False
        return True

    def GetDefaultTdlFile(self):
        all_tdl_paths     = []
        all_tdl_names     = []
        specify_tdl_paths = []
        specify_tdl_names = []
        if(not os.path.isdir(self.tdl_default_path)):
            self.log.error(
                f'''{os.path.abspath(self.tdl_default_path)} doesn't exist or is not a directory!'''
            )
            return False

        for root,subdirs,subfiles in os.walk(self.tdl_default_path):
            subdirs.sort()
            for subfile in sorted(subfiles):
                if(os.path.splitext(subfile)[1] == '.tdl'):
                    all_tdl_names.append(subfile)
                    all_tdl_paths.append(os.path.abspath(f'{root}/{subfile}'))
        if(self.cmd_args.tdl_names):
            for tdl_name in self.cmd_args.tdl_names:
                if(tdl_name in all_tdl_names):
                    indx = all_tdl_names.index(tdl_name)
                    specify_tdl_names.append(tdl_name)
                    specify_tdl_paths.append(all_tdl_paths[indx])
                    self.log.info(f'Get Tdl Files : {all_tdl_paths[indx]}')
                else:
                    self.BeautifulPrint('error',[f'{tdl_name} specified dosen\'t exists!'])
                    return False
        else:
            specify_tdl_names = all_tdl_names
            specify_tdl_paths = all_tdl_paths
        if(self.cmd_args.exclude_tdl_names):
            exclude_set = set(self.cmd_args.exclude_tdl_names)
            specify_set = set(specify_tdl_names)
            missing_items = exclude_set - specify_set
            if(missing_items):
                self.BeautifulPrint('error',[f'''-ext args not in specified TDL names: {sorted(missing_items)}'''])
                return False
            indx_lists = [indx for indx,name in enumerate(specify_tdl_names) if name not in exclude_set]
            specify_tdl_paths = [specify_tdl_paths[indx] for indx in indx_lists]
        return specify_tdl_paths

    def GetAllFileDetails(self,tdl_paths):
        rslt_dict = {}
        for tdl_path_item in tdl_paths:
            self.log.info(f'Get Tdl Contents : {tdl_path_item}')
            self.set_base_info(tdl_path_item,self.cmd_args.tdef_lists)
            if(DefContentEx.__call__(self) == False):
                return False
            one_file_contents,one_file_contents_indx = self.GetResultContentsAndIndex()
            if(self.CheckRules(tdl_path_item,one_file_contents) == False):
                return False
            rslt_dict.update({os.path.abspath(tdl_path_item):one_file_contents})
        return rslt_dict

    def OptsAndContentSplit(self,src_list):
        return src_list[0][1:], ' '.join(src_list[1:]).strip() #del (+) symbol

    def CreatTdlDictDetails(self,src_contents_dict) :
        tdl_dict = {}
        for path,value in src_contents_dict.items():
            self.log.info(f'Create {path} Tdl Details to Dictionary')
            for item in value:
                if(item.strip()[-1] == '{'):
                    item = item.strip()[0:-1]
                content_lists = item.strip().split()
                if(content_lists[0] in TdlManager.case_valid_rules):
                    test_name = content_lists[1]
                    if(test_name in tdl_dict):
                        self.BeautifulPrint('error',[f'Tdl Error. Has same test name : {test_name}',f'Please check {path} and {tdl_dict[test_name]["file_url"]}'])
                        return False
                    tdl_dict.update({test_name:{}})
                    extends_name = content_lists[3] if('extends' in content_lists) else False
                    if(extends_name == test_name):
                        self.BeautifulPrint('error',[f'Tdl Error. {test_name} can\'t extends self',f'Please check {path}'])
                        return False
                    tdl_dict[test_name].update({'extends_name':extends_name})
                    tdl_dict[test_name].update({'test_type':content_lists[0]})
                    tdl_dict[test_name].update({'has_merge':False})
                    tdl_dict[test_name].update({'file_url':path})
                    for opts in TdlManager.tdl_need_merge_bottom2top_opts_lists+TdlManager.tdl_need_merge_top2buttom_opts_lists+TdlManager.tdl_need_merge_opts_lists:
                        tdl_dict[test_name].update({opts:[]})
                elif(content_lists[-1] == '}'):
                    continue
                else:
                    opts,contents = self.OptsAndContentSplit(content_lists)
                    tdl_dict[test_name][opts].append(contents)
        return tdl_dict

    def ExpandTdlAndGetTestName(self,src_tdl):
        dst_tdl = {}
        test_names = []
        if(self.cmd_args.regress_times != None):
            for k in src_tdl:
                if(src_tdl[k]['test_type'] == 'test'):
                    src_tdl[k]['rt'] = [self.cmd_args.regress_times]
        for k in src_tdl:
            if(src_tdl[k]['test_type'] == 'test'):
                if(src_tdl[k]['rt']):
                    size = int(src_tdl[k]['rt'][0])
                    for indx in range(0,size):
                        k_t = f'{k}_{indx}'
                        dst_tdl.update({k_t:src_tdl[k]})
                        if(k_t in self.test_names or k in self.test_names or not self.test_names):
                            test_names.append(k_t)
                else:
                    dst_tdl.update({k:src_tdl[k]})
                    if(self.test_names):
                        if(k in self.test_names):
                            test_names.append(k)
                    else:
                        test_names.append(k)
            else:
                dst_tdl.update({k:src_tdl[k]})
        return dst_tdl,test_names

    def SpecifyTdlDetails(self,test_names,tdl_dicts):
        spec_test_dict = {}
        out_tdl_dicts  = {}
        self.log.info('Pick Out All Tdl Details in Dictionary')
        for one_tdl_dict in tdl_dicts:
            if(tdl_dicts[one_tdl_dict]['test_type'] == 'test'):
                out_tdl_dicts.update({one_tdl_dict:tdl_dicts[one_tdl_dict]})
        if(len(list(out_tdl_dicts.keys()))):
            return out_tdl_dicts
        else:
            self.log.error('Has no case. Please check TDL')
            return False

    def MergeSeqList(self,front_list,last_list):
        sort_list = []
        if(type(front_list) == list):
            for indx in range(len(front_list)):
                sort_list.append(front_list[indx])
        else:
            sort_list.append(front_list)
        if(type(last_list) == list):
            for indx in range(len(last_list)):
                sort_list.append(last_list[indx])
        else:
            sort_list.append(last_list)
        return sort_list

    def MergeConfig(self,test_name,test_dict,all_test_dict):
        result_dict = copy.deepcopy(test_dict)
        if(test_dict['extends_name'] != False):
            father_dict = all_test_dict.get(test_dict['extends_name'])
            if(father_dict == None):
                self.BeautifulPrint('error',[
                    f'''Can't find parents {test_dict["extends_name"]} in {test_name}''',
                    f'''please check {test_name}, {test_dict["file_url"]}'''
                ])
                return False
            else:
                #print(f'111 grandpa={father_dict["extends_name"]} father_merge={father_dict["has_merge"]}')
                if(father_dict['extends_name'] == False):
                    need_merged_dict = father_dict
                else:
                    if(father_dict['has_merge'] == True):
                        need_merged_dict = father_dict
                    else:
                        need_merged_dict = self.MergeConfig(test_dict['extends_name'],father_dict,all_test_dict)
                        if(need_merged_dict == False):
                            return False
                for opts in TdlManager.tdl_need_merge_opts_lists:
                    result_dict[opts] = need_merged_dict[opts] + test_dict[opts]
                for opts in TdlManager.tdl_need_merge_bottom2top_opts_lists:
                    result_dict[opts] = self.MergeSeqList(need_merged_dict[opts],test_dict[opts])
                for opts in TdlManager.tdl_need_merge_top2buttom_opts_lists:
                    temp_list = self.MergeSeqList(test_dict[opts],need_merged_dict[opts])
                    result_dict[opts] = temp_list[0] if(len(temp_list)) else None
        result_dict['has_merge'] = True
        all_test_dict[test_name] = result_dict
        return result_dict

    def WaveCfg(self,test_tdl):
        if(self.cmd_args.wave_force):
            test_tdl['sim_opts'].append('+FSDB')
        else:
            if(len(self.test_names) == 1 and self.cmd_args.wave_en):
                test_tdl['sim_opts'].append('+FSDB')
        if(self.cmd_args.start_time):
            test_tdl['sim_opts'].append(f'+FSDBSTARTTIME={self.cmd_args.start_time}')
        if(self.cmd_args.end_time):
            test_tdl['sim_opts'].append(f'+FSDBSTOPTIME={self.cmd_args.end_time}')

    def MergeCmdLine(self,src_dicts):
        for opts in TdlManager.tdl_need_merge_opts_lists:
            if(opts != 'dummy_log'):
                src_dicts[opts] = self.cmdline_dicts[opts]+src_dicts[opts]

    def GenPathOpts(self,test_name,src_dicts):
        if(self.cmd_args.db_root_dir == None):
            db_base_dir = self.base_run_path
        else:
            db_base_dir = f'{self.base_run_path}/{"/".join(self.cmd_args.db_root_dir.strip().strip("/").split("/"))}'
        src_dicts.update({'comp_dir':f'{db_base_dir}/{src_dicts["data_base"]}/compile'})
        if(self.cmd_args.sim_root_dir == None):
            sim_base_dir = f'sim'
        else:
            sim_base_dir = self.cmd_args.sim_root_dir
        src_dicts.update({'sim_dir':f'{db_base_dir}/{src_dicts["data_base"]}/{sim_base_dir}/{test_name}'})

    def SeedControler(self,src_dict):
        if(self.cmd_args.seed):
            src_dict['seed'] = self.cmd_args.seed
        elif(self.cmd_args.last_seed):
            test_tdl_dir = f'''{src_dict['sim_dir']}/test_tdl.json'''
            if(os.path.exists(test_tdl_dir)):
                last_tdl_dicts = self.GetJson(src_dict['sim_dir'])
                src_dict['seed'] = last_tdl_dicts['seed']
            else:
                src_dict['seed'] = str(random.randint(0,1048576))
        else:
            src_dict['seed'] = str(random.randint(0,1048576))
        return src_dict

    def GetCompPhaseArgs(self,src_dict):
        dst_dict = {}
        for arg in TdlManager.comp_phase_args_lists:
            dst_dict.update({arg:src_dict[arg]})
        return dst_dict

    def GetSimPhaseArgs(self,src_dict):
        dst_dict = {}
        for arg in TdlManager.sim_phase_args_lists:
            dst_dict.update({arg:src_dict[arg]})
        return dst_dict

    def GenGroupTestByDatabase(self,test_name,src_dict):
        group_key = f'{src_dict["data_base"]}'
        sim_phase_args_dict = self.GetSimPhaseArgs(src_dict)
        if(group_key in self.rslt_tdl_dict):
            self.rslt_tdl_dict[group_key]['sim'].update({test_name:sim_phase_args_dict})
        else:
            comp_phase_args_dict = self.GetCompPhaseArgs(src_dict)
            self.rslt_tdl_dict.update({group_key:{'compile':comp_phase_args_dict}})
            self.rslt_tdl_dict[group_key].update({'sim':{test_name:sim_phase_args_dict}})

    def Deoverlap(self,src_lists):
        def_parts = []
        oth_parts = []
        for item in src_lists:
            if('+define+' in item):
                sub_list = item.split()
                for sub_item in sub_list:
                    if(sub_item.startswith('+define+')):
                        temp = sub_item[1:].split('+')
                        def_parts = def_parts + temp[1:]
                    else:
                        oth_parts.append(sub_item)
            else:
                oth_parts.append(item)
        def_parts = [f'+define+{item}' for item in def_parts]
        rslt_list = def_parts + oth_parts
        if(len(rslt_list)):
            deoverlap_list = list(set(rslt_list))
            deoverlap_list.sort(key=rslt_list.index)
            return deoverlap_list[:len(def_parts)],deoverlap_list
        else:
            return [],[]

    def CheckArgsUnifyAndGetDef(self,data_base,test_name,opts,src_list,def_extract_list):
        if(data_base in TdlManager.comp_args_dicts):
            if(opts in TdlManager.comp_args_dicts[data_base]):
                if(src_list != TdlManager.comp_args_dicts[data_base][opts]):
                    self.BeautifulPrint('error',[f'Data Base({data_base}) compile args({opts}) not same! Current Test Name : {test_name}'])
                    self.BeautifulPrint('error',[f'Current Args : {src_list}',f'Common  Args : {TdlManager.comp_args_dicts[data_base][opts]}'])
                    return False
            else:
                TdlManager.comp_args_dicts[data_base].update({opts:src_list})
                TdlManager.def_opts[data_base].update({opts:def_extract_list})
        else:
            TdlManager.comp_args_dicts.update({data_base:{opts:src_list}})
            TdlManager.def_opts.update({data_base:{opts:def_extract_list}})
        return True

    def DeoverlapWrap(self,test_name,src_dicts):
        for opts in TdlManager.opts_def_sort_rules:
            def_extract_list,src_dicts[opts] = self.Deoverlap(src_dicts[opts])
            if(self.CheckArgsUnifyAndGetDef(src_dicts['data_base'],test_name,opts,src_dicts[opts],def_extract_list) == False):
                return False
        return True

    def PrintAllTestName(self):
        if(self.cmd_args.list_test_names == True):
            case_lists = []
            print()
            string = '{:<50}{:<50}{:<100}'.format('Tdl Path','Data Base','Case Name')
            print(string)
            case_lists.append(string+'\n')
            for db,all_tdl in self.rslt_tdl_dict.items():
                for case,info in all_tdl['sim'].items():
                    string = '{:<50}{:<50}{:<100}'.format(os.path.basename(info['file_url']),db,case)
                    print(string)
                    case_lists.append(string+'\n')
            with open('test_name_list','w') as fp:
                fp.writelines(case_lists)
            self.DelLog()
            exit()

    def GetCompArgs():
        return TdlManager.comp_args_dicts

    def GetDefArgs():
        for db,opts_dict in TdlManager.def_opts.items():
            for opts,defs_list in opts_dict.items():
                for indx in range(len(defs_list)):
                    TdlManager.def_opts[db][opts][indx] = defs_list[indx].replace('+define+','`define ').replace('=',' ')
        return TdlManager.def_opts

    def SpecifyDbForSim(self):
        if(self.cmd_args.db_sim):
            temp_rslt_tdl_dict = {}
            for db_name in self.cmd_args.db_sim:
                if(db_name in self.rslt_tdl_dict):
                    temp_rslt_tdl_dict.update({db_name:self.rslt_tdl_dict[db_name]})
                else:
                    info = [f'''DB:[{db_name}] can't match the currently expanded TDLs!''',f'Please check if the specified case is in the specified DB[{db_name}]',f'The following are the TDLs specified by the user']+self.specify_tdl_paths
                    self.BeautifulPrint('error',info)
                    return False
            self.rslt_tdl_dict = temp_rslt_tdl_dict

    def GenRuntimeArgs(self):
        case_num = 0
        for db in self.rslt_tdl_dict:
            case_num = case_num + len(self.rslt_tdl_dict[db]['sim'].keys())
        for db in self.rslt_tdl_dict:
            runtime_args = {}
            runtime_args.update({'current_time':self.current_time})
            runtime_args.update({'filelists':self.cmd_args.filelists})
            runtime_args.update({'filelist_gen':self.cmd_args.filelist_gen})
            runtime_args.update({'clean_comp_dir':self.cmd_args.clean_comp_dir})
            runtime_args.update({'coverage':self.cmd_args.coverage})
            runtime_args.update({'sim_only':self.cmd_args.sim_only})
            runtime_args.update({'rerun_enable':self.cmd_args.rerun_enable})
            runtime_args.update({'rm_sim_folder':self.cmd_args.rm_sim_folder})
            runtime_args.update({'mult_case':case_num>1})
            runtime_args.update({'wave_disconvert':True if(self.cmd_args.wave_disconvert) else False if(self.cmd_args.wave_en) else True})
            self.CreateJson(runtime_args,self.GetTmpForder(),'runtime_args.json')
            if(self.cmd_args.db_root_dir != None):
                self.rslt_tdl_dict[db]['compile']['data_base'] = f'''{self.cmd_args.db_root_dir}/{self.rslt_tdl_dict[db]['compile']['data_base']}'''

    def __call__(self):
        self.specify_tdl_paths = self.GetDefaultTdlFile()
        if(self.specify_tdl_paths == False):
            return False
        #cmdline_opts = self.CmdLineOpts2TdlFormatWrap()
        tdl_contents_dict = self.GetAllFileDetails(self.specify_tdl_paths)
        if(tdl_contents_dict == False):
            return False
        all_tdl_dict = self.CreatTdlDictDetails(tdl_contents_dict)
        if(all_tdl_dict == False):
            return False
        all_tdl_dict,self.test_names = self.ExpandTdlAndGetTestName(all_tdl_dict)
        if(self.cmd_args.last_seed and self.cmd_args.seed):
            self.BeautifulPrint('debug',[f'-ls and -s are specified at the same time, ignore -ls'])
        elif(self.cmd_args.last_seed):
            self.BeautifulPrint('debug',[f'Last Seed Has Been Used'])
        elif(self.cmd_args.seed):
            self.BeautifulPrint('debug',[f'Seed Has Been Specified'])
        for test_name in self.test_names:
            if test_name in all_tdl_dict:
                test_tdl = self.MergeConfig(test_name,all_tdl_dict[test_name],all_tdl_dict)
                if(test_tdl == False):
                    return False
                self.WaveCfg(test_tdl)
                if(self.DeoverlapWrap(test_name,test_tdl) == False):
                    return False
                self.MergeCmdLine(test_tdl)
                self.GenPathOpts(test_name,test_tdl)
                test_tdl = self.SeedControler(test_tdl)
                #self.CreateJson(test_tdl,None,'test_tdl.json')
                self.GenGroupTestByDatabase(test_name,test_tdl)
            else:
                self.BeautifulPrint('error',[f'There is no test to match, Current test name : {test_name}'])
                return False
        self.SpecifyDbForSim()
        self.GenRuntimeArgs()
        return self.rslt_tdl_dict

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument("-f",dest="tdl_paths"  ,action="store",type=str,help="Specify tdl file")
    parser.add_argument("-t",dest="test_names" ,action="store",type=str,help="Specify test case tdl path or file")
    parser.add_argument("-o",dest="out_tdl_dir",action="store",type=str,help="Specify out tdl direction")
    args = parser.parse_args()
