#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 篇章分句 
import codecs

import os
import re
from io import StringIO
from io import open

from harvesttext import HarvestText
ht = HarvestText()

import jionlp as jio

ht.cut_paragraphs()
def split2sent(txt_path, outtxt_path):
    #
    with codecs.open(txt_path, "rb", "utf-8") as fin:
        raw = fin.read()
        para = raw.strip()
        sents_harvesttext = ht.cut_sentences(para)
        # paras = ht.cut_paragraphs(para)
        # sents_jio = jio.split_sentence(para, criterion='fine')
        # print(sents_harvesttext)

        # write to txt
        with codecs.open(outtxt_path, "wb", "utf-8") as fout:
            for sent in sents_harvesttext:
                fout.write("%s\n" % sent)

def bat_split2sent(txt_dir, dst_dir):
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
            split2sent(txt_path, outtxt_path)
            valid_filecnt += 1
        except Exception as e:
            failed_filecnt += 1
            print(e)
            print(f"failed with file {txt_path}")
    print(f"handle success cnt= {valid_filecnt}, failed= {failed_filecnt}, all={valid_filecnt + failed_filecnt}")



def main():
    txt_dir = "/data/zhai/announcement_project/announcement_data/txt2"
    dst_dir = "/data/zhai/announcement_project/announcement_data/txt3"
    if not os.path.exists(dst_dir):
        os.makedirs(dst_dir, exist_ok=True)
    bat_split2sent(txt_dir, dst_dir)



if __name__ == "__main__":
    main()
