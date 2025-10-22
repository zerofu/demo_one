import json
import urllib.request
from requests.auth import HTTPBasicAuth
import requests as _requests
import traceback
import time
import cchardet
from onedatautilT.db.rediswrapper import RedisProxy
import logging


def download(url, file_download_path, headers={}, timeout=5, try_num=3, auth_user_name='', auth_password='',
             proxy=True, d_type='get', data={}, write_mode="wb"):
    r"""
        http请求下载文件
        :param:str url: [required]
        :param:str file_download_path: 下载文件存储位置 [required]
        :param:dict headers:
        :param:int timeout: 连接请求超时设置
        :param:int try_num: 请求失败重试次数，
        :param:str auth_user_name:
        :param:str auth_password:
        :param:bool proxy: 是否需要使用代理
        代理proxy的说明：使用返回407（验证失败）的情况，大概率是代理本身的白名单验证（切换或者加入白名单机器进行测试使用）;访问内网网站，不使用代理
        :param:str d_type: 下载方式 get && post
        :param data: (optional) Dictionary, list of tuples, bytes, or file-like
        object to send in the body of the :class:`Request` post_data.
        :param:write_mode 文件下载写入模式(open(f,mode=write_mode)) 默认 "wb"
        :return: bool download_res:下载结果

    """
    download_res = False
    try:

        res_content = requests(url, headers=headers, binary=True, timeout=timeout, try_num=try_num,
                               auth_user_name=auth_user_name, auth_password=auth_password, proxy=proxy, data=data,
                               request_type=d_type)

        with open(file_download_path, write_mode) as f:
            f.write(res_content)
        download_res = True
    except Exception as e:
        raise Exception(f"download_error:{e}")

    return download_res


def requests(url, headers={}, timeout=5, try_num=3, auth_user_name='', auth_password='', binary=False,
             proxy=True, need_content=True, request_type='get', data={}):
    res_content = ''
    request_info = {"url": url, "timeout": float(timeout)}
    if headers:
        request_info["headers"] = headers
    if auth_user_name and auth_password:
        auth = HTTPBasicAuth(auth_user_name, auth_password)
        request_info["auth"] = auth
    if data:
        request_info["data"] = data
    for i in range(int(try_num)):
        try:
            if proxy:
                request_info["proxies"] = RedisProxy.GetProxy()
            if request_type == 'get':
                res = _requests.get(**request_info)
            else:
                res = _requests.post(**request_info)

            if res.status_code != 200:
                if i == try_num - 1:
                    raise _requests.exceptions.RequestException(f"request_error:status_code {res.status_code}")
                continue
            if not need_content:
                return res
            if binary:
                res_content = res.content
            else:
                encoding_type = cchardet.detect(res.content)["encoding"]
                res_content = res.content.decode(encoding_type)
            return res_content
        except Exception as e:
            if i == try_num - 1:
                raise _requests.exceptions.RequestException(f"request_error:{str(e)}")
            continue
    return res_content


def get(url, headers={}, timeout=5, try_num=3, auth_user_name='', auth_password='', binary=True,
        proxy=False):
    r"""
    get请求获取响应对象
    :param:str url: [required]
    :param:dict headers:
    :param:int timeout: 连接请求超时设置
    :param:int try_num: 请求失败重试次数
    :param:str auth_user_name:
    :param:str auth_password:
    :param:bool binary: 是否需要返回二进制
    :param:bool proxy: 是否需要使用代理
    代理proxy的说明：使用返回407（验证失败）的情况，大概率是代理本身的白名单验证（切换或者加入白名单机器进行测试使用）;访问内网网站，不使用代理
    :return: requests (Response)
    """
    return requests(url, headers=headers, timeout=timeout, try_num=try_num, auth_user_name=auth_user_name,
                    auth_password=auth_password, binary=binary,
                    proxy=proxy, need_content=False, request_type='get')


def get_text(url, headers={}, timeout=5, try_num=3, auth_user_name='', auth_password='', binary=False,
             proxy=True):
    r"""
        get请求获取响应内容
        :param:str url: [required]
        :param:dict headers:
        :param:int timeout: 连接请求超时设置
        :param:int try_num: 请求失败重试次数，
        :param:str auth_user_name:
        :param:str auth_password:
        :param:bool binary: 是否需要返回二进制content
        :param:bool proxy: 是否需要使用代理
        代理proxy的说明：使用返回407（验证失败）的情况，大概率是代理本身的白名单验证（切换或者加入白名单机器进行测试使用）;访问内网网站，不使用代理
        :return: text : response.content.decode(chardet_type)
    """
    return requests(url, headers=headers, timeout=timeout, try_num=try_num, auth_user_name=auth_user_name,
                    auth_password=auth_password, binary=binary,
                    proxy=proxy, need_content=True, request_type='get')


def post(url, headers={}, timeout=5, try_num=3, auth_user_name='', auth_password='', proxy=True, data={}):
    r"""
        post请求
        :param:str url: [required]
        :param:dict headers:.
        :param:int timeout: 连接请求超时设置
        :param:int try_num: 请求失败重试次数
        :param:str auth_user_name:.
        :param:str auth_password:.
        :param:bool proxy: 是否需要使用代理
        代理proxy的说明：返回407（验证失败）的情况，大概率是代理本身的白名单验证（切换或者加入白名单机器进行测试使用）;访问内网网站，不使用代理
        :param data: (optional) Dictionary, list of tuples, bytes, or file-like
        object to send in the body of the :class:`Request` post_data.

        :return: res_content & requests (Response)
    """
    return requests(url, headers=headers, timeout=timeout, try_num=try_num, auth_user_name=auth_user_name,
                    auth_password=auth_password, proxy=proxy, need_content=False, data=data, request_type='post')


def post_text(url, headers={}, timeout=5, try_num=3, auth_user_name='', auth_password='', binary=False,
              proxy=True, data={}):
    r"""
        post请求获取content
        :param:str url: [required]
        :param:dict headers:.
        :param:int timeout: 连接请求超时设置
        :param:int try_num: 请求失败重试次数
        :param:str auth_user_name:.
        :param:str auth_password:.
        :param:bool proxy: 是否需要使用代理
        代理proxy的说明：返回407（验证失败）的情况，大概率是代理本身的白名单验证（切换或者加入白名单机器进行测试使用）;访问内网网站，不使用代理
        :param data: (optional) Dictionary, list of tuples, bytes, or file-like
        object to send in the body of the :class:`Request` post_data.
        :param:bool binary: 是否需要返回二进制content

        :return: text : response.content.decode(chardet_type)
    """
    return requests(url, headers=headers, timeout=timeout, try_num=try_num, auth_user_name=auth_user_name,
                    binary=binary,
                    auth_password=auth_password, proxy=proxy, need_content=True, data=data, request_type='post')
