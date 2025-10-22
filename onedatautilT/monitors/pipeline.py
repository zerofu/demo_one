import time
import multiprocessing
import threading
import traceback
import os.path

from OnedatautilT.utils.pipe_utils import *

# from jdpipeline.server.plproxy.cli import signalset


def file_report(project_type: str, project_name: str, gen_state: bool, file_size: int,
                info: str,
                next_report_time: str,
                update_time=None,
                server_ip: str = "sh-gds-pipeline.jinde.local",
                server_port: int = 12121):
    """
    上报文件信息

        Options:
            :param: project_type TEXT      项目类型.  [required]
            :param: project_name TEXT       项目名.  [required]
            :param: gen_state BOOLEAN      生成状态（True or False）.  [required]
            :param: file_size INTEGER       数据大小.  [required]
            :param: info TEXT               附加消息(包含空格，用双引号引起来)  [required]
            :param: next_report_time TEXT  下一次上报时间.格式:2020-10-28T10:01:46  [required]
            :param: update_time TEXT        文件最后修改时间.格式:2020-10-28T10:01:46  默认为当前时间
            :param: server TEXT             服务器地址（默认sh-gds-pipeline.jinde.local）.
            :param: port INTEGER            服务器端口（默认12121）.
    """
    if update_time is None:
        update_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()).replace(' ', 'T')
    p = multiprocessing.Process(target=_filereport, args=(
        project_type, project_name, gen_state, file_size, info, next_report_time, update_time,
        server_ip, server_port))

    p.start()
    p.join()
    return p.exitcode


def _filereport(project_type: str, project_name: str, gen_state: bool, file_size: int,
                info: str,
                next_report_time: str,
                update_time: str,
                server_ip: str,
                server_port: int):
    from jdpipeline.server.plproxy.cli import filereport

    filereport.callback(project_type, project_name, gen_state, file_size, update_time, info, next_report_time,
                        server_ip, server_port)


def signal_set(signal_name: str,
               state: int,
               file_size: int = 0,
               info: str = "",
               update_time=None,
               server_ip: str = "sh-gds-pipeline.jinde.local",
               server_port: int = 12121):
    from jdpipeline.server.plproxy.cli import signalset

    """
        设置信号状态
        Options:
        :param signal_name:   信号名.  [required]
        :param state: 生成状态（1=true 0=init -1=false）.  [required]
        :param file_size:  数据大小.
        :param info:     附加消息(包含空格，用双引号引起来)
        :param update_time: 文件最后修改时间.格式:2000-01-01T01:01:01
        :param server_ip:    服务器地址（默认sh-gds-pipeline.jinde.local）.
        :param server_port:  服务器端口（默认12121）.
    """

    def _signal_set(signal_name: str,
                    state: int,
                    file_size: int,
                    info: str,
                    update_time: str,
                    server_ip: str,
                    server_port: int):
        try:
            return signalset.callback(signal_name, state, file_size, update_time, info, server_ip, server_port)
        except:
            # jdpipeline >1.2.14 signalset 新增参数timeout
            try:
                return signalset.callback(signal_name, state, file_size, update_time, info, server_ip, server_port,60)
            except:
                pass
    try:
        if update_time is None:
            update_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()).replace(' ', 'T')

        p = threading.Thread(target=_signal_set, args=(
            signal_name, state, file_size, info, update_time, server_ip, server_port
        ))
        p.start()
        p.join()
        return True
    except Exception as e:
        traceback.print_exc()
        return False


