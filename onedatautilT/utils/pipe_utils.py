import datetime
import time
import os
import subprocess

connect_str = '6E88426936919FA388D32C9F9FB9B99036CF79BE9FEAE67AB007C8A9B8E3181E6F0F61F06A6CFC370A23015A77347208891153C61EA859D991578431336A71CD'


def CreateCmd(exe: str, projtype: str, name: str, flag: bool, size: int, last_modify_time_str: str,
              next_check_time_str: str, desc: str) -> str:
    cmd = f'{exe} filereport -pt "{projtype}" -n "{name}" -gs {str(flag)} -f {str(size)} -t "{last_modify_time_str}" -nr "{next_check_time_str}" -i "{desc}"'
    return cmd


def report(cmd, server=None, port=None):
    if server is not None:
        cmd += f' -s {server}'
    if port is not None:
        cmd += f' -p {port}'
    try:
        os.system(cmd)
    except Exception as ex:
        print(cmd)
        print(ex)

def FindExePath(code='gbk') -> str:
    _name = 'plproxy.exe'
    xe = subprocess.run(f'where {_name}', stdout=subprocess.PIPE)
    content = xe.stdout.decode(code)
    for line in content.split('\n'):
        if _name in line:
            return line[:line.find(_name) + len(_name)]
    print(content)
    raise FileNotFoundError


def time_stamp_to_time(timestamp):
    try:
        time_structure = time.localtime(timestamp)
        return time.strftime('%Y-%m-%dT%H:%M:%S', time_structure)
    except:
        return "1970-01-01T00:00:00"


def Size2SizeStr(size: int) -> str:
    suffix = ['B', 'KB', 'MB', 'GB', 'TB']
    index = 0
    while size >= 1024:
        size = size / 1024
        index += 1
    return f'{"%.2f" % size}{suffix[index]}'


def SizeStr2Size(size_str: str) -> int:
    if 'b' in size_str:
        raise ValueError('字节字符串必须是B, 不可是bit')
    size_str = size_str.upper()
    suffix = {'B': 0, 'KB': 1, 'MB': 2, 'GB': 3, 'TB': 4}
    for s in ['TB', 'GB', 'MB', 'KB', 'B']:
        if s in size_str:
            size_num = float(size_str.replace(s, '')) * 1024 ** suffix[s]
            return int(size_num)
    raise NotImplementedError('存储单位标量过大')


def getFileFolderSize(fileOrFolderPath, child_recursion=True) -> int:
    """
    获得文件夹大小
    :param fileOrFolderPath:
    :param child_recursion: 是否递归
    :return:
    """
    totalSize = 0
    if not os.path.exists(fileOrFolderPath):
        return totalSize
    if os.path.isfile(fileOrFolderPath):
        totalSize = os.path.getsize(fileOrFolderPath)  # 5041481
        return totalSize
    if os.path.isdir(fileOrFolderPath):
        with os.scandir(fileOrFolderPath) as dirEntryList:
            for curSubEntry in dirEntryList:
                curSubEntryFullPath = os.path.join(fileOrFolderPath, curSubEntry.name)
                if curSubEntry.is_dir() and child_recursion:
                    curSubFolderSize = getFileFolderSize(curSubEntryFullPath)  # 5800007
                    totalSize += curSubFolderSize
                elif curSubEntry.is_file():
                    curSubFileSize = os.path.getsize(curSubEntryFullPath)  # 1891
                    totalSize += curSubFileSize
            return totalSize


def checkdaylist(l: list) -> bool:
    if not l:
        raise ValueError('星期列表不可为空')
    for e in l:
        if e not in {0, 1, 2, 3, 4, 5, 6}:
            return False
    return True


def sort_timepointlist(l: list) -> list:
    # 输入 型如 ['1:00:00', '23:00:00', '15:00:00', '13:00:00']的列表获得排序
    # 返回 [(1, 0, 0), (13, 0, 0), (15, 0, 0), (23, 0, 0)]
    ts = []
    for item in l:
        if isinstance(item, str):
            g = item.split(':')
            ts.append((int(g[0]), int(g[1]), int(g[2])))
    ts.sort()
    return ts


def FormatPipelineTime(d: datetime.datetime) -> str:
    return d.strftime('%Y-%m-%dT%H:%M:%S')


