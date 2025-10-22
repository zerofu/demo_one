# -*- coding: UTF-8 -*-
import datetime
import os
import zipfile
import hashlib
import copy
# defer heavy imports (pandas, pendulum) to functions that need them to avoid import-time failures in minimal test env
# import pandas as pd
# import pendulum
import threading
import inspect
import ctypes
import time
from threading import Thread
import concurrent.futures


def time_limited(exectime=None, timeout_return=''):
    """
    安全的定时装饰器（可移植）
    使用 ThreadPoolExecutor 通过 future.result(timeout) 来实现超时控制。注意：在超时情况下，后台线程仍会继续运行（无法安全强制终止），但不会阻塞调用者。
    :param exectime: 超时时间（秒）
    :param timeout_return: 超时返回值；如果为 ''（空字符串），则超时抛出 TimeoutError
    """

    def decorator(function):
        def decorator2(*args, **kwargs):
            time_out = exectime if exectime is not None else kwargs.pop("exectime", None)
            if time_out is None:
                raise ValueError("exec time param missing")

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(function, *args, **kwargs)
                try:
                    return future.result(timeout=time_out)
                except concurrent.futures.TimeoutError:
                    # 超时，不再等待后台线程
                    if timeout_return == '':
                        raise TimeoutError(f"Function:{function.__name__} Time out!")
                    else:
                        return timeout_return
                except Exception:
                    # 将被调用函数抛出的异常透传
                    raise

        return decorator2

    return decorator


def _async_raise(tid, exctype):
    """raises the exception, performs cleanup if needed"""
    tid = ctypes.c_long(tid)
    if not inspect.isclass(exctype):
        exctype = type(exctype)
    res = ctypes.pythonapi.PyThreadState_SetAsyncExc(tid, ctypes.py_object(exctype))
    if res == 0:
        raise ValueError("invalid thread id")
    elif res != 1:
        # """if it returns a number greater than one, you're in trouble,
        # and you should call it again with exc=NULL to revert the effect"""
        ctypes.pythonapi.PyThreadState_SetAsyncExc(tid, None)
        raise SystemError("PyThreadState_SetAsyncExc failed")


def stop_thread(thread):
    _async_raise(thread.ident, SystemExit)


def to_tz(ts: str, add_days: int = 0, t_format: str = '%Y%m%d', tz: str = "Asia/Shanghai"):
    """
        time_str 转换本地时区
        :param ts: time_str
        :param add_days: number of days to add to the ds, eg: 5 or -5
        :param t_format: 输出的格式 默认 '%Y%m%d'
        :param tz: 时区  默认 'Asia/Shanghai'
    """
    import pendulum
    if not isinstance(ts, str):
        ts = str(ts)
    dt = pendulum.parse(ts).in_timezone(tz)
    if add_days:
        dt = dt.add(days=add_days)
    return dt.strftime(t_format)


def check_fpath(path, min_size=0):
    """检查文件是否存在"""
    if not min_size:
        return True if os.path.exists(path) else False
    else:
        return True if os.path.exists(path) and os.path.getsize(path) >= min_size else False


def check_path(path, min_size=0, mkdir=False):
    """
        检查文件，目录是否存在
        :param path: 路径
        :param min_size: 文件大小 默认 0
        :param mkdir: 是否创建目录 默认 True
    """
    if os.path.isfile(path):
        return check_fpath(path, min_size)
    path_exist = os.path.exists(path)
    if not path_exist and mkdir:
        os.makedirs(path)
    return path_exist


def un_zip(file_name, out_path):
    """unzip zip file"""
    zip_file = zipfile.ZipFile(file_name)
    zip_file.extractall(out_path)
    zip_file.close()


def path_join(path, *addpath):
    """ join path """
    return os.path.join(path, *addpath)

def get_path_size(str_path):
    """ 获取文件大小"""
    if not check_path(str_path):
        return 0

    if os.path.isfile(str_path):
        return os.path.getsize(str_path)

    n_total_size = 0
    for strRoot, lsDir, lsFiles in os.walk(str_path):
        # get child directory size
        for strDir in lsDir:
            n_total_size = n_total_size + get_path_size(os.path.join(strRoot, strDir))
        for strFile in lsFiles:
            n_total_size = n_total_size + os.path.getsize(os.path.join(strRoot, strFile))
    return n_total_size


def tuple_to_file(tuple_data, file_path):
    write_data_str = ','.join([str(x).strip() for x in tuple_data])
    with open(file_path, 'a') as file_object:
        file_object.write(write_data_str + '\n')


