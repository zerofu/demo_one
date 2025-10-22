import traceback
import pandas as pd
from sqlalchemy import create_engine
import jdmssql
import pyodbc


def parse_jdmssql_JdInvcipher(connect_info):
    info = connect_info.split(" ")
    pwd = info[-1]
    user = info[-2]
    db = info[0].split("@")[-1]
    if '\\' in info[0].split('@')[0].replace('tcp:', ''):

        ip = info[0].split('@')[0].replace('tcp:', '').split("\\")[0].strip()
        ip_db = info[0].split('@')[0].replace('tcp:', '').split("\\")[-1].strip()
        host = info[0].split('@')[0].replace('tcp:', '').split("\\")[0].strip() + "\\" + \
               info[0].split('@')[0].replace('tcp:', '').split("\\")[-1].strip()
        connect_url = fr"mssql+pymssql://{user}:{pwd}@{ip}\{ip_db}/{db}"
    else:
        ip = info[0].split('@')[0].replace('tcp:', '')
        connect_url = fr"mssql+pymssql://{user}:{pwd}@{ip}/{db}"

    return connect_url


def find_sqlserver_odbc_driver():
    """
    查找系统中已安装的 Microsoft ODBC Driver for SQL Server。
    返回推荐的驱动名称（优先选择版本高的）。
    如果未找到，返回 None。
    """
    drivers = pyodbc.drivers()

    # 定义推荐顺序（从高到低）
    preferred_drivers = [
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
    ]

    installed = set(drivers)
    for driver in preferred_drivers:
        if driver in installed:
            driver = driver.replace(" ","+")
            return driver

    return None


class Db():
    def __init__(self, connect_url: str = '', echo=False
                 , **kwargs):
        """
        :param:str connect_url: 数据库连接 url or jd_connect_str eg: mssql+pymssql://user_name:user_password@local_host\test

        """
        self.connect_url = connect_url
        self.pyodbc_driver = find_sqlserver_odbc_driver()
        self.engine = self._make_engine(echo=echo, **kwargs)

    def _make_engine(self, echo=False, **kwargs):
        if '/' not in self.connect_url:
            info = jdmssql.JDMSSQLHELPER(self.connect_url)
            if '_JDMSSQLHELPER__user' in dir(info):

                if not info._JDMSSQLHELPER__port:
                    self.connect_url = f"mssql+pymssql://{info._JDMSSQLHELPER__user}:{info._JDMSSQLHELPER__pwd}@{info._JDMSSQLHELPER__host}/{info._JDMSSQLHELPER__db}"
                else:
                    self.connect_url = f"mssql+pymssql://{info._JDMSSQLHELPER__user}:{info._JDMSSQLHELPER__pwd}@{info._JDMSSQLHELPER__ip}/{info._JDMSSQLHELPER__db}"
            else:
                JdInvcipher = jdmssql.JDSQLAPI_BASE.JdInvcipher(self.connect_url)
                self.connect_url = parse_jdmssql_JdInvcipher(JdInvcipher)
            # print(self.connect_url)
        if self.pyodbc_driver:
            self.connect_url = self.connect_url.replace("pymssql",
                                                        "pyodbc") + f'?driver={self.pyodbc_driver}&TrustServerCertificate=yes'

        return create_engine(self.connect_url, echo=echo, **kwargs)
        #
        # try:
        #     engine = create_engine(self.connect_url, echo=echo, **kwargs)
        #     tes_con = engine.connect()
        #     return engine
        # except:
        #     self.connect_url = self.connect_url.replace("pymssql",
        #                                                 "pyodbc") + f'?driver={self.pyodbc_driver}&TrustServerCertificate=yes'
        #     return create_engine(self.connect_url, echo=echo, **kwargs)

    def query(self, sql) -> pd.DataFrame:
        """
        sql获取数据 return pandas.DataFrame
        """
        with self.engine.connect() as con:
            return pd.read_sql(sql, con=con) if self.engine is not None else None

    def to_sql(self, dataframe: pd.DataFrame, table, if_exists='append', index=False, **kwargs):
        """
        dataframe 插入更新数据库
        :param:if_exists : 插入更新逻辑 只支持 {'fail', 'replace', 'append'}, default 'append'
            - fail: If table exists, do nothing.
            - replace: If table exists, drop it, recreate it, and insert data.
            - append: If table exists, insert data. Create if does not exist.
        :param:index : boolean, default False Write DataFrame index as a column.
        :param: kwargs pd.DataFrame.to_sql() other args
        """
        with self.engine.connect() as con:
            return dataframe.to_sql(table, con, if_exists=if_exists, index=index,
                                    **kwargs) if self.engine is not None else None


if __name__ == '__main__':
    connect_str = '82D3EE7D025C5646C1DC7D48771302E9B30090A64812EA8DD3574F7ADA0DC9983BFE61FDAD4AB0313C68C8CCACBA71ACA83692FF4AE7E8FB1293759DCBAE9B5B'
    db_c = Db(connect_str)
