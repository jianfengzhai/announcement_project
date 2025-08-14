#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 清洗数据，删除页码和页眉；分块合并
import codecs

import os
import re
from io import StringIO
from io import open

# 页眉
yemei_pattern = re.compile(r'^ +.+ +$', re.IGNORECASE) # 用于匹配"   独立董事的事前认可意见 "

# 目录
mulu_pattern = re.compile(r'^\w+.+[0-9]+ +$', re.IGNORECASE) # 用于匹配"其他问题 ............... 286 "

# 页码
yema_pattern1 = re.compile(r'^[0-9]+(_|-|=|\/)* +$', re.IGNORECASE) # 用于匹配"2 " "1-1-2 "
yema_pattern2 = re.compile(r'^[- ]+(_|-|=|\d{1,3}|\/)*[- ]+ +$', re.IGNORECASE)# "- 2 - "
yema_pattern3 = re.compile(r'^[0-9]+(_|-|=|\/)*[0-9]+ +$', re.IGNORECASE) # "1-4 "
yema_pattern4 = re.compile(r'^第 [0-9]+ 页.* +$', re.IGNORECASE)# "第 16 页 / 共 45 页 "



def clean_content(txt_path, outtxt_path):
    #
    with codecs.open(txt_path, "rb", "utf-8") as fin:
        tabledatas = []  # 表格
        tabledata = []

        block_contents = []  # multi-block文字
        block_content = []
        enter_table = False
        for i, line in enumerate(fin):
            # print(i)
            if not enter_table:
                temp_line = line.rstrip("\n")
                m = re.match(yemei_pattern, temp_line)
                if m:
                    continue
                m = re.match(mulu_pattern, temp_line)
                if m:
                    continue
                m = re.match(yema_pattern1, temp_line)
                if m:
                    continue
                m = re.match(yema_pattern2, temp_line)
                if m:
                    continue
                m = re.match(yema_pattern3, temp_line)
                if m:
                    continue
                m = re.match(yema_pattern4, temp_line)
                if m:
                    continue

                tmp = temp_line.strip()
                if tmp:
                    if tmp.startswith("<TABLESTART>"):
                        enter_table = True
                        if block_content:
                            block_contents.append(block_content)
                        continue
                    block_content.append(line)
                else:
                    if block_content:
                        block_contents.append(block_content)

                    block_content = []
            else:
                if line.startswith("<TABLEND>"):
                    if tabledata:
                        tabledatas.append(tabledata)
                    tabledata = []
                else:
                    if line.startswith("<TABLESTART>"): # 过滤下一个表格头
                        if tabledata:
                            tabledatas.append(tabledata)
                        tabledata = []
                    else:
                        tabledata.append(line)

        print(f"extract ok")
        # write to txt
        if block_contents or tabledatas: # if content not empty
            with codecs.open(outtxt_path, "wb", "utf-8") as fout:
                for block in block_contents:
                    fout.write("%s\n\n" % ''.join(block))
                if tabledatas:
                    fout.write("%s\n\n" % "<TABLESTART>\n")
                    for table in tabledatas:
                        fout.write("%s\n\n" % ''.join(table))


def bat_clean(txt_dir, dst_dir):
    valid_filecnt = 0
    failed_filecnt = 0
    for txt_file in os.listdir(txt_dir):
        # txt_file = "002171 楚江新材：关于控股子公司顶立科技进行股份制改制的公告.txt"
        # txt_file = "688793 倍轻松：2022年第二次临时股东大会决议公告.txt"
        # txt_file = "300490 华自科技：华自科技股份有限公司与国泰君安证券股份有限公司关于申请向特定对象发行股票的审核问询函的回复（修订稿）.txt"
        txt_path = os.path.join(txt_dir, txt_file)
        print(f"current file: {txt_path}")
        out_filename = txt_file #.split('.')[0] + ".txt"
        outtxt_path = os.path.join(dst_dir, out_filename)
        try:
            clean_content(txt_path, outtxt_path)
            valid_filecnt += 1
        except Exception as e:
            failed_filecnt += 1
            print(e)
            print(f"failed with file {txt_path}")
    print(f"handle success cnt= {valid_filecnt}, failed= {failed_filecnt}, all={valid_filecnt + failed_filecnt}")



def main():
    txt_dir = "/data/zhai/announcement_project/announcement_data/txt"
    dst_dir = "/data/zhai/announcement_project/announcement_data/txt1"
    if not os.path.exists(dst_dir):
        os.makedirs(dst_dir, exist_ok=True)
    bat_clean(txt_dir, dst_dir)



if __name__ == "__main__":
    main()