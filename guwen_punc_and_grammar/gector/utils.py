import numpy as np
import Levenshtein
import itertools
import json

import re
import copy
from operator import itemgetter

CHI_PUNCS = ['“', '”', '‘', '’', '《', '》', '〈', '〉', '（', '）', '【', '】', '〔', '〕', '［', '］',
             '，', '。', '、', '；', '：', '！', '？', '/', '.', '-', '—', '～', '·', '…', '⤵', '🈳']


def is_permutation(src, trg):
    assert isinstance(src, str) and isinstance(trg, str)
    src_l = list(set([char for char in src]))
    trg_l = list(set([char for char in src]))

    nums = 0
    for char in src_l:
        if src.count(char) == trg.count(char):
            nums += 1
    return len(src_l) == len(trg_l) == nums


def common_substr(src, trg):

    def str_inx(word_, string_):
        return [i for i in range(len(string_)) if string_[i] == word_]

    def ab_max_inx(a, b):
        i, len_a, len_b = 0, len(a), len(b)
        while len_a > i and len_b > i and a[i] == b[i]:
            i += 1
        return i

    seps = []
    if not isinstance(trg, list):
        trg = [trg]

    if src:
        for ti, t in enumerate(trg):
            for i in str_inx(src[0], t):
                for j in range(ab_max_inx(src, t[i:]), 0, -1):
                    src_rem = src[j:]
                    seps.append(src[: j])
                    trg_rem = [t[:i], t[i+j:]] + trg[:ti] + trg[ti+1:]
                    sub_sep = common_substr(src_rem, trg_rem)
                    if sub_sep != 0:
                        seps += sub_sep
                        return seps
        return 0
    else:
        return seps


def str_division(str_o, seps):
    seps_r = []
    if str_o:
        cd_seps = []
        l_seps = []
        for si, sep in enumerate(seps):
            if str_o[:len(sep)] == sep:
                cd_seps.append(si)
                l_seps.append(len(sep))
        for i, k in enumerate(cd_seps):
            seps_r.append(seps[k])
            sub_seps = str_division(str_o[l_seps[i]:], seps[:cd_seps[i]]+seps[cd_seps[i]+1:])
            if sub_seps != 0:
                seps_r += sub_seps
                return seps_r
        return 0
    else:
        return seps_r


def sub_str_order_detection(src, trg):

    if not is_permutation(src, trg):
        return 'please check whether src/trg is comparable.'

    src_trg = [common_substr(src, trg), common_substr(trg, src)]

    ind = min(enumerate([len(src_trg[0]), len(src_trg[1])]), key=itemgetter(1))[0]

    src_trg[1-ind] = str_division([src, trg][1-ind], src_trg[ind])

    src2trg, trg2src = src_trg
    assert isinstance(src2trg, list) and isinstance(trg2src, list) and len(src2trg) == len(trg2src)
    src_rem = copy.deepcopy(src2trg)
    trg_rem = copy.deepcopy(trg2src)

    def sep_order(src, trg, r_ind=0):
        if len(src) == 1:
            return None

        if len(src) > 3:
            msg = '顺序错误'
            s_ind = r_ind
            e_ind = s_ind + sum([len(i) for i in src])
        else:
            msg = '交换位置'
            assert src[0] == trg[-1]
            s_ind = [r_ind, r_ind + len(src[0])]
            e_s_ind = r_ind + sum([len(i) for i in src[: -1]])
            e_ind = [e_s_ind, e_s_ind + len(src[-1])]
        return msg, s_ind, e_ind

    results = []
    p_ind = 0
    while src_rem:
        assert len(src_rem) == len(trg_rem)
        src_ord = []
        trg_ord = []
        for i in range(len(src_rem)):
            src_ord.append(src_rem.pop(0))
            trg_ord.append(trg_rem.pop(0))
            if not (set(src_ord) - set(trg_ord)):
                result = sep_order(src_ord, trg_ord, p_ind)
                p_ind += sum([len(e) for e in src_ord])
                if result:
                    results.append(result)
                break
    return results


def error_detail(src, trg):
    edits = Levenshtein.opcodes(src, trg)
    mdf_details = []
    unc_details = []
    sk, ek, sig, modif = None, None, None, None
    for edit in edits:
        # if "。" in trg[edit[3]:edit[4]]:  # rm 。
        #     continue

        if edit[0] == 'insert':
            name = '缺失'
            org_start, org_end, mod_start, mod_end = edit[1] - 1, edit[2], edit[3], edit[4]
            suggestion = '建议：“{}”之后添加“{}”'.format(src[org_start: org_end], trg[mod_start: mod_end])
        elif edit[0] == 'replace':
            name = '错别字'
            o_edit = edit[1]
            c_edit = edit[3]
            if sig == 'insert' and sk == edit[1]:
                mdf_details.pop()
                c_edit = modif
            elif sig == 'delete' and ek == edit[1]:
                mdf_details.pop()
                o_edit = sk

            org_start, org_end, mod_start, mod_end = o_edit, edit[2], c_edit, edit[4]
            suggestion = '建议：“{}”替换为“{}”'.format(src[org_start: org_end], trg[mod_start: mod_end])
        elif edit[0] == "delete":
            name = '冗余'
            org_start, org_end, mod_start, mod_end = edit[1], edit[2], None, None
            suggestion = '建议：删除“{}”'.format(src[org_start: org_end])

        else:
            assert edit[0] == 'equal'
            unc_details.append(edit)
            continue

        sig, sk, ek, modif = edit[0], edit[1], edit[2], edit[3]
        mdf_detail = {
            'start': org_start,
            'end': org_end,
            'name': name,
            'suggestion': suggestion
        }
        mdf_details.append(mdf_detail)

    return mdf_details, unc_details


