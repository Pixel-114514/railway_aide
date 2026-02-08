import requests
import os
import img2pdf
import time
import re

# 配置区域
SEARCH_KEYWORD = "铁路"  # 搜索关键词
MAX_PAGES = 1               # 想要抓取的搜索结果页数（每页15条）
DOWNLOAD_DIR = "railway_standards_pdf" # 下载保存的文件夹

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}

def sanitize_filename(filename):
    """处理非法文件名字符"""
    return re.sub(r'[\\/:*?"<>|]', '_', filename)

def download_one_standard(pk, std_no, std_name):
    """下载单个标准并转换为PDF"""
    full_name = sanitize_filename(f"{std_no}_{std_name}")
    pdf_path = os.path.join(DOWNLOAD_DIR, f"{full_name}.pdf")
    
    if os.path.exists(pdf_path):
        print(f"跳过已存在: {full_name}")
        return

    print(f"正在启动下载: {full_name}")
    
    temp_img_dir = "temp_images"
    if not os.path.exists(temp_img_dir):
        os.makedirs(temp_img_dir)

    image_paths = []
    page = 0

    while True:
        # 这里的 pk 就是你在 URL 里看到的那个长字符串
        img_url = f"https://hbba.sacinfo.org.cn/hbba_onlineRead_page/{pk}/{page}.png"
        try:
            # 必须带上 Referer
            headers["Referer"] = f"https://hbba.sacinfo.org.cn/attachment/onlineRead/{pk}"
            resp = requests.get(img_url, headers=headers, timeout=10)
            
            if resp.status_code == 200:
                img_file = os.path.join(temp_img_dir, f"{page}.png")
                with open(img_file, "wb") as f:
                    f.write(resp.content)
                image_paths.append(img_file)
                page += 1
                # 稍微控制速度
                time.sleep(0.01)
            elif resp.status_code == 404:
                break
            else:
                print(f"  - 第 {page} 页请求失败 (Code: {resp.status_code})")
                break
        except Exception as e:
            print(f"  - 发生错误: {e}")
            break

    if image_paths:
        try:
            with open(pdf_path, "wb") as f:
                f.write(img2pdf.convert(image_paths))
            print(f"  - ✅ 成功保存: {full_name}.pdf (共 {page} 页)")
        except Exception as e:
            print(f"  - ❌ 合并PDF失败: {e}")
        
        # 清理临时图片
        for p in image_paths:
            if os.path.exists(p):
                os.remove(p)
    else:
        print(f"  - ⚠️ 未能获取到图片内容")

def main():
    if not os.path.exists(DOWNLOAD_DIR):
        os.makedirs(DOWNLOAD_DIR)

    search_url = "https://hbba.sacinfo.org.cn/stdQueryList"
    
    for current_page in range(1, MAX_PAGES + 1):
        print(f"\n--- 正在读取搜索结果第 {current_page} 页 ---")
        payload = {
            "current": current_page,
            "size": 15,
            "key": SEARCH_KEYWORD,
            "status": "现行"
        }
        
        try:
            res = requests.post(search_url, data=payload, headers=headers)
            data = res.json()
            records = data.get("records", [])
            
            if not records:
                print("没有更多数据了。")
                break

            for item in records:
                pk = item.get("pk") # 这个就是下载用的 ID
                std_no = item.get("stdNo")
                std_name = item.get("chName")
                
                # 执行下载
                download_one_standard(pk, std_no, std_name)
                # 每下载完一本，休息一下，防止被封IP
                time.sleep(2)

        except Exception as e:
            print(f"获取列表失败: {e}")
            break

if __name__ == "__main__":
    main()