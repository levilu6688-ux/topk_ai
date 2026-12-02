#!/usr/bin/env python3
#-*-coding:UTF-8-*-
from optparse import OptionParser
import os
import json
import shutil
import random
import subprocess as sp
from Logger import Logger

class PrePosCompile(object) :

    'Vcs pretreatment! Include Create/Remove compile folder. cmd_line_opts{-c}'

    def __init__(self,log,tdl_paths,src_key,src_tdl_dicts,cmd_line_opts,post_comp_flag=False):
        self.log            = log
        self.tdl_paths      = tdl_paths
        self.src_key        = src_key
        self.src_tdl_dicts  = src_tdl_dicts
        self.cmd_line_opts  = cmd_line_opts
        self.post_comp_flag = post_comp_flag

    def GetSrcTdlDict(self,src_tdl_path,src_tdl_dicts):
        if(src_tdl_path == None):
            self.log.logger.info('Get Src Tdl Dict')
            return src_tdl_dicts
        else:
            with open(src_tdl_path,'r') as fp:
                json_src_tdl_dicts = json.load(fp)
            return json_src_tdl_dicts

    def CreateCompileFolder(self,forder_url,cmd_line_opts):
        if(os.path.exists(forder_url)):
            if(cmd_line_opts['c'] == None):
                self.log.logger.info('%s has existed without creation' %(forder_url))
            else:
                self.log.logger.info('-c args assigned ! %s deleted' %(forder_url))
                try:
                    shutil.rmtree(forder_url)
                except:
                    self.log.logger.error('%s has files opened' %(forder_url))
                    return False
                self.log.logger.info('Recreate %s' %(forder_url))
                os.makedirs(forder_url)
        else:
            self.log.logger.info('Create %s for compile' %(forder_url))
            os.makedirs(forder_url)
        return True

    def Pretreatment(self,folder_url,src_tdl_dicts):
        if(self.post_comp_flag == True):
            cmd_list = src_tdl_dicts['__pos_comp__']
            str_suffix = 'Post Compile '
        else:
            cmd_list = src_tdl_dicts['__pre_comp__']
            str_suffix = 'Pre Compile '
        common_cmd = 'cd '+folder_url + ' && '
        #for cmd_indx in range(len(cmd_list)-1,-1,-1):
        #    cmd_list[cmd_indx] = common_cmd + cmd_list[cmd_indx]
        #    self.log.logger.info('%s(%s) Cmd : %s' %(str_suffix,folder_url.split('/')[-1],cmd_list[cmd_indx]))
        #    if(os.system(cmd_list[cmd_indx])):
        #        self.log.logger.error('Flow Error! %s%s : +pos_comp executes error!' %(str_suffix,cmd_list[cmd_indx]))
        #        return False
        for cmd in cmd_list:
            cmd = common_cmd + cmd
            self.log.logger.info('%s(%s) Cmd : %s' %(str_suffix,folder_url.split('/')[-1],cmd))
            pc = sp.Popen(cmd,shell=True,stdout=sp.PIPE,stderr=sp.STDOUT)
            returncode = pc.poll()
            while returncode is None:
                res = pc.stdout.readline().strip()
                if(res.decode('utf-8') != ''):
                    self.log.logger.debug(' %s ' %res.decode('utf-8').strip())  #remove print b'...'
                returncode = pc.poll()
            if(returncode != 0):
                self.log.logger.error('Flow Error! %s : %s executes error!' %(str_suffix,cmd))
                return False
        return True

    def DecompressFile(self,src_tdl_dicts):
        if(self.cmd_line_opts['tar'] == True):
            tar_suffix = ['.tar','.tar.gz','.gz']
            test_value = src_tdl_dicts.values()
            file_name_lists = os.listdir('./')
            for atom in file_name_lists:
                file_abs_path = os.path.abspath(atom)
                if(os.path.splitext(file_abs_path)[1] == '.zip'):
                    if(os.system('unzip '+ file_abs_path+ ' -d '+test_value['data_base']+'/compile')):
                        return False
                elif(os.path.splitext(file_abs_path)[1] in tar_suffix):
                    if(os.system('tar -xzf '+ file_abs_path + ' -C '+test_value['data_base']+'/compile')):
                        return False
            return True
        else:
            return True

    def __call__(self):
        src_tdl_dicts = self.GetSrcTdlDict(self.tdl_paths,self.src_tdl_dicts)
        if(src_tdl_dicts == None):
            return False
        if(self.post_comp_flag == False):
            if(self.CreateCompileFolder(self.src_key+'/compile',self.cmd_line_opts) == False):
                return False
        if(self.cmd_line_opts['so'] == None or self.post_comp_flag == True):
            if(self.Pretreatment(self.src_key+'/compile',src_tdl_dicts) == False):
                return False
            #if(self.DecompressFile(src_tdl_dicts) == False):
            #    return False
        return src_tdl_dicts

    def CreateJson(self,file_dir,file_name,src_dict):
        if(file_dir == None):
            file_dir = '.'
        if(file_name == None):
            file_name = 'test_tdl.tdl'
        out_file_path = file_dir+'/'+file_name
        if(self.cmd_line_opts['ls'] == True):
            if(os.path.exists(out_file_path)):
                with open(out_file_path,'r') as fp:
                    lasts_test_tdl_dicts = json.load(fp)
                    lasts_test_tdl_dicts.update(src_dict)
                    src_dict = lasts_test_tdl_dicts
            else :
                self.log.logger.info('Last tdl file doscn\'t exist. The arg --ls is ignored')
        with open(out_file_path,'w') as fp:
            json.dump(src_dict,fp,indent=2,ensure_ascii=False)
        self.log.logger.info('Success Create Initial Tdl : %s' %os.path.abspath(out_file_path))
        return os.path.abspath(out_file_path)

if __name__ == '__main__':

    parser = OptionParser();
    parser.add_option("-f","--tdl_paths",action="store",type="string",dest="tdl_paths",help="Specify tdl file")
    (options,args) = parser.parse_args()

    tdl_paths     = options.tdl_paths

    log = Logger('PrePosCompile.log','w+',level='info')
    pc = PrePosCompile(log,tdl_paths,src_tdl_dicts)
    pc.AutoProcess()