def pos_mapping(fis_pos, edits, psg, cor_psg):
    # edits is the value of Levenshtein.opcodes() or other similar functions
    m_edits = []
    lens = [len(psg), len(cor_psg)]
    for edit in edits:
        m_edit = {
            'start': None,
            'end': None,
            'name': edit[0],
            'suggestion': None,
        }

        if isinstance(edit[1], list):
            inds = [edit[1][0], edit[1][1], edit[2][0], edit[2][1]]
        else:
            inds = [edit[1], edit[2]]

        for i, ind in enumerate(inds):
            po_pos = 0,
            pc_pos = 0
            for fi_pos in fis_pos:
                if pc_pos <= ind < fi_pos[3]:
                    inds[i] = po_pos
                    break
                elif fi_pos[3] <= ind < fi_pos[4]:
                    inds[i] = ind - fi_pos[3] + fi_pos[1]
                    break
                elif ind >= fis_pos[-1][4]:
                    assert lens[1] >= fis_pos[-1][4]
                    inds[i] = lens[0]
                    break
                po_pos = fi_pos[2]
                pc_pos = fi_pos[4]
        if len(inds) == 4:
            m_edit['start'] = [str(inds[0]), str(inds[1])]
            m_edit['end'] = [str(inds[2]), str(inds[3])]
            m_edit['suggestion'] = '建议“{}”与“{}”交换位置'.format(psg[inds[0]: inds[1]], psg[inds[2]: inds[3]])
        else:
            m_edit['start'] = inds[0]
            m_edit['end'] = inds[1]
            m_edit['suggestion'] = '“{}”顺序错误，建议改为“{}”'.format(psg[inds[0]: inds[1]], cor_psg[edit[1]: edit[2]])

        m_edits.append(m_edit)
    return m_edits


def get_stop_words(file):
    f = open(file, encoding='utf-8')
    stop_words = list()
    for stop_word in f.readlines():
        stop_words.append(stop_word[:-1])
    return stop_words


def sign_e2c(sent, tag):
    assert isinstance(sent, str)

    # punctuations of quotation, ellipsis and dash
    spe_cases = ['[\']', '["]', '\.{6,}', '\.{3,}', '\…{2,}', '\…{1,}']
    spe_cases_sub = [['‘', '’'], ['“', '”'], '…', '…', '…', '……']
    for org, sub in zip(spe_cases, spe_cases_sub):
        if isinstance(sub, list):
            cyc = itertools.cycle(sub)
            sub = lambda x: next(cyc)
        sent = re.sub(r'{}'.format(org), sub, sent)

    # basic punctuations
    E_pun = u',.;!?()<>'
    C_pun = u'，。；！？（）《》'
    table = {ord(f): ord(t) for f, t in zip(E_pun, C_pun)}
    sent = sent.translate(table)

    # white space
    sent = sent.replace('\n', '⤵')
    sent = ' '.join(sent.split())
    ws_pos = [m.start() for m in re.finditer(' ', sent)]
    sent = [char for char in sent]
    for ind in ws_pos:
        assert isinstance(ind, int)
        if (sent[ind-1] not in CHI_PUNCS) and (sent[ind+1] not in CHI_PUNCS):
            sent[ind] = '🈳'
    sent = ''.join(sent)

    # adding '\n' at the end of sent when needed
    end = 0
    if tag:
        if sent[-1] != '⤵':
            sent = sent + '⤵'
            end = 1
    return sent, end


def split_text_punc(text, puncs=None):
    if puncs is None:
        puncs = CHI_PUNCS
    assert isinstance(text, str)
    assert isinstance(puncs, list)
    pos = {}
    pure = []
    for i in range(len(text)):
        if text[i] in puncs:
            pos[str(i)] = text[i]
        else:
            pure.append(text[i])
    return pure, pos


def read_passage(file):
    with open(file) as f:
        lines = f.readlines()
        text = ''
        for i, line in enumerate(lines):
            line, end = sign_e2c(line, i == len(lines) - 1)
            text = text + line
    return text, end


if __name__ == '__main__':
    # HanLP = hanlp.load(hanlp.pretrained.mtl.CLOSE_TOK_POS_NER_SRL_DEP_SDP_CON_ELECTRA_SMALL_ZH)  # 世界最大中文语料库
    # text = '  我在家里……她在......单位;我  在\'听歌\'——她在..."看书".'
    # c_text = sign_e2c(text)
    # print('test')
    # src = '看呐，栗战书、李克强、总书记习近平，这是我是'
    # trg = '看呐，总书记习近平、李克强、这是栗战书，我是'
    #
    src = '由国家市场监督管理总局、浙江省人民政府杭州省共同举办。'
    trg = '由国家市场监督管理总局、杭州市人民政府浙江省共同举办。'

    test = sub_str_order_detection(src, trg)
    print('test')
