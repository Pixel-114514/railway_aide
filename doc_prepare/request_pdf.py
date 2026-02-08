import requests
import os
import time
import re

# ================= 配置区域 =================
SEARCH_KEYWORD = "铁路"          # 搜索关键词
MAX_PAGES = 1                   # 想要抓取的搜索结果页数
BASE_DOWNLOAD_DIR = "railway_standards_images" # 图片存放的总目录
# ===========================================

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}

def sanitize_filename(filename):
    """处理 Windows 文件夹非法字符"""
    return re.sub(r'[\\/:*?"<>|]', '_', filename).strip()

def download_one_standard(pk, std_no, std_name):
    """下载单个标准的所有图片并存入独立文件夹"""
    folder_name = sanitize_filename(f"{std_no}_{std_name}")
    standard_dir = os.path.join(BASE_DOWNLOAD_DIR, folder_name)
    
    # 如果文件夹已存在，说明可能下载过了
    if os.path.exists(standard_dir) and len(os.listdir(standard_dir)) > 0:
        print(f"跳过已存在: {folder_name}")
        return

    if not os.path.exists(standard_dir):
        os.makedirs(standard_dir)

    print(f"开始下载标准图片: {folder_name}")
    
    page = 0
    success_count = 0

    while True:
        img_url = f"https://hbba.sacinfo.org.cn/hbba_onlineRead_page/{pk}/{page}.png"
        try:
            # 必须带上 Referer 防盗链
            headers["Referer"] = f"https://hbba.sacinfo.org.cn/attachment/onlineRead/{pk}"
            resp = requests.get(img_url, headers=headers, timeout=15)
            
            if resp.status_code == 200:
                # 简单校验是否为图片格式
                if b"PNG" in resp.content[:10] or b"png" in resp.content[:10]:
                    img_file_path = os.path.join(standard_dir, f"{page}.png")
                    with open(img_file_path, "wb") as f:
                        f.write(resp.content)
                    success_count += 1
                    page += 1
                    # 抓取图片不需要太快，保护服务器
                    time.sleep(0.1) 
                else:
                    # 返回了 200 但不是图片（可能是报错页面），停止
                    break
            elif resp.status_code == 404:
                # 404 说明到最后一页了
                print(f"  - 下载完成，共 {success_count} 页")
                break
            else:
                print(f"  - 第 {page} 页请求异常 (Code: {resp.status_code})")
                break
        except Exception as e:
            print(f"  - 网络错误: {e}")
            break

def main():
    if not os.path.exists(BASE_DOWNLOAD_DIR):
        os.makedirs(BASE_DOWNLOAD_DIR)

    search_url = "https://hbba.sacinfo.org.cn/stdQueryList"
    
    for current_page in range(1, MAX_PAGES + 1):
        print(f"\n--- 正在检索搜索结果第 {current_page} 页 ---")
        payload = {
            "current": str(current_page),
            "size": "15",
            "key": SEARCH_KEYWORD,
            "status": "现行",
            "ministry": "",
            "industry": ""
        }
        
        try:
            res = requests.post(search_url, data=payload, headers=headers, timeout=15)
            if res.status_code != 200:
                print(f"请求失败: {res.status_code}")
                continue
                
            data = res.json()
            records = data.get("records", [])
            
            if not records:
                print("未找到匹配的标准数据。")
                break

            for item in records:
                pk = item.get("pk")
                std_no = item.get("stdNo")
                std_name = item.get("chName")
                
                download_one_standard(pk, std_no, std_name)
                # 每本标准下载完间隔一下
                time.sleep(1)

        except Exception as e:
            print(f"主程序异常: {e}")
            break

if __name__ == "__main__":
    main()