# 返回下一次检查触发的北京时间日期
def GetNextCheckDay(tplist: list, method='SkipWeekend') -> datetime.datetime:
    """
    返回下一次触发检查的北京时间日期
    :param tplist: 时间节点的列表, 例如 ["15:00:00"]
    :param method: ['SkipWeekend', 'SkipWeekendEuro', '%Y%m%d', [5,6]]
    :return: '%Y-%m-%dT%H:%M:%S'
    """
    # 先看是否指定了具体的日期
    try:
        now = datetime.datetime.strptime(method, '%Y%m%d')
        method = [now.weekday()]
    except:
        now = datetime.datetime.now()
    # 一些预设的星期计划
    if method == 'SkipWeekend':
        method = [0, 1, 2, 3, 4]  # 跳过周六周日
    if method == 'SkipWeekendEuro':
        method = [1, 2, 3, 4, 5]  # 跳过周日周一
    if isinstance(method, list):
        if not checkdaylist(method):
            raise ValueError('用列表表示星期时仅支持0(周一)-6(周日)')
    # 始终处理下次执行的日期 哪怕修复的是过去的数据
    sorted_tplist = sort_timepointlist(tplist)
    _check = now
    iter_cnt = 0
    while True:
        if _check.weekday() in method:
            for tp_tuple in sorted_tplist:
                _check = datetime.datetime(_check.year, _check.month, _check.day, tp_tuple[0], tp_tuple[1], tp_tuple[2])
                if now < _check:
                    return _check
        _check += datetime.timedelta(days=1)
        iter_cnt += 1
        if iter_cnt > 7:  # 至多迭代一周
            break
    # 就算强行传入了一个过去的日期 也不会报错
    return _check


def GetDataSize(file, df=None,need_df=False) -> int:
    import pandas as pd
    try:
        if df is not None:
            return df.shape[0]
        if os.path.exists(file):
            if file.endswith("csv"):
                df = pd.read_csv(file)
            elif file.endswith("xls"):
                df = pd.read_excel(file)
            else:
                if not need_df:
                    return os.path.getsize(file)
                else:
                    raise ValueError(f'需要转换df，只支持csv,xls 文件 ：{file}')
            return df.shape[0]
    except Exception as e:
        raise ValueError(f'GetDataSize error：{e}')

    return 0


def check_archive(file):
    import patoolib
    try:
        patoolib.test_archive(file)
    except:
        raise patoolib.util.PatoolError(f"test_archive error {file}")


def GetReportHistory(projtype: str, name: str, start=None, end=None):
    # 获取数据库中的提交历史
    from onedatautil.db import Db
    db_con = Db(connect_str)
    sql = f"""select ProjectType, ProjectName, UpdateTime, FileSize, ReportTime From FileGenerateHistory where ProjectType='{projtype}' and ProjectName='{name}'  """
    if start:
        sql += f"and ReportTime> '{start}' "
    if end:
        sql += f"and ReportTime <'{end}'  "

    df = db_con.query(sql)
    return df


def GetReportAvgHistory(projtype: str, name: str, start=None, end=None):
    his = GetReportHistory(projtype, name, start, end)
    his_size = his["FileSize"].to_list()
    his_avg_size = sum(his_size) / len(his_size)
    return his_avg_size


def GetLastReport(projtype: str, name: str):
    # 获取数据库中最新提交
    from onedatautil.db import Db
    db_con = Db(connect_str)
    sql = f"""select top (1)  ProjectType, ProjectName, UpdateTime, FileSize, ReportTime From FileGenerateHistory where ProjectType='{projtype}' and ProjectName='{name}' order by ReportTime desc """
    df = db_con.query(sql)
    return df

def GetLastSignalState(name: str):
    # 获取数据库中最新提交
    from onedatautil.db import Db
    db_con = Db(connect_str)
    sql = f"""select GenState from pipeline.dbo.SignalState where SignalName='{name}' """
    df = db_con.query(sql)
    if df.shape[0] > 0:
        return df['GenState'][0]
    else:
        return None

def GetLastReportInfo(projtype: str, name: str):
    # 获取数据库中最新提交FileGenerateInfo
    from onedatautil.db import Db
    db_con = Db(connect_str)
    sql = f"""select top (1)  ProjectType, ProjectName, GenState, UpdateTime, FileSize,ReportTime, NextReportTime From FileGenerateInfo where ProjectType='{projtype}' and ProjectName='{name}' order by ReportTime desc """
    df = db_con.query(sql)
    return df


def GetLastReportGenState(projtype: str, name: str):
    # 获取数据库中FileSize最新提交
    df = GetLastReportInfo(projtype, name)
    return df["GenState"].to_list()


def GetLastReportFileSize(projtype: str, name: str):
    # 获取数据库中FileSize最新提交
    df = GetLastReport(projtype, name)
    return df["FileSize"].to_list()


def GetLastReportTime(projtype: str, name: str):
    # 获取数据库中ReportTime最新提交
    df = GetLastReport(projtype, name)
    return df["ReportTime"].to_list()


def check_report_strategy(now_state,next_report_time, projtype: str, name: str, method):
    if method == 'always':
        return True
    elif method == 'dontrepeat':
        last_report_info = GetLastReportInfo(projtype, name)
        if last_report_info.shape and last_report_info.shape[0]:
            last_report_state = last_report_info["GenState"].to_list()[0]
            last_report_next_time = last_report_info["NextReportTime"].to_list()[0]
            if (now_state and last_report_state) and (last_report_next_time == next_report_time):
                return False
        return True
    elif method == 'not':
        return False
    else:
        raise ValueError(f"不支持的上报策略，当前method:{method},仅支持 ： 'always' , 'dontrepeat', 'not' ")

