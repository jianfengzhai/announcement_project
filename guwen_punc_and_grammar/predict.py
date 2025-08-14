import copy
import os
import numpy as np
import torch

import Levenshtein

# from allennlp.data.dataset import Batch
# from allennlp.data.fields import TextField
# from allennlp.data.instance import Instance
# from allennlp.data.tokenizers import Token
from allennlp.data.vocabulary import Vocabulary
# from allennlp.nn import util

from gector.helpers import PAD, UNK, get_target_sent_by_edits, START_TOKEN, PUNCS, S_PUNCS

from gector.wordpiece_indexer import PretrainedBertIndexer
# from gector.zh_wiki import zh2Hans
from correct_util import get_token_indexer, load_model2device_idx, predict_batch

min_error_probability = 0.01

# zh2Hans = np.load('../pre_trained_model/guwen_roberta/zh2Hans.npy', allow_pickle=True).item()
zh2Hans = None


def get_indexer(weight_path, special_tokens_fix=0):
    bert_token_indexer = PretrainedBertIndexer(
        pretrained_model=weight_path,
        is_bert_tokenizer=True,
        do_lowercase=True,
        max_pieces_per_token=5,
        use_starting_offsets=True,
        truncate_long_sequences=True,
        special_tokens_fix=special_tokens_fix,
        is_test=True
    )
    return {'bert': bert_token_indexer}


def get_token_action(index, prob, sugg_token):
    """Get lost of suggested actions for token."""
    # cases when we don't need to do anything
    if prob < min_error_probability or sugg_token in [UNK, PAD, '$KEEP']:
        return None

    if sugg_token.startswith('$REPLACE_') or sugg_token.startswith('$TRANSFORM_') or sugg_token == '$DELETE':
        start_pos = index
        end_pos = index + 1
    elif sugg_token.startswith("$APPEND_") or sugg_token.startswith("$MERGE_"):
        start_pos = index + 1
        end_pos = index + 1

    if sugg_token == "$DELETE":
        sugg_token_clear = ""
    elif sugg_token.startswith('$TRANSFORM_') or sugg_token.startswith("$MERGE_"):
        sugg_token_clear = sugg_token[:]
    else:
        sugg_token_clear = sugg_token[sugg_token.index('_') + 1:]

    return start_pos - 1, end_pos - 1, sugg_token_clear, prob


def get_stop_style(sent):
    assert isinstance(sent, str)
    s_dict = dict(zip(S_PUNCS, ['/'] * len(S_PUNCS)))
    t_dict = dict(zip(PUNCS, [''] * len(PUNCS)))
    s_table = str.maketrans(s_dict)
    table = str.maketrans(t_dict)

    sent = sent.translate(s_table)
    sent = sent.translate(table)
    return sent


def error_detail(src, trg):
    edits = Levenshtein.opcodes(src, trg)
    mdf_details = []
    unc_details = []
    sk, ek, sig, modif = None, None, None, None
    for edit in edits:

        if edit[0] == 'insert':
            name = '缺'
            org_start, org_end, mod_start, mod_end = edit[1] - 1, edit[2], edit[3], edit[4]
            if edit[2] == 0:
                suggestion = '建议：句首添加“{}”'.format(trg[mod_start: mod_end])
            else:
                suggestion = '建议：“{}”之后添加“{}”'.format(src[org_start: org_end], trg[mod_start: mod_end])
        elif edit[0] == 'replace':
            name = '讹'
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
            name = '衍'
            org_start, org_end, mod_start, mod_end = edit[1], edit[2], None, None
            suggestion = '建议：删除“{}”'.format(src[org_start: org_end])

        else:
            assert edit[0] == 'equal'
            unc_details.append(edit)
            continue

        sig, sk, ek, modif = edit[0], edit[1], edit[2], edit[3]
        mdf_detail = {
            'start': org_start,
            'end': org_end - 1,
            'name': name,
            'suggestion': suggestion
        }
        mdf_details.append(mdf_detail)
    return mdf_details


def postprocess_batch(batch, all_probabilities, all_idxs, error_probs, vocab, max_len=256):
    all_results = []
    noop_index = vocab.get_token_index("$KEEP", "labels")
    for tokens, probabilities, idxs, error_prob in zip(batch,
                                                       all_probabilities,
                                                       all_idxs,
                                                       error_probs):
        length = min(len(tokens), max_len)
        edits = []

        # skip whole sentences if there no errors
        if max(idxs) == 0:
            all_results.append(tokens)
            continue

        # skip whole sentence if probability of correctness is not high
        if error_prob < min_error_probability:
            all_results.append(tokens)
            continue

        for i in range(length + 1):
            # because of START token
            if i == 0:
                token = START_TOKEN
            else:
                token = tokens[i - 1]
            # skip if there is no error
            if idxs[i] == noop_index:
                continue

            sugg_token = vocab.get_token_from_index(idxs[i], namespace='labels')
            action = get_token_action(i, probabilities[i], sugg_token)
            if not action:
                continue

            edits.append(action)
        all_results.append(get_target_sent_by_edits(tokens, edits))
    return all_results


