# -*- coding: utf-8 -*-
r"""《南齐书》底本解析器
底本：南齐书_底本_补卷26.txt（殆知阁点校本白文 + 卷二十六补录）

结构（59 卷）：
  卷首目录   L0..L61「卷一 本纪第一」共 59 行（无篇名）
  正文篇名行 本纪第一 高帝上 / 志第一 礼上 / 列传第一 皇后
              （部类＋序数＋空格＋篇名；卷二十六「列传第七」无篇名，由补录定）
  正文段     2 个全角空格缩进，含句读标点

卷次：本纪 1–8 / 志 9–19 / 列传 20–59（部类内序数 + 偏移）。
"""
import re
import json
import os

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)

SRC = "南齐书_底本_补卷26.txt"

RE_HEAD = re.compile(r"^(本纪|志|列传)第([一二三四五六七八九十百]+)[\s\u3000]*(.*?)\s*$")
RE_TOC = re.compile(r"^(卷[一二三四五六七八九十百]+)\s+(本纪|志|列传)第([一二三四五六七八九十百]+)\s*$")

CN = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
      "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
D = "零一二三四五六七八九"


def cn2int(s):
    total, num = 0, 0
    for ch in s:
        if ch in CN:
            num = CN[ch]
        elif ch == "十":
            total += (num if num else 1) * 10
            num = 0
        elif ch == "百":
            total += (num if num else 1) * 100
            num = 0
    return total + num


def cn_str(n):
    if n < 10:
        return D[n]
    if n < 20:
        return "十" + (D[n % 10] if n % 10 else "")
    if n < 100:
        return D[n // 10] + "十" + (D[n % 10] if n % 10 else "")
    r = n % 100
    return "一百" + (("零" + D[r]) if r < 10 and r else
                     (D[r // 10] + "十" + (D[r % 10] if r % 10 else "") if r else ""))


# 卷二十六篇名（补录内容：王敬则、陈显达二传）
HEAD_FIX = {26: "王敬则  陈显达"}


def parse():
    lines = open(SRC, encoding="utf-8-sig").read().splitlines()

    # ① 卷首目录（59 行）
    toc = []
    for l in lines[:70]:
        m = RE_TOC.match(l.strip())
        if m:
            toc.append((m.group(1), m.group(2), m.group(3)))
    assert len(toc) == 59, "目录行数 %d ≠ 59" % len(toc)

    # ② 正文篇名行（跳过目录区）
    marks = []
    for i, l in enumerate(lines):
        if i <= 62:
            continue
        m = RE_HEAD.match(l.strip())
        if m:
            marks.append((i, m.group(1), m.group(2), m.group(3).strip(), l.strip()))
    assert len(marks) == 59, "正文篇名行数 %d ≠ 59" % len(marks)

    # ③ 逐卷切分
    OFF = {"本纪": 0, "志": 8, "列传": 19}
    vols = []
    for k, (li, bu, ordn, head, raw) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        paras = [l.strip() for l in lines[li + 1:end] if l.strip()]
        no = OFF[bu] + cn2int(ordn)
        if no in HEAD_FIX:
            head = HEAD_FIX[no]
        juanstr, tbu, tord = toc[no - 1]
        assert tbu == bu and cn2int(tord) == cn2int(ordn), (no, bu, ordn, toc[no - 1])
        short = re.split(r"[\u3000（）○，、]", head, 1)[0].strip()
        if len(short) > 7:
            short = short[:7]
        vols.append({
            "no": no,
            "bu": bu,
            "ord": ordn,
            "title": bu + "第" + ordn,
            "head": head,
            "short": short,
            "juanstr": juanstr,
            "paras": paras,
        })
    vols.sort(key=lambda v: v["no"])
    return vols


if __name__ == "__main__":
    vols = parse()
    from collections import Counter
    print("卷数", len(vols), "| 部类", dict(Counter(v["bu"] for v in vols)))
    nos = [v["no"] for v in vols]
    print("卷次范围", min(nos), "-", max(nos), "| 连续", nos == list(range(1, 60)))
    bad = [v for v in vols if not v["head"] or not v["paras"]]
    print("篇题或正文为空", len(bad), [(v["no"], v["head"][:20]) for v in bad[:5]])
    han = sum(len(re.findall(r"[\u4e00-\u9fff]", "".join(v["paras"]))) for v in vols)
    print("正文汉字", han)
    print("卷26 篇名", [v["head"] for v in vols if v["no"] == 26],
          "字数", [len(re.findall(r"[\u4e00-\u9fff]", "".join(v["paras"]))) for v in vols if v["no"] == 26])
    L = sorted([(len(v["head"]), v["no"], v["head"][:30]) for v in vols], reverse=True)
    print("最长篇题 top5", L[:5])
    json.dump(vols, open("vols.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("已写 vols.json")
