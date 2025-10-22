import os
import onedatautilT.commons.common_fun as common
import fabric
import time

class Sftp():
    def __init__(self, sftp_host, sftp_port, sftp_user, sftp_password='', key_file='', min_filesize=0, debug=False,
                 **kwargs):
        self.sftp_host = sftp_host
        self.sftp_port = sftp_port
        self.sftp_user = sftp_user
        self.sftp_password = sftp_password
        self.key_file = key_file
        self.min_filesize = min_filesize
        self.debug = debug
        self.extra_option = kwargs
        self.sftp_con = self.connect()

    def connect(self):
        connect_kwargs = {}
        if self.sftp_password:
            connect_kwargs["password"] = self.sftp_password
        if self.key_file:
            connect_kwargs["key_filename"] = self.key_file

        try:
            sftp_con = fabric.Connection(host=self.sftp_host, port=self.sftp_port, user=self.sftp_user,
                                         connect_kwargs=connect_kwargs, connect_timeout=20)

            return sftp_con
        except Exception as e:
            raise Exception(f"sftp_connect_error:{e}")

    def get(self, remote_path, out_path, update_version=False):
        """
        Transfers the remote file to a local location.
        :param remote_path: full path to the remote file
        :param out_path: full path to the local file
        :param update_version: bool default False ; download with check file version

        """
        load_res = False
        try:
            if self.debug:
                print('---------start_load:%s-----------' % remote_path)
                print(f'load_path:{remote_path},out_path:{out_path}')
            # 追踪版本更新记录的处理，需当前已存在本地目标文件，比对远程文件信息（文件大小），若有更新，本地文件打上时间戳，再重新下载目标文件
            if update_version and os.path.exists(out_path):
                remote_file_info = self.get_file_info(remote_path)
                remote_file_size = remote_file_info.get("file_size")
                local_file_size = os.path.getsize(out_path)
                if remote_file_size != local_file_size:
                    his_file_name = '.'.join(out_path.split(".")[:-1]) + '_' + str(int(time.time())) + '.' + \
                                    out_path.split(".")[-1]
                    os.rename(out_path, his_file_name)
                else:
                    # 数据已下载且无更新
                    if self.debug:
                        print("data has download no update")
                    return True

            self.sftp_con.get(remote_path, out_path)
            if common.check_path(out_path, self.min_filesize):
                load_res = True
                file_size = os.path.getsize(out_path)
                print(f'load_success! {out_path},size:{file_size}')
        except Exception as e:
            raise Exception(f"sftp_get_error:{e}")
            # traceback.print_exc()
        if self.debug:
            print(f'download_over ,load_path:{remote_path},out_path:{out_path},load_res:{load_res}')

        return load_res

    def put(self, remote_full_path: str, local_full_path: str) -> None:
        """
        Transfers a local file to the remote location.

        :param remote_full_path: full path to the remote file
        :param local_full_path: full path to the local file
        """
        try:
            self.sftp_con.put(local_full_path, remote_full_path)
        except Exception as e:
            raise Exception(f"sftp_put_error:{e}")

    def get_file_info(self, remote_path):
        """
         return dict eg:{"file_size":, "file_lastmodified_time":}
        """
        sftp_cli = self.sftp_con.sftp()
        try:
            file_state = sftp_cli.stat(remote_path)
            file_size = file_state.st_size
            file_update_time = file_state.st_mtime
        except Exception as e:
            raise Exception(f"get_remote_file:{remote_path}  error,reason:{e}")
        return {"file_size": file_size, "file_lastmodified_time": file_update_time}

    def get_dir(self, remote_path, out_path, update_version=False):
        """
         get remote dir
        """
        try:
            sftp_cli = self.sftp_con.sftp()
            for file in sftp_cli.listdir(remote_path):
                self.get(os.path.join(remote_path, file), os.path.join(out_path, file), update_version)
        except Exception as e:
            raise Exception(f"get_dir {remote_path} error ,reason:{e}")

    def put_dir(self, remote_dir: str, local_dir: str, mkdir=False):
        """
        put local dir to remote dir
        :param mkdir :mkdir remote_dir if remote_dir not exists
        """
        try:
            if mkdir:
                sftp_cli = self.sftp_con.sftp()
                try:
                    sftp_cli.stat(remote_dir)
                except Exception as e:
                    sftp_cli.mkdir(remote_dir)
            for f in os.listdir(local_dir):
                self.put(os.path.join(remote_dir, f), os.path.join(local_dir, f))
        except Exception as e:
            raise Exception(f"put_dir {remote_dir} error ,reason:{e}")

