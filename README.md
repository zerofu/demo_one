# onedatautil



pip install onedatautil --prefer-binary -i http://pypi:8081 --trusted-host pypi 

安装前建议 python -mpip install --upgrade pip


## 连接请求
### 1.1 sql_server & mysql
```py
from onedatautil.db import Db
Db(connect_url).query(sql)  # 支持加密串和明文链接
# Db(connect_url).engine  为原生sqlalchemy engine
```
### 1.2 sftp
```py
from onedatautil.utils.sftp import Sftp
Sftp(sftp_host, sftp_port, sftp_user, sftp_password).get(remote_path, out_path)
```
### 1.3 ftp
```py
from onedatautil.utils.ftp import Ftp
Ftp(ftp_host, ftp_port, ftp_user, ftp_password).get(remote_path, out_path)
```
### 1.4 http
```py
from onedatautil.utils import http
http.get_text(url)
"""
    get请求获取响应内容
    :param:str url: [required]
    :param:dict headers:
    :param:int timeout: 连接请求超时设置 默认5s
    :param:int try_num: 请求失败重试次数，默认3
    :param:str auth_user_name:
    :param:str auth_password:
    :param:bool binary: 是否需要返回二进制content
    :param:bool proxy: 是否需要使用代理 默认True 
    代理proxy的说明：使用返回407（验证失败）的情况，大概率是代理本身的白名单验证（切换或者加入白名单机器进行测试使用）;访问内网网站，不使用代理
    :return: text : response.content.decode(chardet_type)
"""
```


## 监控警报（邮件电话pipeline)

### 2.1 邮件(send_email)
```py
from onedatautil.monitors import sendmail
sendmail(sub, content, to)
"""
    发送邮件
    :param:str sub: 主题 必填
    :param:str content: 邮件内容 必填
    :param:list to: 收件人列表 必填
    :param:str sender: 发件人  非必填 默认 dataops@jindefund.com
    :param:str mailserver:  非必填 默认 mail.jinde.local
    :param:str payload_file: 附件 文件路径 非必填
    :param:bool debug:  默认False
"""
```
### 2.2 电话(call_telephone)
```py
from onedatautil.monitors import callalert
callalert(message, contact, optname)
"""
    :param:str message: 电话内容 可按空格划分段，建议分3-4段
    :param:str contacts: 接收人 必填 必须是公司员工的域名，即邮箱'@'符号前面的名字，无法在公司通讯录查到的名字，无法拨打电话
    :param:str optname: 发起人  必填 用来记录电话发起人，便于以后查询

    :param:str send_time: 电话拨打时间  非必填 默认为立即打出；支持定时电话功能，需要给出日期+时间(格式%Y-%m-%d %H:%M:%S)，eg: send_time= time.strftime("%Y-%m-%d", time.localtime()) + " 18:00:00"
    :param:str Memo: 备注 非必填 用来记录打电话的备注，便于以后查询，可为空

"""

```
### 2.3 pipeline signal report （信号上报） & 查询信号最新状态
```py
from onedatautil.monitors import pipeline
from onedatautil.utils.pipe_utils import GetLastSignalState
pipeline.signal_set(project_type, project_name, gen_state, file_size, info,next_report_time)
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

# 查询某一信号最新状态
GetLastSignalState(signal_name)
```


### 2.4 pipeline监控文件 file report
```py
# 直接自定义上报(文件上报）
from onedatautil.monitors import pipeline
pipeline.file_report(project_type, project_name, gen_state, file_size, info,next_report_time)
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

# 检测上报

```