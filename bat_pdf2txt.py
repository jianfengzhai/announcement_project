#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 暂时不考虑表格跨多页，单元格跨页问题；至按每个page一个表格算
import codecs
# from operator import itemgetter

# import camelot
import pdfplumber
# from pdfminer.high_level import extract_text
# from pdfminer.converter import LTChar
print(pdfplumber.__version__)
# from pdfplumber.utils import extract_text as pdfplumber_extract_text
import pandas as pd

import os
import re
from io import StringIO
from io import open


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

def extract(pdf_path, txt_path):
    #
    with pdfplumber.open(pdf_path) as pdf:
        tabledatas = []  # 多页表格
        page_contents = []  # 多页文字
        for page in pdf.pages:
            # text = page.extract_text()
            # print(text)
            # cur_tablelist = page.extract_table()
            # tabledatas.append(cur_tablelist)
            # print(cur_tablelist)

            tables = page.find_tables()
            if tables:
                cur_tablelist = page.extract_table()
                tabledatas.append(cur_tablelist)
                # print(cur_tablelist)

                cropped_page = page
                for table in tables:
                    table_bbox = table.bbox
                    cropped_page = cropped_page.outside_bbox(table_bbox)
                pure_text = cropped_page.extract_text()
                # print(pure_text)
                page_contents.append(pure_text)
            else:
                text = page.extract_text()
                # print(text)
                page_contents.append(text)
    print(f"extract ok")
    # write to txt
    with codecs.open(txt_path, "wb", "utf-8") as fout:
        for page_content in page_contents:
            fout.write("%s\n" % page_content)

        if tabledatas:
            for i, tabledata in enumerate(tabledatas):
                fout.write("%s\n" % "<TABLESTART>")
                for row in tabledata:
                    row_list = []
                    for cell in row:
                        if cell:
                            row_list.append(cell.replace("\n",""))
                        else:
                            row_list.append("<NUL>") # SPACENUL empty
                    row_str = '\t'.join(row_list)
                    fout.write("%s\n" % row_str)
                fout.write("%s\n" % "<TABLEND>")
    print(f"write ok")


def bat_extract(pdf_dir, dst_dir):
    valid_filecnt = 0
    failed_filecnt = 0
    for pdf_file in os.listdir(pdf_dir):
        # pdf_file = "002171 楚江新材：关于控股子公司顶立科技进行股份制改制的公告.PDF.pdf"
        # pdf_file = "688793 倍轻松：2022年第二次临时股东大会决议公告.PDF.pdf"
        pdf_path = os.path.join(pdf_dir, pdf_file)
        print(f"current file: {pdf_path}")
        out_filename = pdf_file.split('.')[0] + ".txt"
        txt_path = os.path.join(dst_dir, out_filename)
        try:
            extract(pdf_path, txt_path)
            valid_filecnt += 1
        except Exception as e:
            failed_filecnt += 1
            print(e)
            print(f"failed with file {pdf_path}")
    print(f"handle success cnt= {valid_filecnt}, failed= {failed_filecnt}, all={valid_filecnt + failed_filecnt}")


def main():
    pdf_dir = "/data/zhai/announcement_project/announcement_data/raw"
    dst_dir = "/data/zhai/announcement_project/announcement_data/txt"
    if not os.path.exists(dst_dir):
        os.makedirs(dst_dir, exist_ok=True)
    bat_extract(pdf_dir, dst_dir)



if __name__ == "__main__":
    main()