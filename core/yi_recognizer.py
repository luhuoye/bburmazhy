"""彝文识别器接口。未训练模型时不输出伪造识别结果。"""
class YiRecognizer:
    def __init__(self, model_path=None, dictionary_path="dicts/yi_dict.txt"):
        self.model_path = model_path
        self.dictionary_path = dictionary_path
        self.ready = bool(model_path)

    def recognize_yi(self, image):
        if not self.ready:
            return {"text": "", "score": 0.0, "candidates": [],
                    "status": "model_not_configured"}
        raise NotImplementedError(
            "请接入经过凉山彝文数据训练的识别模型；模型接口不能用通用中文模型替代。"
        )
