import os.path
import pandas as pd
import pendulum


def check_and_report_log(program_name, download_file='', insert_db='', data_num=None,
                         check_res=None, log_path=None):
    """
    检查程序运行结果，写入汇总日志 格式 f"{now_time},{state},{program_name},file:{download_file},file_size:{file_size},db:{insert_db},data_insert:{data_num}"
    输入 程序名称， 落地数据： 检查落地数据是否存在，数据量是否满足阈值(可通过传入pipe上报结果判断数据是否正常)
    :param:str program_name: 程序名称（airflow程序对应dag_id)
    :param:str download_file: 落地文件
    :param:str insert_db: 落地数据库
    :param:int data_num:  数据量（数据写入固定文件或者数据库，需要记录新增条数
    :param:str log_path: 上报日志路径 默认（base_config） \\sh-gds-nas1\dataops$\dags\logs\daily
    :param:bool check_res: 指定程序运行状态
    """
    program_result = True if check_res is None else check_res
    file_size = ''
    # 落地 文件
    if download_file:
        if os.path.exists(download_file):
            file_size = os.path.getsize(download_file)
            if download_file.endswith(".csv") and data_num is None:
                df = pd.read_csv(download_file)
                data_num = df.shape[0]
        else:
            program_result = False

    # 落地 数据库
    if insert_db and not data_num:
        program_result = False

    # insert_log
    now_time = pendulum.now().format("YYYY-MM-DD HH:mm:ss")
    state = "INFO" if program_result else "WARNING"
    log_path = log_path or r'\\sh-gds-nas1\dataops$\dags\logs\daily'
    log_path = os.path.join(log_path, now_time[:4])
    if not os.path.exists(log_path):
        os.mkdir(log_path)
    log_file = os.path.join(log_path, f'mylog_{now_time[:10].replace("-", "")}.log')
    # 程序名称 ，落地数据信息（包括数据名称和大小），判断状态
    log_line = f"{now_time},{state},{program_name},file:{download_file},file_size:{file_size},db:{insert_db},db_insert:{data_num}"
    with open(log_file, 'a+') as f:
        f.writelines(log_line + '\n')
