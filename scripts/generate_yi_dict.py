"""生成凉山彝文主体字符表和部首辅助表。"""
import argparse
from pathlib import Path
from core.characters import write_dictionary

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="dicts/yi_dict.txt")
    parser.add_argument("--include-radicals", action="store_true")
    args = parser.parse_args()
    count = write_dictionary(args.output, args.include_radicals)
    print(f"已生成 {count} 个字符：{args.output}")

if __name__ == "__main__":
    main()
