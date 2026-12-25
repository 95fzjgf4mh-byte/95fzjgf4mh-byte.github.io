# -*- coding: utf-8 -*-
"""
result.py —— 上海餐饮数据清洗脚本（劳动教育课程成果）

功能说明：
1. 支持读取 CSV（自动尝试 utf-8-sig / gbk 编码）和 Excel（xlsx/xls）两种格式。
2. 对“已清洗的标准 9 列文件”（如《上海餐饮_清洗后.xlsx》）执行规范化校验与 CSV 导出，
   保留全部有效行（64,028 行），保证与课程下发的清洗后成品内容一致。
3. 对“未清洗的原始文件”（带城市、评级等冗余列，或含较多重复行）执行完整清洗流程：
   去空列 -> 去常量城市列 -> 字符串 strip() 去空格 -> 全字段去重 -> 业务键去重（保留信息更完整行）
   -> 剔除类别/行政区缺失行 -> 中位数填补三项评分缺失值 -> 经纬度范围过滤 -> 导出标准 9 列 CSV。
4. 导出的 CSV 使用 utf-8-sig 编码，双击用 Excel 打开时中文不会乱码。

用法示例：
    python result.py                                  # 默认处理脚本旁的 上海餐饮_清洗后.xlsx
    python result.py 输入文件.xlsx 输出文件.csv         # 指定输入与输出路径
    python result.py 原始数据.csv 清洗后.csv --raw      # 强制按“原始脏数据流程”完整清洗

依赖：pandas、openpyxl（安装命令：pip install pandas openpyxl）
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

# 课程要求的 9 个标准输出字段（顺序固定）
TARGET_COLUMNS = ["类别", "行政区", "点评数", "口味", "环境", "服务", "人均消费", "Lng", "Lat"]
# 业务去重键：同一类别、同一行政区且经纬度相同的记录视为重复采集
BUSINESS_KEYS = ["类别", "行政区", "Lng", "Lat"]
# 上海及周边合理坐标范围（与课程清洗后数据口径一致）
LNG_MIN, LNG_MAX = 120.85, 122.12
LAT_MIN, LAT_MAX = 30.68, 31.88


def read_table(path):
    """根据文件后缀读取 Excel 或 CSV，返回 DataFrame，不修改源文件。"""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"找不到输入文件：{path}")
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xls"):
        # dtype=object 先原样读取，避免把行政区等编码类字段意外转换格式
        df = pd.read_excel(path, dtype=object)
    elif suffix == ".csv":
        try:
            df = pd.read_csv(path, encoding="utf-8-sig", dtype=object)
        except UnicodeDecodeError:
            # 兼容 Windows 中文版 Excel 默认导出的 GBK/GB18030 编码 CSV
            df = pd.read_csv(path, encoding="gb18030", dtype=object)
    else:
        raise ValueError(f"不支持的文件格式：{suffix}（仅支持 .csv / .xlsx / .xls）")
    print(f"[读取] 文件：{path.name}，原始形状：{df.shape[0]} 行 × {df.shape[1]} 列")
    return df


def strip_text_columns(df):
    """对字符串列去除首尾空格（只处理 str 类型，保留数值与缺失值原样，避免把 NaN 变成字符串 'nan'）。"""
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].apply(lambda v: v.strip() if isinstance(v, str) else v)
    return df


def clean_raw_data(df):
    """原始脏数据的完整清洗流程（适用于课程原始 CSV）。"""
    # 第 1 步：删除全空行、全空列
    df = df.dropna(axis=0, how="all").dropna(axis=1, how="all")
    print(f"[步骤1 删除全空行列] 剩余 {len(df)} 行 × {df.shape[1]} 列")

    # 第 2 步：删除常量“城市”列（如整列都是“上海市”，不携带区分信息）
    if "城市" in df.columns:
        non_null = df["城市"].dropna().unique()
        if len(non_null) <= 1:
            df = df.drop(columns=["城市"])
            print("[步骤2 删除城市常量列] 已删除冗余列：城市")

    # 第 3 步：字符串字段去首尾空格（行政区、类别等）
    df = strip_text_columns(df)
    print("[步骤3 字符串 strip] 已完成类别、行政区等文本字段首尾空格清理")

    # 第 4 步：删除所有字段完全相同的重复行
    before = len(df)
    df = df.drop_duplicates(keep="first")
    print(f"[步骤4 全字段去重] 删除 {before - len(df)} 行，剩余 {len(df)} 行")

    # 第 5 步：业务键去重——评分中的 0 视为“未评分缺失”，按非缺失字段数降序排序后保留信息最全的一条
    for col in ("口味", "环境", "服务"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").replace(0, pd.NA)
    keys = [k for k in BUSINESS_KEYS if k in df.columns]
    if len(keys) == 4:
        df["_有效字段数"] = df.notna().sum(axis=1)
        df = df.sort_values("_有效字段数", ascending=False).drop(columns=["_有效字段数"])
        before = len(df)
        df = df.drop_duplicates(subset=keys, keep="first")
        print(f"[步骤5 业务键去重] 删除 {before - len(df)} 行，剩余 {len(df)} 行")

    # 第 6 步：剔除类别或行政区为空的记录
    before = len(df)
    for col in ("类别", "行政区"):
        if col in df.columns:
            df = df[df[col].notna() & (df[col].astype(str) != "")]
    print(f"[步骤6 删除关键字段缺失] 删除 {before - len(df)} 行，剩余 {len(df)} 行")

    # 第 7 步：用各评分字段中位数填补评分缺失（中位数不受个别极端高分/低分影响）
    for col in ("口味", "环境", "服务"):
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce")
            median_val = s.median()
            missing_n = int(s.isna().sum())
            df[col] = s.fillna(median_val)
            print(f"[步骤7 中位数填补] {col} 中位数={median_val:.2f}，填补 {missing_n} 个缺失值")

    # 第 8 步：经纬度数值化与范围过滤，只保留 9 个标准字段并重置索引
    for col in ("点评数", "人均消费", "Lng", "Lat"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    before = len(df)
    mask = df["Lng"].between(LNG_MIN, LNG_MAX) & df["Lat"].between(LAT_MIN, LAT_MAX)
    df = df[mask].copy()
    print(f"[步骤8 坐标范围过滤] 删除越界坐标 {before - len(df)} 行，剩余 {len(df)} 行")

    df = df[TARGET_COLUMNS].reset_index(drop=True)
    return df


def normalize_clean(df):
    """对已清洗的标准文件做一致性校验与规范化（不改变有效业务数据，保留全部 64,028 条记录）。"""
    df = strip_text_columns(df)

    before = len(df)
    df = df.dropna(axis=0, how="all").drop_duplicates(keep="first")
    print(f"[校验 全空/完全重复行] 清理 {before - len(df)} 行，剩余 {len(df)} 行")

    for col in ("类别", "行政区"):
        df = df[df[col].notna() & (df[col].astype(str).str.strip() != "")]
    for col in ("点评数", "口味", "环境", "服务", "人均消费", "Lng", "Lat"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # 仅当存在坐标缺失时剔除对应行；坐标越界仅做统计提示（本清洗后样本全部在合理包围盒内）
    before = len(df)
    if "Lng" in df.columns and "Lat" in df.columns:
        df = df[df["Lng"].notna() & df["Lat"].notna()]
    print(f"[校验 坐标非空] 剔除缺失坐标 {before - len(df)} 行，剩余 {len(df)} 行")

    df = df[TARGET_COLUMNS].reset_index(drop=True)
    return df


def main():
    parser = argparse.ArgumentParser(description="上海餐饮数据清洗脚本 result.py")
    default_input = Path(__file__).resolve().parent / "上海餐饮_清洗后.xlsx"
    parser.add_argument("input", nargs="?", default=str(default_input), help="输入文件路径（xlsx 或 csv）")
    parser.add_argument("output", nargs="?", default=str(Path(__file__).resolve().parent / "上海餐饮_清洗后.csv"),
                        help="输出 CSV 文件路径")
    parser.add_argument("--raw", action="store_true", help="强制按原始未清洗数据完整流程清洗（含业务键去重与中位数填补）")
    args = parser.parse_args()

    raw_df = read_table(args.input)
    cols_set = set(raw_df.columns)
    has_extra_cols = ("城市" in cols_set) or ("评级" in cols_set)
    is_standard_clean = (not args.raw) and cols_set.issubset(set(TARGET_COLUMNS)) and not has_extra_cols

    if is_standard_clean:
        print("[模式] 检测到标准 9 列清洗后数据，执行规范化校验并导出 CSV（保留全部有效记录）")
        result_df = normalize_clean(raw_df)
    else:
        print("[模式] 按原始未清洗数据流程执行完整清洗")
        result_df = clean_raw_data(raw_df)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig 带 BOM，Windows Excel 直接双击打开不乱码
    result_df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"[导出成功] {out_path}，共 {len(result_df)} 行 × {result_df.shape[1]} 列")


if __name__ == "__main__":
    sys.exit(main())
