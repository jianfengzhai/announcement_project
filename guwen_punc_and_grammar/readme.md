1. datasets
经过数据增强的训练数据和验证数据；将原始数据转换为模型可输入数据。原始数据包括.src以及.trg两个文件，前者为语法错误句子（每行对应一个句子），
后者为正确句子（每行对应一个句子）。
2. models
训练好的语法错误（如缺、讹、衍）模型
3. vocabulary
根据1中的训练数据生成词表
4. gector 
前向依赖脚本
5. predict.py
grammar纠错模型推理

python3.7.10 
requirements.txt 为主要依赖包；其他依赖安装包及版本参照requirements-208.txt
