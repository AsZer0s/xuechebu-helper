"""
学车不 APP - 理论视频模块
===========================

API 端点:
  GET  /videoApiNew/SpPlay/GetIndexInfo?           - 首页信息（学习进度摘要）
  GET  /videoApiNew/SpPlay/GetChapterInfo?km=4     - 获取章节列表
  GET  /videoApiNew/SpPlay/GetChapterInfoByID?id=  - 获取章节详情
  POST /videoApiNew/SpPlay/SetPlayProgress         - 上报播放进度（参数加密，见下方说明）
  GET  /videoApiNew/SpGuide/GetGuideList           - 获取引导列表
  GET  /videoApiNew/SpOutline/GetOutlineList       - 获取大纲列表
  GET  /videoApiNew/SpKnowledge/GetKnowledgeList   - 获取知识点列表
  POST /videoApiNew/SpKnowledge/OptCollect         - 收藏/取消收藏
  POST /videoApiNew/SpReply/AddComment             - 添加评论
  GET  /videoApiNew/SpReply/GetCommentList         - 获取评论列表
  POST /videoApiNew/SpReply/OptPraise              - 点赞
  /videoapi/video/GetVideoToken                    - 获取视频播放 token
"""

import base64
import hashlib
import json

import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

AES_KEY = "130b57bb52f17fd8"
LOGIN_URL = "https://api.xuechebu.com/usercenter/userinfo/login"
VIDEO_BASE = "https://xuexiapi.xuechebu.com"

HEADERS = {
    "User-Agent": "android_xuechebu;v12.6.0;phone:A142P:16;",
    "Content-Type": "application/x-www-form-urlencoded",
    "Connection": "Keep-Alive",
}


def encrypt_phone(phone: str) -> str:
    key = AES_KEY.encode("utf-8")
    cipher = AES.new(key, AES.MODE_CBC, iv=key)
    encrypted = cipher.encrypt(pad(phone.encode("utf-8"), AES.block_size))
    return base64.b64encode(encrypted).decode().replace("\n", "")


def _make_imei() -> str:
    import random
    import time

    return f"XQ-{int(time.time() * 1000)}-{random.randint(100000, 999999)}"


def login(
    phone: str,
    password_md5: str,
    imei: str = None,
) -> requests.Session:
    if imei is None:
        imei = _make_imei()
    session = requests.Session()
    data = {
        "logintype": "7",
        "imei": imei,
        "username": encrypt_phone(phone),
        "passwordmd5": password_md5,
    }
    resp = session.post(LOGIN_URL, headers=HEADERS, data=data)
    return session


# ============================================================
# 视频模块 API
# ============================================================
def get_index_info(session: requests.Session) -> dict:
    """获取首页学习进度摘要
    返回: KM(科目), WCXS(完成学时), ZXS(总学时), ModuleName, ModuleRemark 等
    """
    r = session.get(f"{VIDEO_BASE}/videoApiNew/SpPlay/GetIndexInfo", headers=HEADERS)
    return r.json()


def get_chapter_info(session: requests.Session, km: str = "4") -> dict:
    """获取指定科目的章节视频列表
    km: 1=科目一, 4=科目四
    返回: 包含 ChapterList 数组，每项有 ID, KSMC(课时名), ZJMC(章节名), TITLE(标题), SFJS(是否完成), JSRS(完成人数)
    """
    r = session.get(
        f"{VIDEO_BASE}/videoApiNew/SpPlay/GetChapterInfo",
        headers=HEADERS,
        params={"km": km},
    )
    return r.json()


def get_chapter_detail(session: requests.Session, chapter_id: str) -> dict:
    """获取章节详情（包含视频播放所需信息）
    返回: VID, SPID, KM, psign(播放签名), appID, QuestionIDS 等
    """
    r = session.get(
        f"{VIDEO_BASE}/videoApiNew/SpPlay/GetChapterInfoByID",
        headers=HEADERS,
        params={"id": chapter_id},
    )
    return r.json()


def get_video_token(session: requests.Session) -> dict:
    """获取视频播放 token（SDK 加密串）"""
    r = session.get(f"{VIDEO_BASE}/videoapi/video/GetVideoToken", headers=HEADERS)
    return r.json()