def split_sentence_by_quote(line, quotes, max_seq_length_act):
    if len(quotes) <=0:
        return []
    merge_sentences = []
    first_quote = quotes[0]
    left_quotes = quotes[1:]
    split_lines = str(line).split(first_quote)

    line_pos = 0
    merge_sentence = ""
    cur_length = 0
    for split_line in split_lines:
        short_sentence = (split_line + first_quote)\
            if (line_pos + len(split_line) < len(line) and line[line_pos + len(split_line)] == first_quote) else split_line
        line_pos += len(short_sentence)

        if len(short_sentence) <= 0:
           continue

        if len(short_sentence) > max_seq_length_act:
            if len(merge_sentence) > 0:
                merge_sentences.append(merge_sentence)
            merge_sentence = ''
            cur_length = 0
            if len(left_quotes) <= 0:
                left_short_sentence = short_sentence
                while len(left_short_sentence) > 0:
                    select_length = min(len(left_short_sentence), max_seq_length_act)
                    merge_sentences.append(left_short_sentence[0:select_length])
                    left_short_sentence = left_short_sentence[select_length:]
            else:
                merge_sentences.extend(split_sentence_by_quote(short_sentence, left_quotes, max_seq_length_act))

        elif len(short_sentence) == max_seq_length_act:
            if len(merge_sentence) > 0:
                merge_sentences.append(merge_sentence)
            merge_sentence = ''
            cur_length = 0
            merge_sentences.append(short_sentence)
        else:
            cur_length += len(short_sentence)
            if cur_length < max_seq_length_act:
                merge_sentence += short_sentence
            else:
                if len(merge_sentence) > 0:
                    merge_sentences.append(merge_sentence)
                merge_sentence = short_sentence
                cur_length = len(short_sentence)

    if len(merge_sentence) > 0:
        merge_sentences.append(merge_sentence)

    return merge_sentences


def get_correct_result(text):
    predictions = copy.deepcopy(text)
    sents = split_sentence_by_quote(predictions, ['。', '？', '！', '；', '，', '、'], MAX_SEQ_LENGTH_CORRECT_ACT)

    predictions = ""
    batch_data = []
    for sent in sents:
        batch_data.append([char for char in sent])
        if len(batch_data) == BATCH_SIZE_CORRECT:
            preds = predict_batch(model_correct, batch_data, bert_token_indexer_correct, vocab_correct,
                                  MAX_SEQ_LENGTH_CORRECT_ACT,
                                  cuda_device_correct)
            pred_str = ''.join([''.join(pred) for pred in preds])
            predictions += pred_str
            batch_data = []
    if batch_data:
        preds = predict_batch(model_correct, batch_data, bert_token_indexer_correct, vocab_correct, MAX_SEQ_LENGTH_CORRECT_ACT,
                              cuda_device_correct)
        pred_str = ''.join([''.join(pred) for pred in preds])
        predictions += pred_str
    mdf_details = error_detail(text, predictions)
    return mdf_details, predictions

def batch_result(data, model, iterations, batch_size, pre_path, vocab, max_len):

    for _ in range(iterations):
        predictions = []
        batch = []
        for sent in data:
            batch.append([char for char in sent])
            if len(batch) == batch_size:
                pred = predict_batch(model, batch, pre_path, vocab, max_len,cuda_device_correct)
                predictions.extend(pred)
                batch = []
        if batch:
            pred = predict_batch(model, batch, pre_path, vocab, max_len,cuda_device_correct)
            predictions.extend(pred)
        data = predictions.copy()

    return predictions
def predict(test_data, task, pre_path, voc_path, model, max_len=256, iterations=1, batch_size=1):
    model = torch.load(model, map_location= torch.device("cuda:1"))
    voc_path = os.path.join(voc_path, task)
    vocab = Vocabulary.from_files(voc_path)

    if task == 'puncs':
        labels = vocab._token_to_index['labels'].keys()
        puncs = [l[-1] for l in labels if 'APPEND' in l]
        data = test_data
        results = ''
        len_sep = max_len + 4
        while data:
            len_pdata = min(len_sep, len(data))
            d_pred = data[: len_pdata]
            d_left = data[len_pdata:] if len(data) > len(d_pred) else ''

            prediction = batch_result(data=[d_pred],
                                      model=model,
                                      iterations=iterations,
                                      batch_size=batch_size,
                                      pre_path=pre_path,
                                      vocab=vocab,
                                      max_len=max_len,
                                      )
            pred = ''.join([''.join(p) for p in prediction])
            ind = max([pred.rfind(p) for p in puncs])
            assert ind > 0
            result = pred[: ind + 1]
            data = pred[ind + 1:] if len(result) < len(pred) else ''
            results += result
            data += d_left

        result = {}
        result['标点'] = results
        result['句读'] = get_stop_style(results)

    else:
        assert task == 'grammar'
        data = test_data.copy()
        results = batch_result(data=data,
                               model=model,
                               iterations=iterations,
                               batch_size=batch_size,
                               pre_path=pre_path,
                               vocab=vocab,
                               max_len=max_len,
                               )

        org_data = ''.join(test_data)
        mod_data = ''.join([''.join(r) for r in results])
        result = {
            'mod_sent': mod_data,
            'org_detail': error_detail(org_data, mod_data)
        }

    return result


