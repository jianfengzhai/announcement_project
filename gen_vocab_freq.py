#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 根据语料分词构建词表
import codecs
import jieba
import os

jieba.load_userdict("/data/zhai/announcement_project/Data/vocab/金融保险.txt")

vocab_freq = {} # global update
ch_freq = {} # global update


def gen_vocab(file, text_seg_path):
    with codecs.open(file, "rb", "utf-8") as fin, \
        codecs.open(text_seg_path, "wb", "utf-8") as fout:
        vocab = {}
        for line in fin:
            line = line.strip()
            if not line:
                continue
            sent_word_list = list(jieba.cut(line))
            for x in sent_word_list:
                if not x.strip():
                    continue
                if x in vocab_freq:
                    vocab_freq[x] += 1
                else:
                    vocab_freq[x] = 1
                if x in vocab:
                    vocab[x] += 1
                else:
                    vocab[x] = 1
            # tokens = tokenizer.seg_string(line)
            # print(" ".join(tokens))

            fout.write(' '.join(sent_word_list) + "\n")
        return vocab


def gen_ch_freq(file):
    with codecs.open(file, "rb", "utf-8") as fin:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            for x in line:
                if not x.strip():
                    continue
                if x in ch_freq:
                    ch_freq[x] += 1
                else:
                    ch_freq[x] = 1


def gen_vocab_freq(text_dir, text_seg_dir, freq_filename, ch_freq_filename):
    valid_filecnt = 0
    failed_filecnt = 0

    for file in os.listdir(text_dir):
        text_path = os.path.join(text_dir, file)
        print(f"current file: {text_path}")
        text_seg_path = os.path.join(text_seg_dir, file)
        try:
            _vocab = gen_vocab(text_path, text_seg_path)
            gen_ch_freq(text_path)
            valid_filecnt += 1
        except Exception as e:
            failed_filecnt += 1
            print(e)
            print(f"failed with file {text_dir}")
    with codecs.open(freq_filename, "wb", "utf-8") as fout:
        sorted_vocab_freq = sorted(vocab_freq.items(), key=lambda x: x[1], reverse=True)
        for v, f in sorted_vocab_freq:
            fout.write("%s\t%s\n" % (v, f))
    with codecs.open(ch_freq_filename, "wb", "utf-8") as fout:
        sorted_vocab_freq = sorted(ch_freq.items(), key=lambda x: x[1], reverse=True)
        for v, f in sorted_vocab_freq:
            fout.write("%s\t%s\n" % (v, f))

    print(f"handle success cnt= {valid_filecnt}, failed= {failed_filecnt}, all={valid_filecnt + failed_filecnt}")


def main():
    text_dir = "/data/zhai/announcement_project/announcement_data/texts"
    text_seg_dir = "/data/zhai/announcement_project/announcement_data/texts_seg"
    freq_filename = r'/data/zhai/announcement_project/announcement_data/vocab.txt'
    ch_freq_filename = r'/data/zhai/announcement_project/announcement_data/ch_vocab.txt'
    if not os.path.exists(text_seg_dir):
        os.makedirs(text_seg_dir)
    gen_vocab_freq(text_dir, text_seg_dir, freq_filename, ch_freq_filename)



if __name__ == "__main__":
    main()

