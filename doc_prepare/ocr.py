import os
import re
import torch
from PIL import Image
from modelscope import AutoProcessor, Qwen2VLForConditionalGeneration
from mineru_vl_utils import MinerUClient

# ================= 配置区域 =================
# 模型本地路径
MODEL_DIR = r"C:\Users\jjj\.cache\modelscope\hub\models\OpenDataLab\MinerU2.5-2509-1.2B"
# 爬虫下载的图片总目录
INPUT_BASE_DIR = "railway_standards_images"
# 解析后的 Markdown 存放目录
OUTPUT_BASE_DIR = "railway_parsed_markdowns"
# ===========================================

def sanitize_path(name):
    """处理非法文件名字符"""
    return re.sub(r'[\\/:*?"<>|]', '_', name).strip()

def process_all_standards():
    # 1. 初始化模型与处理器
    print("正在加载模型...")
    model = Qwen2VLForConditionalGeneration.from_pretrained(
        MODEL_DIR,
        torch_dtype="auto", 
        device_map="auto",
        trust_remote_code=True
    )
    processor = AutoProcessor.from_pretrained(
        MODEL_DIR,
        use_fast=True,
        trust_remote_code=True
    )
    client = MinerUClient(
        backend="transformers",
        model=model,
        processor=processor
    )

    if not os.path.exists(OUTPUT_BASE_DIR):
        os.makedirs(OUTPUT_BASE_DIR)

    # 2. 遍历每个标准的文件夹
    # 每个文件夹代表一个完整的铁路标准（包含多张图片）
    standard_folders = [f for f in os.listdir(INPUT_BASE_DIR) if os.path.isdir(os.path.join(INPUT_BASE_DIR, f))]
    
    for folder_name in standard_folders:
        std_path = os.path.join(INPUT_BASE_DIR, folder_name)
        output_file_path = os.path.join(OUTPUT_BASE_DIR, f"{sanitize_path(folder_name)}.md")
        
        # 如果已经转过了，可以跳过
        if os.path.exists(output_file_path):
            print(f"跳过已存在的标准: {folder_name}")
            continue

        print(f"\n>>> 正在处理标准: {folder_name}")
        
        # 获取图片并按页码排序 (0.png, 1.png...)
        img_files = [f for f in os.listdir(std_path) if f.endswith('.png')]
        img_files.sort(key=lambda x: int(x.split('.')[0]))

        all_pages_content = []

        for img_file in img_files:
            img_full_path = os.path.join(std_path, img_file)
            print(f"  - 正在解析第 {img_file.split('.')[0]} 页...")
            
            try:
                image = Image.open(img_full_path).convert("RGB")
                # 调用 MinerU2.5 进行视觉提取
                extracted_blocks = client.two_step_extract(image)
                
                page_text = []
                for block in extracted_blocks:
                    content = block.get("content")
                    # 安全检查：跳过 None 或 非字符串内容
                    if isinstance(content, str):
                        cleaned_content = content.strip()
                        if cleaned_content:
                            page_text.append(cleaned_content)
                
                # 将本页内容合并，中间加空行
                if page_text:
                    all_pages_content.append("\n\n".join(page_text))

            except Exception as e:
                print(f"    ❌ 处理图片 {img_file} 出错: {e}")

        # 3. 将该标准的所有页合并成一个文件保存
        if all_pages_content:
            with open(output_file_path, "w", encoding="utf-8") as f:
                # 页面之间可以用 --- 分割线隔开，也可以直接用双换行
                f.write("\n\n---\n\n".join(all_pages_content))
            print(f"✅ 转换完成: {output_file_path}")

if __name__ == "__main__":
    # 使用 no_grad 减少显存占用
    with torch.no_grad():
        process_all_standards()