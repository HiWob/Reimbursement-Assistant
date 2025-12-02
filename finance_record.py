# schemas/finance_record.py
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from tools import OCRProcessor
import os
from datetime import datetime
import csv

class FinanceRecord(BaseModel):
    date: str = Field(..., description="交易日期，格式为YYYY-MM-DD")
    description: str = Field(..., description="交易描述")
    amount: float = Field(..., description="交易金额，正数表示收入，负数表示支出")
    category: str = Field(..., description="交易类别，例如：餐饮、交通、购物等")
    currency: str = Field(default="CNY", description="货币类型，如CNY、USD等")

class FinaceAgent:
    def __init__(self, api_key: str = "sk-f5a2ff2c755146e2aa94525b683eb7a2", base_url: str = "https://api.deepseek.com/v1", 
                 model: str = "deepseek-chat", csv_path: str = "finance_records.csv"):
        """
        初始化财务助手
        Args:
            api_key: DeepSeek API密钥
            base_url: API基础URL
            model: 模型名称
            csv_path: CSV文件保存路径
        """
        self.llm = ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=0
        )
        self.csv_path = csv_path
        self.parser = JsonOutputParser(pydantic_object=FinanceRecord)
    
    def _init_csv(self):
        """初始化csv文件，添加表头：日期,描述,金额,类别,货币，来源文件"""
        
        if not os.path.exists(self.csv_path):
            with open(self.csv_path, mode='w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(['日期', '描述', '金额', '类别', '货币', '来源文件'])
    
    # orc识别结果转换为结构化数据
    def run(self, file_path: str) -> FinanceRecord:
        """
        处理OCR识别结果，转换为结构化数据
        Args:
            file_path: 文件路径
        Returns:
            FinanceRecord对象
        """
        ocr_processor = OCRProcessor()
        texts, _ = ocr_processor.run(file_path)
        
        for text in texts:
            if text is None or len(str(text)) < 5:
                print(text)
                raise ValueError("OCR识别结果为空，无法处理该文件。")

        
            prompt = f"""请分析以下从发票/收据图片中OCR识别出的文字内容，提取财务信息：

                            识别的文字内容：
                            文件来自：{file_path}
                            {text}

                            请提取以下信息：
                            1. 金额（只提取数字，不包含货币符号）- 如果有多个金额，提取最大的总金额
                            2. 类别（如：餐饮、交通、住宿、办公用品、信用卡）
                            3. 简要描述（20字以内，描述这笔支出的主要内容）
                            4. 日期（格式YYYY-MM-DD；如果文本中没有日期，使用今天：{datetime.now().strftime('%Y-%m-%d')}）
                            5. 货币类型（如CNY、USD等；如果看不出来默认CNY）

                            请严格按照以下JSON格式返回：
                            {self.parser.get_format_instructions()}

                            注意：
                            - 如果识别的文字较乱，请尽量推断最合理的信息
                            - 金额必须是数字，不要包含货币符号
                            - 类别要具体明确"""
            
            messages = [
                SystemMessage(content="你是一个专业的财务助手，擅长从OCR识别的文本中提取财务信息。"),
                HumanMessage(content=prompt)
            ]
            
            response = self.llm.invoke(messages)
            result = self.parser.parse(response.content)
            result['source_file'] = file_path

            self.save_to_csv(result)
        return result
        
    def save_to_csv(self, record: FinanceRecord):
        """将结构化数据保存到CSV文件中
        Args:
            record: FinanceRecord对象
            source_file: 来源文件名
        """

        with open(self.csv_path, mode='a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow([
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                record.get('date', ''),
                record.get('amount', ''),
                record.get('currency', 'CNY'),
                record.get('category', ''),
                record.get('description', ''),
                record.get('source_file', '')
                ])
        



def main():
    agent = FinaceAgent()
    agent._init_csv()
    folder_path = r"C:\Users\Administrator\Desktop\2025年11月\Alice 10月份报销发票"
    agent.run(folder_path)

if __name__ == "__main__":
    main()