def get_next_check_time(hour=8, minute=30, weekday_gap=None):
    """获取下一次交易日期"""
    if weekday_gap is None:
        weekday_gap = [4, 5]
    hour = str(hour) if len(str(hour)) == 2 else '0' + str(hour)
    minute = str(minute) if len(str(minute)) == 2 else '0' + str(minute)

    cur_time = datetime.datetime.now()
    cur_week_day = cur_time.weekday()
    if cur_week_day in weekday_gap:
        next_check_time_str = (cur_time + datetime.timedelta(days=3)).strftime("%Y-%m-%d") + 'T%s:%s:00' % (
            hour, minute)
    else:
        next_check_time_str = (cur_time + datetime.timedelta(days=1)).strftime("%Y-%m-%d") + 'T%s:%s:00' % (
            hour, minute)
    return next_check_time_str


def get_now_timedate(date_format="%Y-%m-%d %H:%M:%S"):
    return datetime.datetime.now().strftime(date_format)


def get_current_date(date_format='%Y%m%d%H'):
    return (datetime.datetime.today()).strftime(date_format)


def get_md5(list_str: list):
    """
    @summary: 获取唯一的32位md5
    ---------
    @param *args: 参与联合去重的值
    ---------
    @result: 7c8684bcbdfcea6697650aa53d7b1405
    """

    m = hashlib.md5()
    for arg in list_str:
        m.update(str(arg).encode())

    return m.hexdigest()


def get_date_list(date_str, date_format='%Y%m%d'):
    """
    获取给定日期到当天的日期list
    """
    import pandas as pd
    date_list = []
    today_str = datetime.datetime.today().strftime(date_format)

    default_date_str = today_str
    if date_str == '':
        date_list.append(default_date_str)
    else:
        weekday_list = pd.bdate_range(date_str, default_date_str).date
        date_list = [x.strftime(date_format) for x in weekday_list]
    return date_list

def parse_url_join(base, url_params: dict):
    """
    组合url_base + url_params
    """
    url_params_str = ''
    for para_k, para_v in url_params.items():
        url_params_str += para_k + '=' + str(para_v) + '&'
    url = base + url_params_str[:-1]
    return url

def check_trade_date(exchange_, date_str):
    """
     thicket(jindefund)-dataset 数据集查询 交易日
    检查指定市场，指定日期是否为交易日
    获取大于等于目标日期的第一个交易日，比对是否为目标日

    param: exchange_  str  ["SS","HK"]
    param: date_str   str  %Y%m%d

    """
    import thicket.dataset.environment as environment
    # 也可导入config     env = environment.from_config(dataset_cfg_path)
    from thicket.dataset.config import ServerInfo

    import warnings
    warnings.filterwarnings("ignore")
    for i in range(3):
        try:
            env = environment.Environment(servers={'main': ServerInfo(name='main', server='172.30.17.31:50051',
                                                                      token='None', timeout=30)},
                                          default_server='main', token=None, timeout=30, debug=False)
            api = env.new_api("main")
            api.auth()
            sql = f"select top 1 Date from tradecalendar " \
                  f"where ExchID = '{exchange_}' and Date >= '{date_str}' order by Date"
            res = api.query(sql)
            latest_date = res.iloc[0, 0]
            return True if latest_date == date_str else False
        except Exception as e:
            time.sleep(2)
            if i >= 2:
                raise Exception(f"get tradecalendar error  :{e}")

def split_call_content(content: str):
    """
    电话信息切割， data_type, sub_data_type, date_str, remind_info
    每个长度不超过32个字节
    切割规则，优先按空格分割,未划分为3段或者4段，检查字符长度按顺序平均切割
    """

    data_type, sub_data_type, date_str, remind_info = '', '', '', ''

    content_l = content.split(" ")

    final_list = [t.strip() for t in content_l if t.strip()]

    if len(final_list) == 4:
        data_type, sub_data_type, date_str, remind_info = final_list
    elif len(final_list) == 3:
        data_type, sub_data_type, date_str = final_list
    else:
        content_len = len(content)
        if content_len > 32 * 4:
            data_type = content[:32]
            sub_data_type = content[32:64]
            date_str = content[64:96]
            remind_info = content[96:128]
        else:
            average_len = content_len // 4
            last_len = content_len - 3 * average_len if content_len - 3 * average_len < 32 else 32
            data_type, sub_data_type, date_str, remind_info = content[:average_len], content[average_len:average_len * 2], content[average_len * 2:average_len * 3], content[average_len * 3:average_len * 3 + last_len]

    return data_type, sub_data_type, date_str, remind_info
