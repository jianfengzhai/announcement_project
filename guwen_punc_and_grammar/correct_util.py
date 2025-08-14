import sys
from pathlib import Path

import Levenshtein
import torch
from allennlp.data.dataset import Batch
from allennlp.data.fields import TextField
from allennlp.data.instance import Instance
from allennlp.data.tokenizers import Token
# from allennlp.data.vocabulary import Vocabulary
from allennlp.nn import util


FILE = Path(__file__).resolve()
ROOT = FILE.parents[0]  # root directory
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))  # add ROOT to PATH

from gector.helpers import START_TOKEN, UNK, PAD, get_target_sent_by_edits, S_PUNCS, PUNCS
# from gector.zh_wiki import zh2Hans
from gector.wordpiece_indexer import PretrainedBertIndexer

min_error_probability = 0.01
zh2Hans = None

def load_model2device_idx(model_path, cuda_device):
    if cuda_device < 0:
        device = torch.device("cpu")
    else:
        device = torch.device("cuda:" + str(cuda_device))  # cuda:6
    model = torch.load(model_path, map_location=device)
    model.eval()
    return model


def get_token_indexer(model_root):
    return get_indexer(model_root)


def load_model_punct_correct(model_punct_path, model_correct_path, cuda_device, model_ner_root):
    model_punct = load_model2device_idx(model_punct_path, cuda_device)
    model_correct = load_model2device_idx(model_correct_path, cuda_device)
    bert_token_indexer = get_token_indexer(model_ner_root)
    return model_punct, model_correct, bert_token_indexer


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


def split_sentence_by_length(text, max_len):
    sents = []
    while len(text) >= max_len:
        sents.append(text[ : max_len])
        text = text[max_len :]
    if text:
        sents.append(text)
    return sents


def preprocess_batch(token_batch, indexer, vocab, max_len=256):
    # indexer = get_indexer(pre_path)
    vocs = list(indexer['bert'].vocab.keys())
    seq_lens = [len(sequence) for sequence in token_batch if sequence]
    if not seq_lens:
        return []
    max_len = min(max(seq_lens), max_len)
    batch = []
    for sequence in token_batch:
        tokens_o = sequence[:max_len]
        if not zh2Hans:
            tokens = tokens_o.copy()
        else:
            tokens = [tok if tok in vocs or tok not in zh2Hans.keys() else zh2Hans[tok] for tok in tokens_o]
        tokens = [Token(token) for token in ['$START'] + tokens]
        batch.append(Instance({'tokens': TextField(tokens, indexer)}))
    batch = Batch(batch)
    batch.index_instances(vocab)
    return batch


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


def predict_batch(model, batch_data, bert_token_indexer, vocab, max_len, cuda_device):
    batch = preprocess_batch(batch_data, bert_token_indexer, vocab, max_len)
    batch = util.move_to_device(batch.as_tensor_dict(), cuda_device)
    with torch.no_grad():
        prediction = model.forward(**batch)
    max_vals = torch.max(prediction['class_probabilities_labels'], dim=-1)
    probs = max_vals[0].tolist()
    idx = max_vals[1].tolist()

    results = postprocess_batch(batch_data, probs, idx, prediction['max_error_probability'], vocab, max_len)
    return results


def get_stop_style(sent):
    # assert isinstance(sent, str)
    s_dict = dict(zip(S_PUNCS, ['|']*len(S_PUNCS)))
    t_dict = dict(zip(PUNCS, ['']*len(PUNCS)))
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
            # if edit[2] == 0:
            #     suggestion = '建议：句首添加“{}”'.format(trg[mod_start: mod_end])
            # else:
            #     suggestion = '建议：“{}”之后添加“{}”'.format(src[org_start: org_end], trg[mod_start: mod_end])
            suggestion = trg[mod_start: mod_end]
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
            # suggestion = '建议：“{}”替换为“{}”'.format(src[org_start: org_end], trg[mod_start: mod_end])
            suggestion = trg[mod_start: mod_end]
        elif edit[0] == "delete":
            name = '衍'
            org_start, org_end, mod_start, mod_end = edit[1], edit[2], None, None
            # suggestion = '建议：删除“{}”'.format(src[org_start: org_end])
            suggestion = ""

        else:
            assert edit[0] == 'equal'
            unc_details.append(edit)
            continue

        sig, sk, ek, modif = edit[0], edit[1], edit[2], edit[3]
        mdf_detail = {
            'start': org_start,
            'end': org_end-1,
            'name': name,
            'suggestion': suggestion
        }
        mdf_details.append(mdf_detail)
    return mdf_details


def punct_detail(src, trg):
    edits = Levenshtein.opcodes(src, trg)
    mdf_details = []
    unc_details = []
    sk, ek, sig, modif = None, None, None, None
    for edit in edits:

        if edit[0] == 'insert':
            label = '缺'
            org_start, org_end, mod_start, mod_end = edit[1] - 1, edit[2], edit[3], edit[4]
            if edit[2] == 0:
                suggestion = '建议：句首添加“{}”'.format(trg[mod_start: mod_end])
            else:
                suggestion = '建议：“{}”之后添加“{}”'.format(src[org_start: org_end], trg[mod_start: mod_end])
        elif edit[0] == 'replace':
            label = '讹'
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
            label = '衍'
            org_start, org_end, mod_start, mod_end = edit[1], edit[2], None, None
            suggestion = '建议：删除“{}”'.format(src[org_start: org_end])

        else:
            assert edit[0] == 'equal'
            unc_details.append(edit)
            continue

        sig, sk, ek, modif = edit[0], edit[1], edit[2], edit[3]
        mdf_detail = {
            'start': edit[1],
            'end': edit[2],
            'label': trg[edit[3]:edit[4]],
            # 'label': src[edit[1]:edit[2]],
        }
        mdf_details.append(mdf_detail)
    return mdf_details


if __name__=="__main__":
    txt = "专名书名 南腔北调集"
    lines = txt.split(' ')
    results = []
    for line in lines:
        sents = split_sentence_by_length(line, 3)
        print(sents)
        results.append(sents)
    print(results)
    print("ok")
