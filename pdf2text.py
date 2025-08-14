#!/usr/bin/env python
# -*- coding: utf-8 -*-
from operator import itemgetter

import camelot
import pdfplumber
# from pdfminer.high_level import extract_text
from pdfminer.converter import LTChar
print(pdfplumber.__version__)
from pdfplumber.utils import extract_text as pdfplumber_extract_text
import pandas as pd
import os

import os
import re
from pdfminer.converter import LTChar, TextConverter
from pdfminer.layout import LAParams
from pdfminer.pdfparser import PDFParser
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfpage import PDFTextExtractionNotAllowed
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfinterp import PDFResourceManager, PDFPageInterpreter
from pdfminer.converter import PDFPageAggregator
from pdfminer.layout import LAParams, LTTextBox
from io import StringIO
from io import open

# https://stackoverflow.com/questions/22898145/how-to-extract-text-and-text-coordinates-from-a-pdf-file?noredirect=1
# https://blog.csdn.net/shiwanghualuo/article/details/124886446
# https://blog.csdn.net/qq_38390215/article/details/127640460
# https://blog.csdn.net/fenglepeng/article/details/109002534
# https://pdfminersix.readthedocs.io/en/latest/topic/converting_pdf_to_text.html


#读取pdf文件文本内容
# https://blog.csdn.net/sucka136/article/details/121273333?utm_source=app&app_version=4.17.0
def read(path):
    path = "./announcement_data/raw/688793 倍轻松：2022年第二次临时股东大会决议公告.PDF.pdf"
    path = "./announcement_data/raw/002171 楚江新材：关于控股子公司顶立科技进行股份制改制的公告.PDF.pdf"
    with open(path, "rb") as fp:
        parser = PDFParser(fp)
        doc = PDFDocument(parser, '')
        parser.set_document(doc)
        if not doc.is_extractable:
            raise PDFTextExtractionNotAllowed
        else:
            # 创建PDf 资源管理器 来管理共享资源
            rsrcmgr = PDFResourceManager()
            # 创建一个PDF聚合器，包含资源管理器与参数分析器
            laparams = LAParams()
            device = PDFPageAggregator(rsrcmgr, laparams=laparams)
            # 创建一个PDF解释器对象
            interpreter = PDFPageInterpreter(rsrcmgr, device)
            # 循环遍历列表，每次处理一个page的内容
            page0 = ''
            for i, page in enumerate(PDFPage.create_pages(doc)):
                interpreter.process_page(page)
                print("START PAGE %d\n" % i)
                if page is not None:
                    interpreter.process_page(page)
                print("END PAGE %d\n" % i)
                # 接受该页面的LTPage对象
                layout = device.get_result()
                print(layout)
                # 这里layout是一个LTPage对象，里面存放着这个 page 解析出的各种对象
                # 包括 LTTextBox, LTFigure, LTImage, LTTextBoxHorizontal 等
                line0 = ''
                for x in layout:
                    if isinstance(x, LTTextBox):
                        line0 = line0 + x.get_text().strip()
                page0 = page0 + line0
            return page0 #返回pdf文件中所有提取到的文本内容


# if __name__ == '__main__':
#     path = 'x1'
#     pdfList = os.listdir(path)
#     #批量读取存储
#     pdf_num = 0
#     for li in pdfList:
#         try:
#             pdffile = open(path + '/' + li, "rb")
#             content = read(pdffile)
#         except:
#             continue
#         str = re.sub('.pdf', '.txt', li)
#         # file1 = 'txt1/' + str
#         # with open(file1, 'w+', encoding='utf8') as f:
#         #     f.write(content)
#         pdf_num = pdf_num + 1
#         # handleData(str)
#         print("DONE:" + str )
#     print('number of done-article:',end = "")
#     print(pdf_num)


def read_save_txt():
    file = "./文件存放文件夹/8月.pdf"

    '''单页重点:修改页数控制读取的页数，0为第一页'''

    with pdfplumber.open(file) as pdf:  # 单页文字
        text = pdf.pages[0].extract_text()
        print(text)
        # 保存文件
        with open("保存文件名称.txt", "a", encoding="utf-8") as f:
            f.write(text)


    with pdfplumber.open(file) as pdf:  # 多页文字
        for page in pdf.pages:
            text = page.extract_text()
            print(text)
            # 保存文件
            with open("保存文件名称.txt", "a", encoding="utf-8") as f:
                f.write(text)

def read_write_table():
    file = "./文件存放文件夹/8月.pdf"  # 在代码相同位置新建“文件存放文件夹”，里面放置8月.pdf

    '''单页重点:修改pages[0]页数控制读取的页数，0为第一页'''

    with pdfplumber.open(file) as pdf:  # 单页表格
        table = pdf.pages[0].extract_table()
        print(table)
        df = pd.DataFrame([table[0][2], table[2][-1], table[5][5]], columns=("姓名", "性别", "住址"))
        df.to_excel("保存文件名称.xlsx", index=False)

    data = []  # 多页表格
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            table = page.extract_table()
            print(table)
            data.append(table[0][2], table[2][-1], table[5][5])
            df = pd.DataFrame(data, columns=("姓名", "性别", "住址"))
            df.to_excel("保存文件名称.xlsx", index=False)

