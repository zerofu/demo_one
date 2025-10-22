import traceback
import time
import json
from OnedatautilT.utils import http
from OnedatautilT import split_call_content


def callalert(message: str, contact: str, optname: str, send_time: str = '', memo: str = '', temp_n: str = '2'):
    """

    :param:str message: 电话内容文本 建议按空格分割3-4段信息（每段长度不超过32字节），文本未分割会按长度平均分割3段
    :param:str contacts: 接收人 必填 必须是公司员工的域名，即邮箱'@'符号前面的名字，无法在公司通讯录查到的名字，无法拨打电话
    :param:str optname: 发起人  必填 用来记录电话发起人，便于以后查询

    :param:str send_time: 电话拨打时间  非必填 默认为立即打出；支持定时电话功能，需要给出日期+时间(格式%Y-%m-%d %H:%M:%S)，eg: send_time= time.strftime("%Y-%m-%d", time.localtime()) + " 18:00:00"
    :param:str Memo: 备注 非必填 用来记录打电话的备注，便于以后查询，可为空
    :param:str temp_n: 告警模板编号 默认为 '2' 通用模板 ; '4' 为线路告警专用模板 ; '5' 服务器告警（服务器不可达，服务器被重启）专用模板

    """
    sysname, moudle, message_detail, remind_info = split_call_content(message)

    url = 'http://172.30.16.47:9997'
    data = {}
    data['TemplateParas'] = f"{sysname}|{moudle}|{message_detail}" if not remind_info else f"{sysname}|{moudle}|{message}|{remind_info}"
    data['TemplateNO'] = temp_n
    data['Contact'] = contact
    data['SendTime'] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()) if not send_time else send_time
    data['Memo'] = memo
    data['OptName'] = optname

    headers = {'Content-Type': 'application/json'}
    datas = json.dumps(data)
    call_res = False
    try:
        response = http.post(url, headers=headers, data=datas, proxy=False)
        if int(response.status_code) == 200:
            call_res = True
    except Exception as e:
        raise Exception(f"callalert_error:{e}")
    return call_res
