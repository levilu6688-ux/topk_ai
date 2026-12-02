#!/usr/bin/env python3
# -*-coding:UTF-8-*-
import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from ThreadPool import ThreadPool

URG_REPORT_TIMEOUT_SECONDS = 120
URG_REPORT_POLL_SECONDS = 2
URG_REPORT_STABLE_CHECKS = 2

class Coverage(ThreadPool) :

    'Vcs Mult compile'

    def __init__(self,stop_flow,cmd_args):
        ThreadPool.__init__(self,cmd_args.max_parallel,cmd_args)
        self.stop_flow = stop_flow
        self.cov_dir   = ''

    def MakefileGen(self,cmd):
        mult_lines = f'''
merge:
\t{cmd}
verdi:
\tbsub -XF -Is -q normal verdi -cov -covdir merged.vdb &
html:
\tfirefox urgReport/hierarchy.html &
'''
        with open(f'{self.cov_dir}/makefile','w',encoding='utf-8') as fp:
            fp.writelines(mult_lines)

    def RunPostCoverage(self):
        script = self.cmd_args.coverage_post_script
        if script is None:
            return
        script = os.path.abspath(os.path.expandvars(os.path.expanduser(script)))
        if not os.path.isfile(script):
            self.BeautifulPrint('error',[f'Coverage post script not found: {script}'])
            raise SystemExit(2)
        cmd = [sys.executable, script, '--coverage-dir', self.cov_dir, '--write']
        if self.cmd_args.coverage_post_log_root is not None:
            log_root = os.path.abspath(os.path.expandvars(os.path.expanduser(
                self.cmd_args.coverage_post_log_root
            )))
            cmd.extend(['--log-root', log_root])
        self.log.info(f'''Coverage Post Cmd : {' '.join(cmd)}''')
        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            self.BeautifulPrint('error',[f'Coverage post script failed: {script}',f'Return code: {result.returncode}'])
            raise SystemExit(result.returncode)

    def WaitForUrgReport(self, timeout=URG_REPORT_TIMEOUT_SECONDS,
                         interval=URG_REPORT_POLL_SECONDS):
        report_dir = Path(self.cov_dir) / 'urgReport'
        deadline = time.monotonic() + timeout
        previous_snapshot = None
        stable_checks = 0
        self.BeautifulPrint('info',[f'Waiting for URG report readiness: {report_dir}'])

        while True:
            group_pages = []
            required = [
                report_dir / 'dashboard.html',
                report_dir / 'groups.html',
                report_dir / 'asserts.html',
            ]
            groups_file = report_dir / 'groups.html'
            if groups_file.is_file():
                text = groups_file.read_text(encoding='utf-8', errors='replace')
                group_pages = re.findall(r'''href=["']([^"'#]+\.html)(?:#[^"']*)?["']''', text)
                required.extend(report_dir / page for page in group_pages)

            has_group_page = any(Path(page).name.startswith('grp') for page in group_pages)
            if has_group_page and all(path.is_file() for path in required):
                html_files = sorted(report_dir.rglob('*.html'))
                snapshot = tuple(
                    (str(path.relative_to(report_dir)), path.stat().st_size, path.stat().st_mtime_ns)
                    for path in html_files
                )
                if snapshot and snapshot == previous_snapshot:
                    stable_checks += 1
                else:
                    stable_checks = 1
                    previous_snapshot = snapshot
                if stable_checks >= URG_REPORT_STABLE_CHECKS:
                    self.log.info(f'URG report ready: {report_dir} ({len(html_files)} html files)')
                    return
            else:
                stable_checks = 0
                previous_snapshot = None

            if time.monotonic() >= deadline:
                self.BeautifulPrint('error',[
                    f'URG report was not ready within {timeout} seconds: {report_dir}',
                    f'Check coverage merge log: {Path(self.cov_dir) / "report.log"}',
                ])
                raise SystemExit(2)
            time.sleep(interval)

    def __call__(self):
        if (self.cmd_args.coverage_post_log_root is not None
                and self.cmd_args.coverage_post_script is None):
            self.BeautifulPrint('error',['--cov-post-log-root requires --cov-post-script'])
            raise SystemExit(2)
        if(self.cmd_args.coverage != None):
            lsf_queue = 'normal' if(self.cmd_args.lsf_queue == None) else self.cmd_args.lsf_queue
            self.cov_dir = f'''{self.GetEnv('OUTPUT_DIR')}/coverage/{self.cmd_args.coverage}'''
            cmd = f'bsub -Is -cwd {self.cov_dir} urg -full64 -log report.log -dir *.vdb -format both -dbname merged -parallel -parallel_split 50 -lsf "-q {lsf_queue}" -sub bsub -del bkill'
            self.MakefileGen(cmd)
            self.BeautifulPrint('info',[f'Coverage Path : {self.cov_dir}',f'Cm_dir : {self.cmd_args.coverage} Coverage merge begin','Gen Makfile'])
            self.log.info(f'Coverage Cmd : {cmd}')
            if(self.stop_flow == True):
                if(self.cmd_args.no_cov_merge == False):
                    if(os.path.exists(self.cov_dir+'/urgReport') == True):
                        try:
                            self.log.info('Rm urgReport')
                            os.system(f'rm -rf {self.cov_dir}/urgReport')
                        except:
                            self.log.error('Rm urgReport Fail!')
                    if(os.path.exists(self.cov_dir+'/merged.vdb') == True):
                        try:
                            self.log.info('Rm merged.vdb')
                            os.system(f'rm -rf {self.cov_dir}/merged.vdb')
                        except:
                            self.log.error('Rm merged.vdb Fail!')
                    merge_status = os.system(cmd)
                    if(merge_status == 0):
                        if self.cmd_args.coverage_post_script is not None:
                            self.WaitForUrgReport()
                            self.RunPostCoverage()
                    elif(self.cmd_args.coverage_post_script != None):
                        self.BeautifulPrint('error',[f'Coverage merge failed; skip post script: {self.cmd_args.coverage_post_script}'])
                        raise SystemExit(2)
                elif(self.cmd_args.coverage_post_script != None):
                    self.BeautifulPrint('error',['--cov-post-script requires automatic coverage merge; remove -ncm'])
                    raise SystemExit(2)
            else:
                self.BeautifulPrint('error',[f'''All Case Haven't Passed, Coverage Stop Merge! If necessary please refer to above instruction to merge manually!'''])
                if(self.cmd_args.coverage_post_script != None):
                    raise SystemExit(2)

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('-d'  , '--dict'          ,action='store'      ,type=dict_type,help='input dictionary')
    parser.add_argument('-pd' , '--print_disable' ,action='store_true'                ,help='Result display flag')
    args = parser.parse_args()
