import base64
import hashlib

import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

# ============================================================
# 学车不 APP 登录脚本
# ============================================================

LOGIN_URL = "https://api.xuechebu.com/usercenter/userinfo/login"
AES_KEY = "130b57bb52f17fd8"
IMEI_PREFIX = "XQ-"
HEADERS = {
    "User-Agent": "android_xuechebu;v12.6.0;phone:A142P:16;",
    "Content-Type": "application/x-www-form-urlencoded",
    "Connection": "Keep-Alive",
}


def encrypt_phone(phone: str) -> str:
    """
    加密手机号
    算法: AES-128-CBC, PKCS7Padding
    密钥 = IV = AES_KEY (同一个 16 字节字符串)
    结果: Base64 编码后去除换行符
    """
    key = AES_KEY.encode("utf-8")
    cipher = AES.new(key, AES.MODE_CBC, iv=key)
    encrypted = cipher.encrypt(pad(phone.encode("utf-8"), AES.block_size))
    return base64.b64encode(encrypted).decode().replace("\n", "")


def decrypt_phone(encrypted_phone: str) -> str:
    """
    解密手机号（验证用）
    """
    from Crypto.Util.Padding import unpad

    key = AES_KEY.encode("utf-8")
    cipher = AES.new(key, AES.MODE_CBC, iv=key)
    ct = base64.b64decode(encrypted_phone)
    return unpad(cipher.decrypt(ct), AES.block_size).decode("utf-8")


def hash_password(password: str) -> str:
    """
    MD5 哈希密码（标准 MD5，hexdigest 格式）
    """
    return hashlib.md5(password.encode("utf-8")).hexdigest()


def make_imei(timestamp_ms: int, random_suffix: int) -> str:
    """
    生成设备标识符
    格式: XQ-{timestamp_ms}-{random_6digit}
    参考: DeviceUtils.setOnlyId() 中 Android 10+ 的逻辑
    """
    return f"{IMEI_PREFIX}{timestamp_ms}-{random_suffix:06d}"


def login(phone: str, password: str, imei: str, logintype: str = "7") -> dict:
    """
    执行登录请求并返回响应

    参数:
        phone:     手机号（明文，11位）
        password:  密码（明文）
        imei:      设备标识符
        logintype: 登录类型 "7"（LoginActivity.login）或 "8"（LoginUtil.newLogin）

    返回:
        API 响应的 JSON 数据
    """
    data = {
        "logintype": logintype,
        "imei": imei,
        "username": encrypt_phone(phone),
        "passwordmd5": hash_password(password),
    }

    response = requests.post(LOGIN_URL, headers=HEADERS, data=data)
    return response.json()


def main():
    """
    示例：使用学车不 APP 账号登录
    """
    import random
    import time

    phone = input("请输入手机号: ").strip()
    password = input("请输入密码: ").strip()
    password_md5 = hashlib.md5(password.encode()).hexdigest()
    imei = make_imei(int(time.time() * 1000), random.randint(0, 999999))

    print(f"\n--- 请求数据 ---")
    print(f"logintype: 7")
    print(f"imei: {imei}")
    print(f"username (加密后): {encrypt_phone(phone)}")
    print(f"passwordmd5: {password_md5}")
    print()

    try:
        result = login(phone, password, imei)
        print(f"服务器响应: {result}")

        code = result.get("code")
        message = result.get("message", "")

        if code == 0 or code == "0":
            data = result.get("data", {})
            print(f"\n✅ 登录成功!")
            print(f"   姓名: {data.get('XM', '')}")
            print(f"   驾校: {data.get('JXMC', '')}")
            print(f"   手机: {data.get('PHONENUM', '')}")
            print(f"   用户ID: {data.get('ID', '')}")
        elif code == 1 or code == "1":
            print(f"\n❌ 登录失败: {message}")
        else:
            type_code = str(result.get("type", ""))
            if type_code == "10001":
                print(f"\n⚠️  需要完善注册信息: {message}")
            elif type_code == "10002":
                print(f"\n⚠️  需要账号激活: {message}")
            else:
                print(f"\n❓ 未知响应: {result}")
    except Exception as e:
        print(f"\n网络错误: {e}")


if __name__ == "__main__":
    main()