if __name__ == '__main__':
    # config for punct & correction
    BATCH_SIZE_CORRECT = 16  # common property

    # 调用显卡编号，-1为cpu
    cuda_device_correct = 1 if torch.cuda.is_available() else -1
    os.environ["CUDA_VISIBLE_DEVICES"] = str(cuda_device_correct)

    project_path = os.path.dirname(os.path.abspath(__file__))

    MAX_SEQ_LENGTH_CORRECT = 512
    MAX_SEQ_LENGTH_CORRECT_ACT = MAX_SEQ_LENGTH_CORRECT - 1

    pretrain_path_correct = os.path.join(project_path, "pre_trained_model/pytorch_electra")
    model_correct_path = os.path.join(project_path, "models/grammar_model_addime_17.bin") #grammar_model_40.bin")
    voc_path_correct = os.path.join(project_path, "vocabulary/grammar")
    vocab_correct = Vocabulary.from_files(voc_path_correct)

    bert_token_indexer_correct = get_token_indexer(pretrain_path_correct)
    model_correct = load_model2device_idx(model_correct_path, cuda_device_correct)


    ## puncs test texts

    sents = [
        '保健人出具的上市保荐书', #'保荐人出具的上市保荐书',
        # 近年来，受我国产业转型和经济增速放缓的影响，同时受国内产能过剩、需求疲软等因素影响，固定资产投资增速回落。
        '近年来，受我国产业转型和经济增速放缓的影像，同时受国内产能过剩、需求疲软等因素影响，固定资产投资增速回落。',
        # 因此，通过对发行人生产基地主要厂房中核心生产设备的核心设备理论工时进行统计比较，能够较为客观地反应公司的产能增长情况。
        '因此，通过对发行人生产基地主要厂房中核心生产设备的核心设备理论公式进行统计比较，能够较为客观地反映公司的产能增长情况。',
        # 股东要求大会发言，请于参会登记时一并提交与本次会议有关的相关问题,本公司将于本次会议中就股东普遍关注的问题进行回答。
        '股东要求大会发言，请与参会登记时一并提交与本次会议有关的相关问题,本公司将于本次会议中就股东普遍关注的问题进行回答。',
        # 审议关于与上海复星高科技集团财务有限公司续签金融服务协议的议案
        '审议关于与上海复兴高科技集团财务有限公司续签金融服务协议的一案',
        # 本计划的目的和基本原则
        '本计划的墓地和基本原则',
        # 本计划须经本公司股东大会批准后方可实施
        '本计划需经本公司股东大会批准后方可试试',
        # 为进一步完善法人治理结构，促进本集团建立、健全激励约束机制
        '为进一步完善法人智力结构，促进本集团建立、健全激励约数机制',
        # 保荐机构对本次证券发行上市的保荐结论
        '保荐机构对本次证券发行上市的宝剑结论',
        # 关于上海君实生物医药科技股份有限公司
        '关于上海均是生物医药科技股份有限公司',

        # #
        # "任命王敏先生为公司信息披露负责人，任职期限至本届董事会期满，自2022年7月26起生效。上述任命人员持有公司股份0股，占公司股本的0%，不是失信联合惩戒对象。",
        # "由于编制人员疏忽，致使任命职位信息填写有误，现予以更正。更正前任命职位为“信息披露负责人”，更正后任命职位为“董事会秘书”。由此给投资者带来的不变，敬请谅解。",
        # "由于编制人员疏忽，致使认命职位信息填写有误，现给以更正。更正前任命职位为“信息披露负责人”，更正后任命职位为“董事会秘书”。由此给投资者带来的不便，敬请谅解。"
    ]

    iterations = 3
    for sent in sents:
        for _ in range(iterations):
            mdf_details, result = get_correct_result(sent)

            # test = predict([sent], 'grammar', bert_token_indexer_correct, 'vocabulary/',
            #                'models/grammar_model_40.bin',
            #                max_len=512, iterations=1, batch_size=1)['mod_sent']
            print(mdf_details, result)
            sent = result
        # print(test)


