#!/usr/bin/env python3
#-*-coding:UTF-8-*-
import argparse
import os
from XrunObject import XrunObject

class DefContentEx(XrunObject) :

    'Analisys ifdef and ifndef in file'

    def __init__(self,args):
        XrunObject.__init__(self,args)

    def set_base_info(self,file_dir,fdef_lists):
        self.file_dir           = file_dir
        self.fdef_lists         = fdef_lists
        self.need_del_indx_list = []
        self.content_lists      = []
        self.contend_indx_lists = []
        self.line_num           = 0
        self.cnt_ifdef          = 0
        self.cnt_endif          = 0
        #self.test = 0

    def DelNote(self):
        if(self.content_lists[self.line_num].startswith('#') == True or len(self.content_lists[self.line_num]) == 0):
            self.need_del_indx_list.append(self.line_num)
            return True
        if('#' in self.content_lists[self.line_num]):
            self.content_lists[self.line_num] = self.content_lists[self.line_num][:self.content_lists[self.line_num].find('#')].strip()
        return False

    def CheckIfdef(self):
        else_cnt = 0
        self.cnt_ifdef = self.cnt_ifdef + 1
        while(self.line_num < len(self.contend_indx_lists)):
            self.line_num = self.line_num + 1
            if(self.line_num == len(self.contend_indx_lists)):
                self.BeautifulPrint('error',[f'File Dir : {os.path.abspath(self.file_dir)} line({self.line_num})',f'`ifdef/`ifndef({self.cnt_ifdef}) can not match `endif({self.cnt_endif})'])
                return False
            self.content_lists[self.line_num] = self.content_lists[self.line_num].strip()
            if(self.DelNote()):
                continue
            if(self.content_lists[self.line_num].startswith('`ifdef') == True or self.content_lists[self.line_num].startswith('`ifndef') == True):
                if(self.CheckIfdef() == False):
                    return False
            elif(self.content_lists[self.line_num].startswith('`endif') == True):
                self.cnt_endif = self.cnt_endif + 1
                break
            elif(self.content_lists[self.line_num].startswith('`else') == True):
                else_cnt = else_cnt + 1
                if(else_cnt > 1):
                    self.BeautifulPrint('error',[f'File Dir : {os.path.abspath(self.file_dir)} line({self.line_num+1})',f'`else can not match `endif'])
                    return False
        #if(cnt_ifdef != cnt_endif):
        #    self.BeautifulPrint('error',[f'File Dir : {os.path.abspath(self.file_dir)}',f'`ifdef/ifndef num = {cnt_ifdef} != `endif num = {cnt_endif}'])
        #    return False
        return True

    def CheckIfdefWrap(self):
        while(self.line_num < len(self.contend_indx_lists)):
            self.content_lists[self.line_num] = self.content_lists[self.line_num].strip()
            if(self.DelNote()):
                self.line_num = self.line_num + 1
                continue
            if(self.content_lists[self.line_num].startswith('`ifdef') == True or self.content_lists[self.line_num].startswith('`ifndef') == True):
                if(self.CheckIfdef() == False):
                    return False
            elif(self.content_lists[self.line_num].startswith('`endif')):
                self.BeautifulPrint('error',[f'File Dir : {os.path.abspath(self.file_dir)} Line({self.line_num+1})',f'`endif can not match `ifdef/`ifndef'])
                return False
            elif(self.content_lists[self.line_num].startswith('`else')):
                self.BeautifulPrint('error',[f'File Dir : {os.path.abspath(self.file_dir)} line({self.line_num+1})',f'`else can not match `endif'])
                return False
            elif(self.content_lists[self.line_num].startswith('`elif')):
                self.BeautifulPrint('error',[f'File Dir : {os.path.abspath(self.file_dir)} line({self.line_num+1})',f'`elif can not match `endif'])
                return False
            self.line_num = self.line_num + 1
        return True

    def ExtractDefineContentWrap(self):
        result_contents = []
        result_indices = []
        condition_stack = []

        for string, source_index in zip(self.content_lists, self.contend_indx_lists):
            fields = string.split()
            directive = fields[0] if fields else ''
            parent_active = condition_stack[-1]['active'] if condition_stack else True

            if directive in ('`ifdef', '`ifndef'):
                if len(fields) != 2:
                    self.BeautifulPrint('error', [
                        'The define line is invalid!',
                        f'line({source_index+1}) : {string}'
                    ])
                    return False
                condition = fields[1] in self.fdef_lists
                if directive == '`ifndef':
                    condition = not condition
                condition_stack.append({
                    'parent_active': parent_active,
                    'branch_taken': condition,
                    'active': parent_active and condition,
                    'else_seen': False
                })
                continue

            if directive in ('`elsif', '`elif'):
                if len(fields) != 2 or not condition_stack:
                    self.BeautifulPrint('error', [
                        '`elsif cannot match `ifdef/`ifndef',
                        f'line({source_index+1}) : {string}'
                    ])
                    return False
                frame = condition_stack[-1]
                if frame['else_seen']:
                    self.BeautifulPrint('error', [
                        '`elsif cannot appear after `else',
                        f'line({source_index+1}) : {string}'
                    ])
                    return False
                condition = fields[1] in self.fdef_lists
                frame['active'] = (
                    frame['parent_active']
                    and not frame['branch_taken']
                    and condition
                )
                frame['branch_taken'] = frame['branch_taken'] or condition
                continue

            if directive == '`else':
                if len(fields) != 1 or not condition_stack:
                    self.BeautifulPrint('error', [
                        '`else cannot match `ifdef/`ifndef',
                        f'line({source_index+1}) : {string}'
                    ])
                    return False
                frame = condition_stack[-1]
                if frame['else_seen']:
                    self.BeautifulPrint('error', [
                        'More than one `else in the same conditional block',
                        f'line({source_index+1}) : {string}'
                    ])
                    return False
                frame['active'] = (
                    frame['parent_active'] and not frame['branch_taken']
                )
                frame['branch_taken'] = True
                frame['else_seen'] = True
                continue

            if directive == '`endif':
                if len(fields) != 1 or not condition_stack:
                    self.BeautifulPrint('error', [
                        '`endif cannot match `ifdef/`ifndef',
                        f'line({source_index+1}) : {string}'
                    ])
                    return False
                condition_stack.pop()
                continue

            if not condition_stack or condition_stack[-1]['active']:
                result_contents.append(string)
                result_indices.append(source_index)

        if condition_stack:
            self.BeautifulPrint('error', [
                f'File Dir : {os.path.abspath(self.file_dir)}',
                '`ifdef/`ifndef cannot match `endif'
            ])
            return False

        self.content_lists = result_contents
        self.contend_indx_lists = result_indices
        return True

    def Result(self):
        for indx in range(len(self.need_del_indx_list)-1,-1,-1):
            del self.content_lists[self.need_del_indx_list[indx]]
            del self.contend_indx_lists[self.need_del_indx_list[indx]]

    def GetResultContentsAndIndex(self):
        return self.content_lists,self.contend_indx_lists

    def __call__(self) :
        self.content_lists,self.contend_indx_lists = self.GetFileContents(self.file_dir)
        if(self.content_lists == False):
            return False

        stripped_contents = []
        stripped_indices = []
        for string, source_index in zip(self.content_lists, self.contend_indx_lists):
            string = string.strip()
            if '#' in string:
                string = string[:string.find('#')].strip()
            if string:
                stripped_contents.append(string)
                stripped_indices.append(source_index)
        self.content_lists = stripped_contents
        self.contend_indx_lists = stripped_indices

        if(self.ExtractDefineContentWrap() == False):
            return False

if __name__ == '__main__' :

    parser = argparse.ArgumentParser()
    parser.add_argument('-f' ,dest='filelist'   ,action="store",type=str          ,default=None,help="Specify filename");
    parser.add_argument('-fd',dest='fdef_lists' ,action="store",type=str,nargs='+',default=[]  ,help="Specify define args");
    args = parser.parse_args();

    xtools = XrunObject(args)
    current_time,log_name,log_dir,log = xtools.GetLoginfo()

    if(args.filelist == None):
        xtools.BeautifulPrint('error',['DefContentEx.py Must Specify -f'])
        exit(1)

    de = DefContentEx(args)
    de.set_base_info(args.filelist,args.fdef_lists)
    if(de() == False):
        print('error')
        exit(1)
    print()
    print()
    print(de.need_del_indx_list)
    print()
    print()
    for i in range(len(de.content_lists)):
        print(f'{de.contend_indx_lists[i]+1}    : {de.content_lists[i]}')
