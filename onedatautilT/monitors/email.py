import smtplib
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email.header import Header
from email import encoders
from email.mime.multipart import MIMEMultipart


def sendmail(sub: str, content: str, to: list, sender: str = 'dataops@jindefund.com', payload_file: str = '',mailserver: str = 'mail.jinde.local'):
    """
        发送邮件
        :param:str sub: 主题 必填
        :param:str content: 邮件内容 必填
        :param:list to: 收件人列表 必填
        :param:str sender: 发件人  非必填 默认 dataops@jindefund.com
        :param:str mailserver:  非必填 默认 mail.jinde.local
        :param:str payload_file: 附件 文件路径 非必填
    """

    email = MIMEMultipart()
    email['Subject'] = sub  # 设置主题
    email['From'] = sender
    email['To'] = ";".join(to)
    msg = MIMEText(content, _subtype='html', _charset='gb2312')
    email.attach(msg)
    if payload_file:
        att1 = MIMEBase('application', 'octet-stream')
        att1.set_payload(open(payload_file, 'rb').read())
        payload_file_name = payload_file.split('\\')[-1]
        att1.add_header("Content-Disposition", "attachment", filename=Header(payload_file_name, "utf-8").encode())
        encoders.encode_base64(att1)
        email.attach(att1)
    try:
        s = smtplib.SMTP()
        s.connect(mailserver)  # 连接smtp服务器
        s.sendmail(sender, to, email.as_string())  # 发送邮件
        s.close()
        return True
    except Exception as e:
        raise Exception(f"send email error :{e}")