def extract(pdf_dir, dst_dir):
    for pdf_file in os.listdir(pdf_dir):
        pdf_path = os.path.join(pdf_dir, pdf_file)
        out_filename = pdf_file.split('.')[0] + ".txt"
        data = []  # 多页表格
        pdf_path = "./announcement_data/raw/002171 楚江新材：关于控股子公司顶立科技进行股份制改制的公告.PDF.pdf"
        with pdfplumber.open(pdf_path) as pdf:  # 多页文字
            prev_tablelist = []
            for page in pdf.pages:
                text = page.extract_text()
                print(text)
                cur_tablelist = page.extract_table()
                print(cur_tablelist)
                if prev_tablelist:
                    pass

                prev_tablelist = cur_tablelist

                tables = page.find_tables()
                cropped_page = page
                for table in tables:
                    table_bbox = table.bbox
                    cropped_page = cropped_page.outside_bbox(table_bbox)
                pure_text = cropped_page.extract_text()
                print(pure_text)

                text_layout = page.get_text_layout()
                layout_tuples = text_layout.layout_tuples
                line0 = ''
                filtered_layout_tuples = []
                filtered_chars = []
                for char_text, char in layout_tuples:
                    if char:
                        # char.x0, char.y0, char.x1, char.y1
                        b_in_table = False
                        for table in tables:
                            table_bbox = table.bbox
                            # if char['y0'] > table_bbox[1] and char['y1'] <= table_bbox[3] and char['x0'] > table_bbox[0] and char['x1'] <= table_bbox[2]:
                            # 貌似不对，非当前页的相对位置，故采用下面,目前只按行
                            if char['top'] > table_bbox[1] and char['bottom'] <= table_bbox[3]:
                                b_in_table = True
                                break
                        if b_in_table:
                            continue
                        else:
                            filtered_layout_tuples.append((char_text, char))
                            if char:
                                filtered_chars.append(char)
                    else:
                        filtered_layout_tuples.append((char_text, char))
                        if char:
                            filtered_chars.append(char)
                page_pure_text = "".join(map(itemgetter(0), filtered_layout_tuples))
                page_pure_text2 = pdfplumber_extract_text(filtered_chars, layout=False)
                print(page_pure_text)
                #     if isinstance(x, LTTextBox):
                #         line0 = line0 + x.get_text().strip()
                # page0 = page0 + line0


                # data.append(table[0][2], table[2][-1], table[5][5])
                # # 保存文件
                # with open("保存文件名称.txt", "a", encoding="utf-8") as f:
                #     f.write(text)

def extract_camelot(pdf_dir, dst_dir):
    for pdf_file in os.listdir(pdf_dir):
        pdf_path = os.path.join(pdf_dir, pdf_file)
        tables = camelot.read_pdf(pdf_path)
        out_filename = pdf_file.split('.')[0] + ".txt"
        data = []  # 多页表格
        with pdfplumber.open(pdf_path) as pdf:  # 多页文字
            for page in pdf.pages:
                text = page.extract_text()
                print(text)
                table = page.extract_table()
                print(table)
                # data.append(table[0][2], table[2][-1], table[5][5])
                # # 保存文件
                # with open("保存文件名称.txt", "a", encoding="utf-8") as f:
                #     f.write(text)

def extract_pdfminer(pdf_dir, dst_dir):
    for pdf_file in os.listdir(pdf_dir):
        pdf_path = os.path.join(pdf_dir, pdf_file)
        # text = extract_text(pdf_path)
        text = read(pdf_path)

        print(text)
        out_filename = pdf_file.split('.')[0] + ".txt"
        data = []  # 多页表格
        with pdfplumber.open(pdf_path) as pdf:  # 多页文字
            for page in pdf.pages:
                text = page.extract_text()
                print(text)
                table = page.extract_table()
                print(table)
                # data.append(table[0][2], table[2][-1], table[5][5])
                # # 保存文件
                # with open("保存文件名称.txt", "a", encoding="utf-8") as f:
                #     f.write(text)

def extract_pdfplumber(pdf_dir, dst_dir):
    for pdf_file in os.listdir(pdf_dir):
        pdf_path = os.path.join(pdf_dir, pdf_file)
        tables = camelot.read_pdf(pdf_path)
        out_filename = pdf_file.split('.')[0] + ".txt"
        data = []  # 多页表格
        with pdfplumber.open(pdf_path) as pdf:  # 多页文字
            for page in pdf.pages:
                text = page.extract_text()
                print(text)
                table = page.extract_table()
                print(table)
                # data.append(table[0][2], table[2][-1], table[5][5])
                # # 保存文件
                # with open("保存文件名称.txt", "a", encoding="utf-8") as f:
                #     f.write(text)



def main():
    pdf_dir = "/data/zhai/announcement_project/announcement_data/raw"
    dst_dir = "/data/zhai/announcement_project/announcement_data/txt"
    if not os.path.exists(dst_dir):
        os.makedirs(dst_dir, exist_ok=True)
    extract(pdf_dir, dst_dir)
    # extract_camelot(pdf_dir, dst_dir)
    # extract_pdfminer(pdf_dir, dst_dir)





if __name__ == "__main__":
    main()