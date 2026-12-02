#!/usr/bin/env python3
# -*-coding:UTF-8-*-
import argparse
import os
import re
import filecmp
from DefContentEx import DefContentEx

class GenFilelist(DefContentEx) :

    'Extract file list to compile cmd_line_opts{}'

    def __init__(self,args,dicts = {}):
        DefContentEx.__init__(self,args)
        if(dicts):
            self.filelists        = dicts['filelists']
            self.outdir           = dicts['outdir']
            self.fdef_lists       = [macro for item in dicts['fdef_lists'] for macro in item.split()]
        else:
            self.filelists        = args.filelists
            self.outdir           = args.outdir
            self.fdef_lists       = args.fdef_lists
        self.incdir_list          = []
        self.v_list               = []
        self.y_list               = []
        self.content_vhdl_list    = []
        self.content_sv_list      = []
        self.warning_list         = []
        self.deps_net             = []
        self.all_basename_lists   = []
        self.all_file_lists       = []
        self.all_dir_lists        = []

    def ChangeEnvVars(self,line):
        pattern = r'\$\{?(\w+)\}?'
        vars_found = re.findall(pattern,line)
        for item in vars_found:
            res = self.GetEnv(item)
            if(res == False):
                return False
            line = line.replace(item,res)
        pattern = r'\$|\{|\}'
        line = re.sub(pattern,'',line)
        return line

    def DelDuplicateAndSplitInfo(self,src_file_path,prefix,file_dir):
        indx = 0
        if(prefix != '+incdir+'):
            if(os.path.isfile(file_dir)):
                base_name = os.path.basename(file_dir)
                try:
                    indx = self.all_basename_lists.index(base_name)
                    if(filecmp.cmp(self.all_file_lists[indx],file_dir,False) == False):
                        self.BeautifulPrint('error',[f'The Same Name But Different Contents',f'Src File : {src_file_path}',f'1st : {self.all_file_lists[indx]}',f'2nd : {file_dir}'])
                        return False
                    else:
                        self.log.warning(f'duplicate file : {file_dir}')
                        self.warning_list.append(f'Duplicate File: {file_dir}\n')
                        return True
                except:
                    if(prefix != '-f'):
                        self.all_basename_lists.append(base_name)
                        self.all_file_lists.append(file_dir)
            if(prefix == '-f'):
                self.set_base_info(file_dir,self.fdef_lists)
                if(DefContentEx.__call__(self) == False):
                    return False
                one_file_contents,one_file_contents_indx = self.GetResultContentsAndIndex()
                if(self.ExpandFilelist(file_dir,one_file_contents) == False):
                    return False
            elif(prefix == '-y'):
                self.y_list.append(f'{prefix} {file_dir}\n')
                self.content_sv_list.append(f'{prefix} {file_dir}\n')
            elif(prefix == '-v'):
                self.v_list.append(f'{prefix} {file_dir}\n')
                self.content_sv_list.append(f'{prefix} {file_dir}\n')
            else:
                endfix = os.path.splitext(file_dir)[-1]
                if(endfix == '.vhd'):
                    self.content_vhdl_list.append(f'{file_dir}\n')
                else:
                    self.content_sv_list.append(f'{file_dir}\n')
        else:
            if(file_dir in self.all_dir_lists):
                self.warning_list.append(f'Duplicate Dir : {file_dir}\n')
            else:
                self.all_dir_lists.append(file_dir)
                self.incdir_list.append(f'{prefix}{file_dir}\n')
                self.content_sv_list.append(f'{prefix}{file_dir}\n')
        return True

    def ExpandFilelist(self,src_file_path,one_file_contents):
        for item in one_file_contents:
            if(item.startswith('#') == True or item.startswith('//') == True or item == ''):
                continue
            line = self.ChangeEnvVars(item)
            if(line == False):
                return False
            self.deps_net.append(f'{src_file_path} : {line}\n')
            pattern = r'(\+incdir\+|-v|-y|-f|\+define\+|\+libext\+)\s*(.*)'
            vars_found = re.findall(pattern,line)
            if(vars_found):
                (prefix,file_dir) = vars_found[0]
            else:
                (prefix,file_dir) = ('',line)
            if(prefix in ['+define+','+libext+']):
                self.content_sv_list.append(f'{line}\n')
            else:
                if(os.path.exists(file_dir) == False):
                    self.BeautifulPrint('error',[f'{file_dir} dose not exist! Please check src file : {src_file_path}'])
                    return False
                if(self.DelDuplicateAndSplitInfo(src_file_path,prefix,file_dir) == False):
                    return False
        return True

    def ExpandFilelistWrap(self):
        for indx in range(len(self.filelists)):
            self.set_base_info(self.filelists[indx],self.fdef_lists)
            if(DefContentEx.__call__(self) == False):
                return False
            one_file_contents,one_file_contents_indx = self.GetResultContentsAndIndex()
            if(self.ExpandFilelist(os.path.abspath(self.filelists[indx]),one_file_contents) == False):
                return False
        return True

    def WriteFilelist(self) :
        output_file_dir = f'{self.outdir}/filelist.f'
        self.log.info(f'Start to write {output_file_dir}')
        with open (output_file_dir,'w+') as fpt :
            fpt.writelines(self.content_sv_list)
        output_file_dir = f'{self.outdir}/filelist_verdi.f'
        self.log.info(f'Start to write {output_file_dir}')
        with open (output_file_dir,'w+') as fpt :
            fpt.write('define.v\n')
            fpt.writelines(self.content_sv_list)
        if(self.content_vhdl_list):
            output_file_dir = f'{self.outdir}/filelist_vhdl.f'
            self.log.info(f'Start to write {output_file_dir}')
            with open (output_file_dir,'w') as fpt :
                fpt.writelines(self.content_vhdl_list)
        output_file_dir = f'{self.outdir}/filelist_depend_net.rep'
        self.log.info(f'Start to write {output_file_dir}')
        with open (output_file_dir,'w') as fpt :
            fpt.writelines(self.deps_net)
        output_file_dir = f'{self.outdir}/filelist_warning.rep'
        self.log.info(f'Start to write {output_file_dir}')
        with open (output_file_dir,'w') as fpt :
            fpt.writelines(self.warning_list)

    def Debug(self):
        output_file_dir = f'{self.outdir}/v.f'
        self.log.info(f'Start to write {output_file_dir}')
        with open (output_file_dir,'w+') as fpt :
            fpt.writelines(self.v_list)
        output_file_dir = f'{self.outdir}/y.f'
        self.log.info(f'Start to write {output_file_dir}')
        with open (output_file_dir,'w+') as fpt :
            fpt.writelines(self.y_list)
        output_file_dir = f'{self.outdir}/incdir.f'
        self.log.info(f'Start to write {output_file_dir}')
        with open (output_file_dir,'w+') as fpt :
            fpt.writelines(self.incdir_list)

    def __call__(self):
        self.ServerCheck()
        if(os.path.exists(self.outdir) == False):
            self.BeautifulPrint('error',[f'{self.outdir} does not exist!'])
            return False
        self.outdir = os.path.abspath(self.outdir)
        result = self.ExpandFilelistWrap()
        self.Debug()
        self.WriteFilelist()
        if(result == True):
            return True
        else:
            return False

if __name__ == '__main__' :

    parser = argparse.ArgumentParser()
    parser.add_argument('-f' ,dest='filelists'  ,action="store",type=str,nargs='+',default=[],help="Specify filename");
    parser.add_argument('-o' ,dest='outdir'     ,action="store",type=str          ,default='',help="Specify output dir");
    parser.add_argument('-fd',dest='fdef_lists' ,action="store",type=str,nargs='+',default=[],help="Specify define args");
    args = parser.parse_args();

    el = GenFilelist(args)
    if(el() == False):
        exit(1)
    os.system(f'rm -rf {el.log_full_path}')
