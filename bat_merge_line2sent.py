#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 块合并 and 行合并：以空格结尾的行为句子结束or块结束；否则合并到上一行/块
import codecs

import os
import re
from io import StringIO
from io import open


def mergeline2sent(txt_path, outtxt_path):
    #
    with codecs.open(txt_path, "rb", "utf-8") as fin:
        raw = fin.read()
        pagelist = raw.split("\n\n\n")
        text_blocklist = []
        table_blocklist = []  # 表格
        # get text and table ; merge lines to sent inner text block
        for i, page in enumerate(pagelist):
            if page:
                if page.startswith("<TABLESTART>"):
                    table_blocklist = pagelist[i+1:]
                    break
                else:
                    block_sents = []
                    linelist = page.rstrip('\n').split('\n')
                    if len(linelist) > 1:
                        block_sents.append(linelist[0])
                        for lineidx in range(1, len(linelist)):
                            cur_line = linelist[lineidx]
                            if block_sents[-1][-1] != ' ':
                                block_sents[-1] += cur_line
                            else:
                                block_sents.append(cur_line)
                    else:
                        block_sents.append(linelist[0])
                    text_blocklist.append('\n'.join(block_sents))
        # merge text_blocklist to sent across text blocks
        merged_blocklist = []
        if len(text_blocklist) > 1:
            merged_blocklist.append(text_blocklist[0])
            for idx in range(1, len(text_blocklist)):
                cur_block = text_blocklist[idx]
                if merged_blocklist[-1][-1] != ' ':
                    merged_blocklist[-1] += cur_block
                else:
                    merged_blocklist.append(cur_block)
        else:
            merged_blocklist.append(text_blocklist[0])

        print(f"extract ok")
        # write to txt
        if merged_blocklist or table_blocklist: # if content not empty
            with codecs.open(outtxt_path, "wb", "utf-8") as fout:
                for block in merged_blocklist:
                    fout.write("%s\n" % block)
                if table_blocklist:
                    for table in table_blocklist:
                        fout.write("%s\n" % table)


def bat_mergeline2sent(txt_dir, dst_dir):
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
            mergeline2sent(txt_path, outtxt_path)
            valid_filecnt += 1
        except Exception as e:
            failed_filecnt += 1
            print(e)
            print(f"failed with file {txt_path}")
    print(f"handle success cnt= {valid_filecnt}, failed= {failed_filecnt}, all={valid_filecnt + failed_filecnt}")



def main():
    txt_dir = "/data/zhai/announcement_project/announcement_data/txt1"
    dst_dir = "/data/zhai/announcement_project/announcement_data/txt2"
    if not os.path.exists(dst_dir):
        os.makedirs(dst_dir, exist_ok=True)
    bat_mergeline2sent(txt_dir, dst_dir)



if __name__ == "__main__":
    main()
