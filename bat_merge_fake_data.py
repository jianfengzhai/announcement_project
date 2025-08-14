import codecs
import glob
import os
import random


def merge_files(data_files, save_dir, output_name):
    src_file = os.path.join(save_dir, output_name + ".src")
    tgt_file = os.path.join(save_dir, output_name + ".tgt") # need del space to null
    with codecs.open(src_file, "wb", "utf-8") as fout_src, \
        codecs.open(tgt_file, "wb", "utf-8") as fout_tgt:
        all = []
        for f in data_files:
            with codecs.open(f, "rb", "utf-8") as fin:
                for i, line in enumerate(fin):
                    line = line.strip()
                    if not line:
                        continue
                    src_tgt = line[2:]
                    src_tgt = src_tgt.replace(' ', '')
                    s_t_list = src_tgt.split('\t')
                    if len(s_t_list) > 2:
                        s = s_t_list[:len(s_t_list) // 2]
                        t = s_t_list[len(s_t_list) // 2:]
                        assert len(s) == len(t), f"length not match in {f}, line{i}"
                        s = ''.join(s)
                        t = ''.join(t)
                    else:
                        assert len(s_t_list) == 2, f"column error in {f}, line{i}"
                        s = s_t_list[0]
                        t = s_t_list[1]
                        s = s.replace(' ', '')
                        t = t.replace(' ', '')
                    all.append((s, t))
        random.shuffle(all)
        print(f"all cnt = {len(all)}")
        for s,t in all:
            fout_src.write("%s\n" % s)
            fout_tgt.write("%s\n" % t)


def main():
    # random.seed(0)
    datasets_dir = glob.glob(r'./announcement_data/fakedata_*')
    filenames = ["train.txt", "val.txt"]
    train_data_files = []
    val_data_files = []
    for d in datasets_dir:
        train_data_files.append(os.path.join(d, "train.txt"))
        val_data_files.append(os.path.join(d, "val.txt"))
    print(train_data_files)
    print(val_data_files)

    save_dir = r"./announcement_data/merged_fakedata_guwen_format_addime"
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)

    output_name = "train"
    merge_files(train_data_files, save_dir, output_name)
    print("finish train merge")
    output_name = "val"
    merge_files(val_data_files, save_dir, output_name)
    print("finish val merge")

    return


if __name__ == '__main__':
    main()
