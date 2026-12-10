"""模型评估工具：输入预测与真值文本，计算字符准确率。"""
def character_accuracy(predictions, ground_truths):
    if len(predictions) != len(ground_truths):
        raise ValueError("预测和真值数量不一致")
    total = correct = 0
    for pred, truth in zip(predictions, ground_truths):
        total += len(truth)
        correct += sum(a == b for a, b in zip(pred, truth))
    return correct / total if total else 0.0
