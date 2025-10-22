# -*- coding: utf-8 -*-
import redis as _redis
import json
import logging
from onedatautilT.config.redis_config import *
from onedatautilT.commons.common_fun import time_limited


@time_limited(exectime=2)
def _GetProxy(host, port, pwd):
    try:
        r = _redis.Redis(host=host, port=port, password=pwd, socket_connect_timeout=10)
        ret = r.randomkey()
        r.close()
        return json.loads(ret)
    except Exception as ex:
        print(f'Error when get random key on {host}:[{port}]: {ex}')
        logging.warning(f'Error when get random key on {host}:[{port}]: {ex}')
    raise Exception('All Proxy Source Failed.')


# 对于仅需要获取proxy而言 调用静态方法一行实现较为简洁
class RedisProxy:
    def __init__(self):
        pass

    @staticmethod
    def GetProxy():
        for host, port, pwd in [DEFAULT_REDIS_PROXY_READONLY, DEFAULT_REDIS_PROXY_ADMIN] + REDIS_PROXY_BAK_READONLY + REDIS_PROXY_BAK_ADMIN:
            try:
                ret = _GetProxy(host, port, pwd)
                if ret and isinstance(ret,dict):
                    return ret
            except Exception as e:
                continue


# 对于修改已有代码 使用这种方式可能会方便一些
class RedisWrapper:
    def __init__(self, db, readonly=False, specific=None, timeout=10):
        self.client = None
        self.db = db
        connects = self.GetPossibleConnection(readonly, specific)
        self.Connect(db, connects, timeout)

    def GetPossibleConnection(self, readonly=False, specific=None) -> list:
        tar_pool = []
        if specific:
            tar_pool.append(specific)
        else:
            if readonly:
                tar_pool.append(DEFAULT_REDIS_PROXY_READONLY)
                tar_pool += REDIS_PROXY_BAK_READONLY
            else:
                tar_pool.append(DEFAULT_REDIS_PROXY_ADMIN)
                tar_pool += REDIS_PROXY_BAK_ADMIN
        return tar_pool

    def Close(self):
        if self.client is not None:
            self.client.close()

    def Random(self):
        """获得随机key"""
        try:
            return json.loads(self.client.randomkey())
        except Exception as e:
            logging.warning(e)
        return None

    def Lpop(self, key):
        return json.loads(self.client.lpop(key))

    def Rpush(self, key, value):
        if isinstance(value, list):
            pipe = self.client.pipline()
            for v in value:
                pipe.rpush(key, v)
        else:
            self.client.rpush(key, value)

    def Lcnt(self, key):
        return self.client.llen(key)

    def Set(self, key, value):
        self.client.set(key, value)

    def Connect(self, db, connections, timeout):
        """指定特定的链接"""
        self.Close()
        for host, port, password in connections:
            try:
                pool = _redis.ConnectionPool(host=host,
                                             port=port,
                                             db=db,
                                             password=password,
                                             socket_connect_timeout=timeout)
                self.client = _redis.Redis(connection_pool=pool)
                logging.info(f'login redis: {host}:{port}[{db}]')
                break
            except Exception as ex:
                print(f'Error when get random key on {host}:[{port}]: {ex}')
                logging.warning(f'Error when get random key on {host}:[{port}]: {ex}')

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, tb):
        self.Close()


# 对于新写的任务 有下列方法
# 写法1 继承基类 实现initial和run方法, 再通过GenerateSeeder和Start调用
class RedisTaskManagerBase(RedisWrapper):
    def __init__(self, db, key, retry=0, readonly=False, specific=None):

        self.key = key
        self.retry_limit = retry
        self.retried = 0
        if db != 0:
            self.db = db
        else:
            raise ValueError('Db=0 is for proxy.')
        super(RedisTaskManagerBase, self).__init__(db, readonly, specific=specific)

    def GenerateSeeder(self):
        for seeder in self.initial():
            self.Rpush(self.key, seeder)

    def Start(self):
        failed = []
        while self.Lcnt(self.key) > 0:
            k = self.Lpop(self.key)
            flag = self.run(k)
            if not flag:
                failed.append(k)
        if self.retried < self.retry_limit:
            self.retried += 1
            for seeder in failed:
                self.Rpush(self.key, seeder)
            self.Start()
        return

    def initial(self) -> list:
        raise NotImplementedError

    def run(self, k) -> bool:
        raise NotImplementedError

    def process(self):
        self.GenerateSeeder()
        self.Start()


# 写法2 利用装饰器
def RedisSeeder(db, key, specific=None):
    def wrapper(func):
        def inner(*args, **kwargs):
            all_seeder = func(*args, **kwargs)
            with RedisWrapper(db, specific=specific) as r:
                for seeder in all_seeder:
                    r.Rpush(key, seeder)
            return all_seeder

        return inner

    return wrapper


def RedisTask(db, key: str, specific=None, retry=0):
    def wrapper(func):
        def inner(*args, **kwargs):
            fail_jobs = []
            retried = 0
            while retried < retry:
                with RedisWrapper(db, specific=specific) as r:
                    while r.Lcnt(key) > 0:
                        task = r.Lpop(key)
                        flag = func(task, *args, **kwargs)
                        if not flag:
                            fail_jobs.append(task)
                if not fail_jobs:
                    break
                with RedisWrapper(db, specific=specific) as r:
                    for seeder in fail_jobs:
                        r.Rpush(key, seeder)
                retried += 1

        return inner

    return wrapper


if __name__ == '__main__':
    a = RedisWrapper(0)
    print(a.Random())
