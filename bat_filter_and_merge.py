#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 对篇章分句后的句子过滤， 过滤过长或过短的句子
import codecs

import os
import re
from io import StringIO
from io import open

import text_utils

chinese_threshold = 0.8
length_threshold = 8
length_upperbound = 512
save_split = 100000


def filter_lines(txt_path, outtxt_path):
    #
    filtered_lines = []
    with codecs.open(txt_path, "rb", "utf-8") as fin:
        for line in fin:
            sent = line.strip()
            if len(sent) < length_threshold or len(sent) > length_upperbound:
                continue
            is_valid = False
            ch_count = 0 # 中文字符个数
            for token in sent:
                if text_utils.is_punctuation(token) or text_utils.is_ascii(token):
                    continue
                if not text_utils.is_chinese_char(ord(token)):
                    is_valid = False
                    break
                ch_count += 1
                if ch_count > len(sent) * chinese_threshold:
                    is_valid = True
                    break
            if not is_valid:
                continue
            filtered_lines.append(sent)
        # write to txt
        with codecs.open(outtxt_path, "wb", "utf-8") as fout:
            for sent in filtered_lines:
                fout.write("%s\n" % sent)
        return filtered_lines



def bat_filter_and_merge(txt_dir, dst_dir, text_out_dir):
    valid_filecnt = 0
    failed_filecnt = 0

    total_save_count = 0
    save_count = 0
    save_index = 0
    f_save = open(os.path.join(text_out_dir, '{}.txt'.format(save_index)), 'w', encoding='utf-8')
    for txt_file in os.listdir(txt_dir):
        # txt_file = "002171 楚江新材：关于控股子公司顶立科技进行股份制改制的公告.txt"
        # txt_file = "688793 倍轻松：2022年第二次临时股东大会决议公告.txt"
        # txt_file = "300490 华自科技：华自科技股份有限公司与国泰君安证券股份有限公司关于申请向特定对象发行股票的审核问询函的回复（修订稿）.txt"
        txt_path = os.path.join(txt_dir, txt_file)
        print(f"current file: {txt_path}")
        out_filename = txt_file #.split('.')[0] + ".txt"
        outtxt_path = os.path.join(dst_dir, out_filename)
        try:
            filtered_lines = filter_lines(txt_path, outtxt_path)
            valid_filecnt += 1
            for sent in filtered_lines:
                f_save.write(sent + '\n')
                save_count += 1
                total_save_count += 1
                if save_count >= save_split:
                    save_count = 0
                    save_index += 1
                    f_save.close()
                    f_save = open(os.path.join(text_out_dir, '{}.txt'.format(save_index)), 'w', encoding='utf-8')
        except Exception as e:
            failed_filecnt += 1
            print(e)
            print(f"failed with file {txt_path}")
            f_save.close()
    print(f"handle success cnt= {valid_filecnt}, failed= {failed_filecnt}, all={valid_filecnt + failed_filecnt}")
    f_save.close()
    print('total save count:', total_save_count, 'save files:', save_index + 1)
    return


def main():
    txt_dir = "/data/zhai/announcement_project/announcement_data/txt3"
    dst_dir = "/data/zhai/announcement_project/announcement_data/txt4"
    text_out_dir = "/data/zhai/announcement_project/announcement_data/texts"

    if not os.path.exists(dst_dir):
        os.makedirs(dst_dir, exist_ok=True)
    if not os.path.exists(text_out_dir):
        os.makedirs(text_out_dir)
    bat_filter_and_merge(txt_dir, dst_dir, text_out_dir)



if __name__ == "__main__":
    main()
