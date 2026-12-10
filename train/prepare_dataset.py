"""准备审核样本训练清单。"""
from dataset.annotation_export import export_labels
if __name__ == "__main__":
    count = export_labels()
    print(f"样本记录数：{count}；仅已审核样本写入标签文件。")
