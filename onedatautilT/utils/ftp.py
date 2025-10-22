import os
import traceback
import time
import ftplib
import datetime
from typing import Any, Optional


class Ftp():
    def __init__(self, ftp_host, ftp_port, ftp_user, ftp_password, debug=False, **kwargs):
        self.ftp_host = ftp_host
        self.ftp_port = ftp_port
        self.ftp_user = ftp_user
        self.ftp_password = ftp_password
        self.extra_option = kwargs
        self.debug = debug
        self.ftp_con = self.connect()

    def connect(self):
        ftp_con = ftplib.FTP()
        try:
            ftp_con.connect(self.ftp_host, self.ftp_port, timeout=30)
            ftp_con.login(self.ftp_user, self.ftp_password)
            return ftp_con
        except Exception as e:
            raise Exception(f"ftp_connect_error:{e}")

    def get(self, remote_path: str, out_path: str, update_version=False):
        """
            Transfers the remote file to a local location.
            :param remote_path: full path to the remote file
            :param out_path: full path to the local file
        """
        load_res = False
        try:
            # 追踪文件更新情况
            if update_version and os.path.exists(out_path):
                # 1. 获取远端文件信息 2. 获取本地文件信息  3.比对（文件大小），一致的情况 不下载；不一致时，本地文件名打上时间戳，重新下载远端文件
                remote_path_info = self.get_fileinfo(remote_path)
                remote_file_size = remote_path_info.get("file_size")
                local_file_size = os.path.getsize(out_path)
                if remote_file_size != local_file_size:
                    his_file_name = '.'.join(out_path.split(".")[:-1]) + '_' + str(int(time.time())) + '.' + \
                                    out_path.split(".")[-1]
                    os.rename(out_path, his_file_name)
                else:
                    # 数据已下载 无更新
                    return True
            remote_path, remote_file_name = os.path.split(remote_path)
            self.ftp_con.cwd(remote_path)
            buf_size = 1024  # 设置的缓冲区大小
            ftp_file_list = self.ftp_con.nlst()
            if remote_file_name in ftp_file_list:
                file_obj = open(out_path, "wb")
                file_handle = file_obj.write
                self.ftp_con.retrbinary("RETR %s" % remote_file_name, file_handle, buf_size)
                file_obj.close()
                self.ftp_con.quit()
                load_res = True
        except Exception as e:
            raise Exception(f"ftp_download_error:{e}")
        return load_res

    def get_dir(self, remote_dir, out_dir, update_version=False):
        try:
            dir_files = self.ftp_con.nlst(remote_dir)
            for f in dir_files:
                file_name = os.path.split(f)[-1]
                out_file = os.path.join(out_dir, file_name)
                self.get(f, out_file, update_version)
        except Exception as e:
            raise Exception(f"get dir :{remote_dir} error,reason:{e}")

    def put(self, local_path: str, remote_path: str):
        """
            Transfers a local file to the remote location.
            :param local_path: full path to the local file
            :param remote_path: full path to the remote file
        """
        load_res = False
        try:
            input_handle = open(local_path, 'rb')
            remote_path, remote_file_name = os.path.split(remote_path)
            self.ftp_con.cwd(remote_path)
            self.ftp_con.storbinary(f'STOR {remote_file_name}', input_handle)
            input_handle.close()
            self.ftp_con.quit()

        except Exception as e:
            raise Exception(f"ftp_put_error:{e}")

        return load_res

    def put_dir(self,local_path: str, remote_path: str, mkdir=False):
        """
        :param mkdir :mkdir remote_dir if remote_dir not exists
        """
        try:
            if mkdir:
                try:
                    remote_list_file = self.ftp_con.nlst(remote_path)
                except Exception as e:
                    self.ftp_con.mkd(remote_path)
            for file in os.listdir(local_path):
                self.put(os.path.join(local_path,file),os.path.join(remote_path,file))
        except Exception as e:
            raise Exception(f"put_dir error:{remote_path},reason:{e}")

    def get_fileinfo(self, file_path: str):
        """
        get fileinfo
        return {"file_size":file_size, "file_lastmodified_time":file_mod_time}
        """
        file_size = self.get_size(file_path)
        file_mod_time = self.get_mod_time(file_path)
        return {"file_size": file_size, "file_lastmodified_time": file_mod_time}

    def get_mod_time(self, path: str) -> datetime.datetime:
        """
        Returns a datetime object representing the last time the file was modified

        :param path: remote file path
        """
        ftp_mdtm = self.ftp_con.sendcmd('MDTM ' + path)
        time_val = ftp_mdtm[4:]
        # time_val optionally has microseconds
        try:
            return datetime.datetime.strptime(time_val, "%Y%m%d%H%M%S.%f")
        except ValueError:
            return datetime.datetime.strptime(time_val, '%Y%m%d%H%M%S')

    def get_size(self, path: str) -> Optional[int]:
        """
        Returns the size of a file (in bytes)

        :param path: remote file path
        """
        size = self.ftp_con.size(path)
        return int(size) if size else None