class PipeReport:
    def __init__(self, projtype: str, name: str, tplist: list, method=None, server=None,
                 port=None, threshold_per=0.8):
        """
        :param: projtype:     项目类型.
        :param: name:       项目名.
        :param tplist: 时间节点的列表, 例如 ["15:00:00"] 计划运行时间节点
        :param method: ['SkipWeekend', 'SkipWeekendEuro', '%Y%m%d', [5,6]]

        """
        self.projtype = projtype
        self.name = name
        self.next_check_time_str = FormatPipelineTime(GetNextCheckDay(tplist=tplist, method=method))
        self.server = server or "sh-gds-pipeline.jinde.local"
        self.port = port or 12121
        self.threshold_per = threshold_per
        self.last_report_flag = None

    def get_last_report_flag(self):
        """获取最后提交的状态 """
        last_report_state = GetLastReportGenState(self.projtype, self.name)
        if last_report_state:
            return last_report_state[0]
        else:
            raise ValueError(f"projtype:{self.projtype},name:{self.name} ,no report record !")

    def get_db_last_report_time_section(self) -> datetime:
        """获取最后上报时间和当前时间的差值"""
        last_report_time_info = GetLastReportTime(self.projtype, self.name)
        if not last_report_time_info:
            raise ValueError(f"no last record! projtype:{self.projtype}, name:{self.name}")
        now_time = datetime.datetime.now()
        return now_time - last_report_time_info[0]

    def monitor_exists_report(self, file: str, desc_list=None, report_strategy: str = 'always', **kwargs):
        """
        检查文件存在性 ；上报文件大小
        :param file: 路径文件
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认检查存在模板描述： [f"{self.name}检查通过，{file}已存在" , f"{self.name}检查通过，{file}不存在"]
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time,一致则不提交),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per

        """

        self.set_args(**kwargs)
        size = getFileFolderSize(file)
        last_modify_time_str = None if not os.path.exists(file) else time_stamp_to_time(os.path.getmtime(file))
        flag = True if os.path.exists(file) else False
        if desc_list is None:
            desc = f"{self.name}检查通过，{file}已存在" if flag else f"{self.name}检查不通过，{file}不存在"
        else:
            desc = desc_list[0] if flag else desc_list[1]
        self.last_report_flag = flag

        return self.report(flag, size, last_modify_time_str, desc, report_strategy)

    def monitor_cnt(self, path: str, target_cnt: int, compare: str, desc_list=None, report_strategy='always', **kwargs):
        """
        检查文件夹下文件数量，上报文件数量

        :param path: 目标路径
        :param target_cnt: 文件数量目标阈值
        :param compare: 阈值比较逻辑，'>','<','==','>=','<=' .....
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认检查文件夹下文件数量的描述模板： [f'{self.name}检查通过，{path} 下{size}个文件，满足阈值{target_cnt}' , f'{self.name}检查不通过，{path}下{size}个文件，不满足阈值{target_cnt}']
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time,一致则不提交),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per

        """
        self.set_args(**kwargs)
        size = len(os.listdir(path)) if os.path.exists(path) else 0
        last_modify_time_str = None if not os.path.exists(path) else time_stamp_to_time(os.path.getmtime(path))

        try:
            flag = True if eval(f'{size} {compare} {target_cnt}') else False
            if desc_list is None:
                desc = f'{self.name}检查通过，{path} 下{size}个文件，满足阈值{target_cnt}' if flag else f'{self.name}检查不通过，{path}下{size}个文件，不满足阈值{target_cnt}'
            else:
                desc = desc_list[0] if flag else desc_list[1]
        except:
            raise ValueError(f'Not supported compare signal: {compare}')
        self.last_report_flag = flag

        return self.report(flag, size, last_modify_time_str, desc, report_strategy)

    def monitor_size(self, path: str, target_size_str: str, desc_list=None, report_strategy='always', **kwargs):
        """检查文件/文件夹大小

        :param path: 目标路径
        :param target_size_str: 文件数量目标阈值,支持['TB', 'GB', 'MB', 'KB', 'B'] ，注意大写，比如 '1KB'
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认的描述模板： [f'{self.name}检查通过，{path}下{size}，满足阈值{target_size_str}' , f'{self.name}检查不通过，{path}下{size}，不满足阈值{target_size_str}']
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time,一致则不提交),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per

        """
        self.set_args(**kwargs)
        size = getFileFolderSize(path) if os.path.exists(path) else 0
        tar_size = SizeStr2Size(target_size_str)
        flag = True if size >= tar_size else False
        if desc_list is None:
            desc = f'{self.name}检查通过，{path}下{size}，满足阈值{target_size_str}' if flag else f'{self.name}检查不通过，{path}下{size}，不满足阈值{target_size_str}'
        else:
            desc = desc_list[0] if flag else desc_list[1]
        last_modify_time_str = None if not os.path.exists(path) else time_stamp_to_time(os.path.getmtime(path))

        self.last_report_flag = flag
        return self.report(flag, size, last_modify_time_str, desc, report_strategy)

    def monitor_flag(self, flag: bool, size: int, last_modify_time_str: str, desc: str, next_check_time_str=None,
                     report_strategy='always',
                     **kwargs):
        """完全自定义提交"""
        self.set_args(**kwargs)

        try:
            t1 = datetime.datetime.strptime(last_modify_time_str, '%Y-%m-%dT%H:%M:%S')
            if next_check_time_str:
                t2 = datetime.datetime.strptime(next_check_time_str, '%Y-%m-%dT%H:%M:%S')
                self.next_check_time_str = next_check_time_str
        except:
            raise ValueError("字符串格式不正确: %Y-%m-%dT%H:%M:%S")
        self.last_report_flag = flag
        return self.report(flag, size, last_modify_time_str, desc, report_strategy)

    def monitor_archive(self, archive_file: str, target_size_str: str, report_strategy='always', desc_list=None,
                        **kwargs):
        """检查压缩包的完整性
        :param archive_file: 压缩文件
        :param target_size_str: 文件数量目标阈值,支持['TB', 'GB', 'MB', 'KB', 'B'] ，注意大写，比如 '1KB'
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认的描述模板： [f"{self.name}检查通过，{file}压缩包完整性检查通过且满足阈值：{target_size_str}"  , f"{self.name}检查不通过，{file}压缩包完整性检查不通过"]
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time,一致则不提交),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per

        """
        self.set_args(**kwargs)

        size = getFileFolderSize(archive_file) if os.path.exists(archive_file) else 0
        if size:
            check_archive(archive_file)
        tar_size = SizeStr2Size(target_size_str)

        flag = True if size >= tar_size else False
        last_modify_time_str = None if not os.path.exists(archive_file) else time_stamp_to_time(
            os.path.getmtime(archive_file))
        if desc_list is None:
            desc = f"{self.name}检查通过，{archive_file}压缩包完整性检查通过且满足阈值：{target_size_str}" if flag else f"{self.name}检查不通过，{archive_file}压缩包完整性检查不通过"
        else:
            desc = desc_list[0] if flag else desc_list[1]
        self.last_report_flag = flag
        return self.report(flag, size, last_modify_time_str, desc, report_strategy)

    def monitor_achievements(self, file: str, path: str, desc_list=None, report_strategy='always', **kwargs):
        """根据文本检查所有压缩包的完整性
        :param file:文本文件
        :param path: 文件路径
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认的描述模板： [f"{self.name}检查通过，{path}共有{size}个压缩文件，完整性检查通过", f"{self.name}检查不通过，{path}共有{size}个压缩文件，完整性检查不通过"]
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time,一致则不提交),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per
        """
        self.set_args(**kwargs)
        if not os.path.exists(file):
            raise ValueError(f"text file not exist，please check :{file}")
        with open(file, 'r') as f:
            list_file_data = f.readlines()
        path_file_list = os.listdir(path)
        txt_f_list = [f.strip().split(",") for f in list_file_data[1:]]
        final_flag = True
        error_file_list = []
        for f in txt_f_list[:]:
            file_name = f[0]
            flag = True
            if file_name in path_file_list:
                if len(f) == 2:
                    try:
                        check_archive(os.path.join(path, file_name))
                        size = int(f[1])
                    except:
                        flag = False
                else:
                    flag = False
            else:
                flag = False
            if not flag:
                final_flag = False
                error_file_list.append(file_name)
        size = len(txt_f_list)
        last_modify_time_str = time_stamp_to_time(os.path.getmtime(file))
        if desc_list is None:
            desc = f"{self.name}检查通过，{path}共有{size}个压缩文件，完整性检查通过" if final_flag else f"{self.name}检查不通过，{path}共有{size}个压缩文件，完整性检查不通过, 失败文件：{error_file_list}"
        else:
            desc = desc_list[0] if final_flag else desc_list[1]
        self.last_report_flag = final_flag
        return self.report(final_flag, size, last_modify_time_str, desc, report_strategy)

    def monitor_record(self, target_size_record: int, df=None, file=None, table='', desc_list=None,
                       report_strategy='always',
                       **kwargs):
        """监控记录条数（插入数据库或者csv,xls 文件）

        :param target_size_record: 条数阈值
        :param df：pandas.core.frame.DataFrame  插入的数据 和 param file 二选一
        :param file : 目标文件
        :param table : 目标数据库名称
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认的描述模板： [f'{self.name}检查通过，{to_data_info}插入数据{data_size}条，满足阈值{target_size_record}' ,f'{self.name}检查不通过，{to_data_info}插入数据{data_size}条，不满足阈值{target_size_record}']
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time,一致则不提交),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per

        """
        self.set_args(**kwargs)
        data_size = GetDataSize(file, df)
        flag = True if data_size >= target_size_record else False
        now_mtime = os.path.getmtime(file) if file is not None and os.path.exists(file) else int(time.time())
        last_modify_time_str = time_stamp_to_time(now_mtime)
        to_data_info = file if file is not None else table
        if desc_list is None:
            desc = f'{self.name}检查通过，{to_data_info} 插入数据{data_size}条，满足阈值{target_size_record}' if flag else f'{self.name}检查不通过，{to_data_info} 插入数据{data_size}条，不满足阈值{target_size_record}'
        else:
            desc = desc_list[0] if flag else desc_list[1]
        self.last_report_flag = flag
        return self.report(flag, data_size, last_modify_time_str, desc, report_strategy)

    def monitor_filesize_increment(self, target_size_incre: int, file, desc_list=None, report_strategy='always',
                                   **kwargs):
        """
        监控记录新增数（落地文件，上报文件大小(csv,excel上报对应的数据条数））
        :param target_size_incre: 增量阈值
        :param file : 目标文件
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认的描述模板： [f'{self.name}检查通过，{to_data_info} 新增数据{data_size}条，满足阈值{target_size_incre}' , f'{self.name}检查不通过，{to_data_info} 新增数据{data_size}条，不满足阈值{target_size_incre}']
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per

        """
        self.set_args(**kwargs)
        last_record = GetLastReportFileSize(self.projtype, self.name)
        now_data_size = GetDataSize(file)

        if last_record:
            last_record = last_record[0]
            increment_size = now_data_size - last_record
            flag = True if increment_size >= target_size_incre else False
        else:
            increment_size = now_data_size
            flag = True

        now_mtime = os.path.getmtime(file) if os.path.exists(file) else int(time.time())
        last_modify_time_str = time_stamp_to_time(now_mtime)

        if desc_list is None:
            desc = f'{self.name}检查通过，{file} 和上一次提交相比,新增数据{increment_size}，满足阈值{target_size_incre}' if flag else f'{self.name}检查不通过，{file} 和上一次提交相比,新增数据{increment_size}，不满足阈值{target_size_incre}'
        else:
            desc = desc_list[0] if flag else desc_list[1]
        self.last_report_flag = flag
        return self.report(flag, now_data_size, last_modify_time_str, desc, report_strategy)

    def monitor_record_increment(self, target_size_incre: int, df=None, file=None, desc_list=None, table='',
                                 report_strategy='always', **kwargs):
        """
        监控记录新增数（插入数据库或者csv,xls 文件）

        :param target_size_incre: 条数阈值
        :param df：pandas.core.frame.DataFrame  插入的数据 和 param file 二选一
        :param file : 目标文件
        :param table : 目标数据库名称
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认的描述模板： [f'{self.name}检查通过，{to_data_info} 新增数据{data_size}条，满足阈值{target_size_incre}' , f'{self.name}检查不通过，{to_data_info} 新增数据{data_size}条，不满足阈值{target_size_incre}']
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per

        """
        self.set_args(**kwargs)
        data_size = GetDataSize(file, df)
        flag = True if data_size >= target_size_incre else False
        now_mtime = os.path.getmtime(file) if file is not None and os.path.exists(file) else int(time.time())
        last_modify_time_str = time_stamp_to_time(now_mtime)
        to_data_info = file if file is not None else table

        if desc_list is None:
            desc = f'{self.name}检查通过，{to_data_info} 新增数据{data_size}条，满足阈值{target_size_incre}' if flag else f'{self.name}检查不通过，{to_data_info} 新增数据{data_size}条，不满足阈值{target_size_incre}'
        else:
            desc = desc_list[0] if flag else desc_list[1]
        self.last_report_flag = flag
        return self.report(flag, data_size, last_modify_time_str, desc, report_strategy)

    def monitor_record_compare(self, file: str, size_incre: int, desc_list=None, report_strategy='always', **kwargs):
        """监控增量比较（和上一次提交相比）
        :param file: 目标文件
        :param size_incre：新增条数
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认的描述模板： [f'{self.name}检查通过，{file} 新增数据{size_incre}条，上次提交{last_record}' ,f'{self.name}检查不通过，{file} 新增数据{size_incre}条，上次提交{last_record}']
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time,一致则不提交),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per

        """
        self.set_args(**kwargs)
        last_record = GetLastReportFileSize(self.projtype, self.name)

        if last_record:
            last_record = last_record[0]
            flag = True if size_incre > last_record * self.threshold_per else False
        else:
            flag = True
        last_modify_time_str = None if not os.path.exists(file) else time_stamp_to_time(os.path.getmtime(file))
        if desc_list is None:
            desc = f'{self.name}检查通过，{file} 新增数据{size_incre}条，上次提交{last_record}' if flag else f'{self.name}检查不通过， {file} 新增数据{size_incre}条，上次提交{last_record}'
        else:
            desc = desc_list[0] if flag else desc_list[1]
        self.last_report_flag = flag
        return self.report(flag, size_incre, last_modify_time_str, desc, report_strategy)

    def monitor_avg_record(self, file: str, desc_list=None, start=None, end=None, df_cnt=None, report_strategy='always',
                           **kwargs):
        """监控size是否在过去时间段内的平均值区间
        :param file: 目标文件
        :param desc_list: 上报信息，可自定义[normal_desc,error_desc]，默认的描述模板： [f'{self.name}检查通过，本次数据大小：{size}，平均数据大小：{average_file_size}' ,f'{self.name}检查不通过，，本次数据大小：{size}，平均数据大小：{average_file_size}']
        :param start: 比较时间段的起始时间 比如 '2022-11-10 00:00:00'
        :param end: 比较时间段的截止时间 比如 '2022-11-12 00:00:00'
        :param df_cnt: 文件 dataframe长度，若传值则覆盖file_size ，以df_cnt上报数据大小
        :param report_strategy: 报告策略 默认 'always' 总是提交，支持 :'always','dontrepeat'(不重复提交，比对上次提交的状态和next_report_time,一致则不提交),'not'(不提交）
        :param kwargs: 支持修改参数： projtype, name, tplist, method, server, port, threshold_per
        """
        self.set_args(**kwargs)
        size = getFileFolderSize(file) if os.path.exists(file) else 0
        average_file_size = GetReportAvgHistory(self.projtype, self.name, start, end)
        if df_cnt is not None and isinstance(df_cnt, (int, float)):
            size = df_cnt
        flag = True if size >= average_file_size * self.threshold_per else False
        last_modify_time_str = None if not os.path.exists(file) else time_stamp_to_time(os.path.getmtime(file))
        if desc_list is None:
            desc = f'{self.name}检查通过，{file} 本次数据大小：{size}，平均数据大小：{round(average_file_size, 2)}' if flag else f'{self.name}检查不通过，{file} 本次数据大小：{size}，平均数据大小：{round(average_file_size, 2)}'
        else:
            desc = desc_list[0] if flag else desc_list[1]
        self.last_report_flag = flag

        return self.report(flag, size, last_modify_time_str, desc, report_strategy)

    def report(self, flag: bool, size: int, last_modify_time_str: str, desc: str, report_strategy='always'):
        if check_report_strategy(flag, self.next_check_time_str, self.projtype, self.name, report_strategy):
            file_report(self.projtype, self.name, flag, size, desc, self.next_check_time_str, last_modify_time_str)
        else:
            print(
                f'not_report,{self.projtype}_{self.name},flag:{flag},{size}_{desc},next_check_time:{self.next_check_time_str},last_modify_time:{last_modify_time_str}')

    def set_args(self, projtyp=None, name=None, tplist=None, method=None, server=None,
                 port=None, threshold_per=None, **kwargs):
        """自定义修改参数"""
        self.projtype = projtyp or self.projtype
        self.name = name or self.name
        self.next_check_time_str = FormatPipelineTime(
            GetNextCheckDay(tplist=tplist, method=method)) if tplist and method else self.next_check_time_str
        self.server = server or self.server
        self.port = port or self.port
        self.threshold_per = threshold_per or self.threshold_per
