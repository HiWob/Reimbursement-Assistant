import pytesseract
from PIL import Image
from pathlib import Path
from typing import Union
import fitz
import easyocr
import cv2
from PIL import Image
import numpy as np
import re

class OCRProcessor:
    """处理图片和PDF文件的OCR识别类"""
    
    def __init__(self, lang='chi_sim+eng'):
        """
        初始化OCR处理器
        :param lang: OCR识别语言，默认中英文
        """
        self.lang = lang
        # 初始化easyocr读取器
        self.reader = easyocr.Reader(['en'])
        self.product_ids = []

    # easyocr处理图片的方法（可选）
    def easyocr_process_image(self, image_path: Union[str, Path]) -> str:
        """
        使用easyocr处理单张图片的OCR识别
        :param image_path: 图片文件路径
        :return: 识别的文本内容
        """
        try:
            path_str = str(image_path)
            img = cv2.imdecode(np.fromfile(path_str, dtype=np.uint8), cv2.IMREAD_COLOR)

            if img is None:
                img_pil = Image.open(image_path)
                img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
            if img is None:
                return "无法读取图片文件"
            
            result = self.reader.readtext(img, detail=0)
            pattern = r'BJ\d{6}(?:-\d+)?'

            # 提取所有匹配
            product_ids = re.findall(pattern, ' '.join(result))
            # 去重
            product_ids = list(product_ids)

            text = " ".join(result)
            return text.strip(), product_ids
        except Exception as e:
            return f"图片识别错误: {str(e)}"
    
    def process_image(self, image_path: Union[str, Path]) -> str:
        """
        处理单张图片的OCR识别
        :param image_path: 图片文件路径
        :return: 识别的文本内容
        """
        try:
            image = Image.open(image_path)
            pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
            text = pytesseract.image_to_string(image, lang=self.lang)
            # 去除多余的空白字符
            text = " ".join(text.split())
            return text.strip()
        except Exception as e:
            return f"图片识别错误: {str(e)}"
    
    def process_pdf(self, pdf_path: Union[str, Path]) -> str:
        """
        处理PDF文件的OCR识别
        :param pdf_path: PDF文件路径
        :param dpi: 转换分辨率，默认300
        :return: 识别的文本内容
        """
        doc = fitz.open(pdf_path)
        full_text = []
        for page in doc:
            text = page.get_text()
            if text.strip():
                full_text.append(text.strip())
            else:
                # 如果没有文本，尝试进行OCR识别
                pix = page.get_pixmap(dpi=300)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
                ocr_text = pytesseract.image_to_string(img, lang=self.lang)
                full_text.append(ocr_text.strip())
        return full_text
        
    
    def process_file(self, file_path: Union[str, Path]) -> str:
        """
        自动识别文件类型并处理
        :param file_path: 文件路径
        :return: 识别的文本内容
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            return "文件不存在"
        
        suffix = file_path.suffix.lower()
        
        if suffix == '.pdf':
            return self.process_pdf(file_path),""
        elif suffix in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']:
            #return self.process_image(file_path)
            print(file_path)
            text, product_ids = self.easyocr_process_image(file_path)
            #print("识别的产品ID:", product_ids)
            return text, product_ids
        else:
            return f"不支持的文件格式: {suffix}",""
        
    def process_folders(self, folder_path):
        """
        处理文件夹中的所有图片和PDF文件
        :param folder_path: 文件夹路径
        :return: 识别的文本内容列表
        """
        folder_path = Path(folder_path)
        if not folder_path.is_dir():
            return "提供的路径不是文件夹"
        
        results = []
        for file in folder_path.iterdir():
            print(f"正在处理文件: {file.name}")
            if file.suffix.lower() in ['.pdf', '.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']:
                text, product_ids = self.process_file(file)
                results.append((file.name, text))
                self.product_ids.extend(product_ids)
        print("所有识别的产品ID:", list(self.product_ids))
        return results, self.product_ids
    
    # 定义一个入口方法
    def run(self, path: Union[str, Path]) -> str:
        """
        处理单个文件或文件夹
        :param path: 文件或文件夹路径
        :return: 识别的文本内容
        """
        path = Path(path)
        if path.is_dir():
            return self.process_folders(path)
        else:
            return self.process_file(path)

# 示例用法
if __name__ == "__main__":
    ocr_processor = OCRProcessor()
    
    # 处理单个图片文件
    # image_text = ocr_processor.process_image("data/22333.jpg")
    # print("图片识别结果:")
    # print(image_text)
    
    # 处理单个PDF文件
    # pdf_text = ocr_processor.process_pdf(r"C:\Users\Administrator\Desktop\etsy12-1\面单.pdf")
    # print("PDF识别结果:")
    # print(pdf_text)
    
    # 处理文件夹中的所有文件
    folder_results, product_ids = ocr_processor.process_folders(r"C:\Users\Administrator\Desktop\2025年11月\Alice 10月份报销发票")
    for filename, text in folder_results:
        print(f"文件: {filename}\n识别结果:\n{text}\n")