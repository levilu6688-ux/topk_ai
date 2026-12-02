#!/usr/bin/env python3
#-*-coding:UTF-8-*-
from optparse import OptionParser
import os
import glob
import json
import shutil
import random
import subprocess as sp
from Logger import Logger

class PreSim(object) :

    'Vcs pretreatment! Include Create/Remove sim folder,seed control. cmd_line_opts{-cs,-s,-ls,tar}'

    def __init__(self,log,tdl_paths,test_tdl_dicts,cmd_line_opts):
        self.log            = log
        self.tdl_paths      = tdl_paths
        self.test_tdl_dicts = test_tdl_dicts
        self.cmd_line_opts  = cmd_line_opts

    def GetSrcTdlDict(self,src_tdl_path,src_tdl_dicts):
        if(src_tdl_path == None):
            self.log.logger.info('Get Src Tdl Dict')
            return src_tdl_dicts
        else:
            with open(src_tdl_path,'r') as fp:
                json_src_tdl_dicts = json.load(fp)
            return json_src_tdl_dicts

    def CreateSimFolder(self,test_tdl_dicts,cmd_line_opts):
        if(os.path.exists(test_tdl_dicts['sim_dir'])):
            if(cmd_line_opts['cs'] != None):
                self.log.logger.info('-cs args assigned ! %s deleted' %(test_tdl_dicts['sim_dir']))
                try:
                    shutil.rmtree(test_tdl_dicts['sim_dir'])
                except:
                    self.log.logger.error('%s has files opened' %(test_value['data_base']+'/compile'))
                self.log.logger.info('Recreate %s' %(test_tdl_dicts['sim_dir']))
                os.makedirs(test_tdl_dicts['sim_dir'])
            else:
                None
                #self.log.logger.info('%s has existed without creation' %(test_tdl_dicts['sim_dir']))
        else:
            os.makedirs(test_tdl_dicts['sim_dir'])
            #self.log.logger.info('Create %s for sim' %(test_tdl_dicts['sim_dir']))
        #file_lists = os.listdir(test_tdl_dicts['data_base']+'/compile')
        #for atom in file_lists:
        #    if(atom not in ['makefile']):
        #        cmd = 'ln -s -f '+test_tdl_dicts['data_base']+'/compile/'+atom+' '+test_tdl_dicts['sim_dir']+'/'+atom
        #        if(os.system(cmd) != 0):
        #            self.log.logger.error(cmd + ' excutes error!')
        #            return False
        #    elif(atom == 'simv'):
        #        cmd = 'cp '+test_tdl_dicts['data_base']+'/compile/'+atom+' '+test_tdl_dicts['sim_dir']+'/'+atom
        #        if(os.system(cmd) != 0):
        #            self.log.logger.error(cmd + ' excutes error!')
        #            return False
        return True

    def Pretreatment(self,test_tdl_dicts):
        cmd_list = test_tdl_dicts['pre_sim']
        for cmd_indx in range(len(cmd_list)-1,-1,-1):
            for cmd in cmd_list[cmd_indx]:
                cmd = 'cd ' + test_tdl_dicts['sim_dir'] + ' && ' + cmd
                #self.log.logger.info('Pre Sim (%s) Cmd : %s' %(test_tdl_dicts['test_name'],cmd))
                pc = sp.Popen(cmd,shell=True,stdout=sp.PIPE,stderr=sp.STDOUT)
                returncode = pc.poll()
                while returncode is None:
                    res = pc.stdout.readline().strip()
                    if(res.decode('utf-8') != ''):
                        self.log.logger.info(' %s ' %res.decode('utf-8').strip())  #remove print b'...'
                    returncode = pc.poll()
                if(returncode != 0):
                    self.log.logger.error('%s : +pre_sim error!' %(test_tdl_dicts['file_url']))
                    self.log.logger.error('Flow Error! Cmd : %s executes error' %(cmd))
                    return False
        return True

    def DecompressFile(self,test_tdl_dicts):
        tar_suffix = ['.tar','.tar.gz','.gz']
        if(self.cmd_line_opts['tar'] == True):
            file_name_lists = os.listdir(test_tdl_dicts['sim_dir'])
            for atom in file_name_lists:
                file_abs_path = os.path.abspath(test_tdl_dicts['sim_dir']+'/'+atom)
                if(os.path.splitext(file_abs_path)[1] == '.zip'):
                    if(os.system('unzip '+ file_abs_path+ ' -d '+test_tdl_dicts['sim_dir'])):
                        return False
                elif(os.path.splitext(file_abs_path)[1] in tar_suffix):
                    if(os.system('tar -xzf '+ file_abs_path + ' -C '+test_tdl_dicts['sim_dir'])):
                        return False
            return True
        else:
            return True

    def __call__(self):
        if(self.cmd_line_opts['ns'] == None):
            if(self.CreateSimFolder(self.test_tdl_dicts,self.cmd_line_opts) == False):
                return False
            if(self.Pretreatment(self.test_tdl_dicts) == False):
                return False
            self.CreateJson(self.test_tdl_dicts)
            if(self.DecompressFile(self.test_tdl_dicts) == False):
                return False
            return self.test_tdl_dicts
        else:
            self.log.logger.info('[Flow] Bypass Simulation')
            return {}

    def CreateJson(self,test_tdl_dicts):
        file_name = 'test_tdl.tdl'
        fp = open(test_tdl_dicts['sim_dir']+'/'+file_name,'w')
        json.dump(test_tdl_dicts,fp,indent=2,ensure_ascii=False)
        fp.close()

if __name__ == '__main__':

    parser = OptionParser();
    parser.add_option("-f","--tdl_paths",action="store",type="string",dest="tdl_paths",help="Specify tdl file")
    (options,args) = parser.parse_args()

    tdl_paths     = options.tdl_paths

    log = Logger('PreSim.log','w+',level='info')
    ps = PreSim(log,tdl_paths,src_tdl_dicts)
    ps.AutoProcess()
