"""彝文识别模型训练入口说明。

此仓库不包含虚构的预训练彝文模型。请在积累并审核训练数据后，
依据所选PaddleOCR版本的官方识别训练配置接入自定义字符字典和CRNN/SVTR模型。
"""
from pathlib import Path
from dataset.annotation_export import export_labels

def train_model():
    labels = Path("data/annotations/labels.txt")
    export_labels(str(labels))
    if not labels.exists() or labels.stat().st_size == 0:
        raise RuntimeError("没有已审核训练样本，不能开始训练。")
    raise NotImplementedError(
        "训练配置需与安装的PaddleOCR版本匹配；当前仓库提供数据准备接口，未捏造训练模型。"
    )

if __name__ == "__main__":
    train_model()