# ============================================================
# 学时上报 (SetPlayProgress)
# ============================================================
# 参数说明:
#   Type:            上报类型 (3=进度更新, 4=标记完成)
#   km:              科目 (1=科目一, 4=科目四)
#   Id:              章节 ID (从 GetChapterInfo 获取)
#   thisWatchTime:   本次已观看秒数
#   thisWatchLocation: 当前播放位置（秒）
#   beforeWatchTime: 之前已观看秒数
#   os:              操作系统 (an=Android)
#   version:         APP 版本号


def set_play_progress(
    session: requests.Session,
    chapter_id: str,
    km: str = "4",
    this_watch_time: int = 0,
    this_watch_location: int = 0,
    before_watch_time: int = 0,
    video_type: str = "3",
    app_version: str = "12.6.0",
) -> dict:
    """上报视频播放进度（Type=3 进度 / Type=4 标记完成）"""
    params = {
        "Type": video_type,
        "km": km,
        "thisWatchTime": str(this_watch_time),
        "os": "an",
        "thisWatchLocation": str(this_watch_location),
        "Id": chapter_id,
        "version": app_version,
        "beforeWatchTime": str(before_watch_time),
    }
    r = session.get(
        f"{VIDEO_BASE}/videoApiNew/SpPlay/SetPlayProgress",
        headers=HEADERS,
        params=params,
    )
    return r.json()


def finish_chapter(
    session: requests.Session,
    chapter_id: str,
    km: str = "4",
    duration: int = 1800,
) -> dict:
    """标记章节为已完成（Type=4）"""
    return set_play_progress(
        session,
        chapter_id,
        km=km,
        this_watch_time=duration,
        this_watch_location=duration,
        video_type="4",  # Type=4 = 标记完成
    )


# ============================================================
# 主程序
# ============================================================
def main():
    # 登录
    phone = input("请输入手机号: ").strip()
    password = input("请输入密码: ").strip()
    password_md5 = hashlib.md5(password.encode()).hexdigest()

    print("登录中...")
    session = login(phone, password_md5)

    # 获取首页信息
    print("\n=== 学习进度 ===")
    info = get_index_info(session)
    if info.get("code") == 0:
        d = info["data"]
        print(f"  科目: {d.get('KM', '')}")
        print(f"  完成学时: {d.get('WCXS', '')}/{d.get('ZXS', '')}")
        print(f"  模块状态: {d.get('ModuleState', '')}")
        print(f"  模块名: {d.get('ModuleName', '')}")
        print(f"  备注: {d.get('ModuleRemark', '')}")

    # 示例 获取科目四的视频列表
    print("\n=== 科目四 章节列表 ===")
    chapters = get_chapter_info(session, "4")
    if chapters.get("code") == 0:
        data = chapters["data"]
        print(f"当前进度: {data.get('KSMC', '')} - {data.get('ZJMC', '')}")
        print(f"已完成: {'是' if data.get('SFJS') == '1' else '否'}")
        print(f"已学时间: {data.get('XBSJ', '0')}秒")
        print()
        print("全部章节:")
        for ch in data.get("ChapterList", []):
            done = "✅" if ch.get("SFJS") == "1" else "⬜"
            print(
                f"  {done} [{ch['ID']}] {ch['KSMC']} - {ch['ZJMC']} - {ch['TITLE']} ({ch['JSRS']})"
            )

    # 获取第一个未完成的章节详情
    print("\n=== 继续学习 ===")
    detail = get_chapter_detail(session, data["ID"])
    if detail.get("code") == 0:
        d = detail["data"]
        print(f"  课时: {d.get('KSMC', '')} - {d.get('ZJMC', '')}")
        print(f"  SPID: {d.get('SPID', '')}")
        print(f"  VID: {d.get('VID', '')}")
        print(f"  appID: {d.get('appID', '')}")
        print(f"  问题IDs: {d.get('QuestionIDS', '')}")
        print(f"  SFJS: {d.get('SFJS', '')}")
        if d.get("psign"):
            print(f"  psign (前50字符): {d['psign'][:50]}...")


if __name__ == "__main__":
    main()
