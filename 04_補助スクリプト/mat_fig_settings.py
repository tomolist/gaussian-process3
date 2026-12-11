# -*- coding: utf-8 -*-
"""学習用ノートのセル14（3data による予測検証のパリティ図）・セル16（せん断速度 ― 粘度の学習結果グラフ）の図の設定のうち、
ユーザーが勾配法版のノート（共通・PP_・MIXPP_・GPPS_）で手で直した値の表と、それを生成したノートのセルに入れる関数（2026-12-11）。

使うスクリプト（どちらも、生成スクリプト〔build_mat_shift_nb.py・mat_nb_cells.py〕の素の出力のセルに、この表の値を入れる）：
  - build_mat_shift_mcmc_nb.py   … MCMC 版の 5 つのノート
  - build_mat_shift_nb_commented.py の「学習」 … 勾配法版の解説付きのノート
ユーザーの勾配法版のノート 4 つ（共通・PP_・MIXPP_・GPPS_）は、ユーザーが手で直したものなので、この表では作らない（表は、その手の直しを写したもの）。

ユーザーがその後も勾配法版のセル14・16 の設定を直したときは、ここの表を直して、上の 2 つのスクリプトで、MCMC 版と解説付きを作り直す（2026-12-11 のユーザー依頼）。
  手順：1) 勾配法版の共通のノートと、生成スクリプトの素の出力を、セルごとに比べて、直した設定を探す（_tmp/diff_grad_user_1211/diff_cells.py）
        2) 表（FIG_VALID・FIG_FLOW）を直す  3) 解説ファイル（mat_shift_nb_解説/code18.txt・code20.txt の、直した設定の行の説明と @sha1。MCMC 版の解説付きは、
           セル14・16 の中身が同じなので、この 2 つを @sha1 で探して使う）を直す  4) MCMC 版（5 つ。古いものは git rm）と、勾配法版の解説付きを作り直す
        5) check_mat_fig_settings.py で、すべてのノートが表と合っていることを確かめる
各行は (設定の名前, 生成スクリプトの既定の値, 新しい値)。値は、ノートの設定の行に書いてある形の文字列（コメントを除く）。
生成スクリプトの既定の値が表の「既定の値」と違えば、作るときに止まる（元のセルが変わったので、表を見直す）。
"""
import sys

HEAD_VALID = "# セル14：3data による予測検証"
HEAD_FLOW = "# セル16：せん断速度 ― 粘度の学習結果グラフ"

FIG_VALID = [                          # セル14：3data による予測検証（パリティ図）
    ("VALID_FIGSIZE", "(9.5, 9)", "(5, 5)"),
    ("VALID_MARKER", "6", "10"),
    ("VALID_POINT_EDGE", "1.5", "0.3"),
    ("VALID_ERR_COLOR", '"0.3"', '"0.5"'),
    ("VALID_DIAG_LINE", "1.0", "2.0"),
]
FIG_FLOW = [                           # セル16：せん断速度 ― 粘度の学習結果グラフ
    ("FLOW_FIGSIZE", "(12, 10)", "(6, 5)"),
    ("FLOW_FONT", '{"axis": 24, "legend": 24, "title": 24, "tick": 28}', '{"axis": 15, "legend": 10, "title": 10, "tick": 10}'),
    ("FLOW_MARKER", "300", "100"),
    ("FLOW_MARKER_SHOT", "70", "110"),
    ("FLOW_LINE", "2.0", "2.5"),
    ("FLOW_POINT_COLOR", "True", "False"),
    ("FLOW_POINT_EDGE", "None", "0.3"),
    ("FLOW_POINT_FILL", '"white"', '"0.9"'),
    ("FLOW_EXT_XLIM", "(1.0, 1.0e5)", "(1.0e2, 1.0e5)"),
    ("FLOW_EXT_YLIM", "(0.5, 3000.0)", "(0.5, 1000.0)"),
]


def _to_lines(s):
    lines = s.strip("\n").split("\n")
    return [l + "\n" for l in lines[:-1]] + [lines[-1]]


def set_values(text, table, what):
    """設定の行「NAME = 値   # コメント」の値だけを、table のとおりに置き換えた文字列を返す（コメントの位置は保つ）。
    今の値が table の既定の値と違う行、行が 1 つに決まらない行があれば、止まる（値の中に # を含む設定は、この関数では扱えない）"""
    lines = text.split("\n")
    for name, old, new in table:
        hit = [i for i, l in enumerate(lines) if l.startswith(name + " = ")]
        if len(hit) != 1:
            sys.exit(f"設定の行「{name}」が {len(hit)} 行（{what}）。1 行のはず")
        body = lines[hit[0]][len(name) + 3:]
        k = body.find("#")
        cur = (body[:k] if k >= 0 else body).strip()
        if cur != old:
            sys.exit(f"設定「{name}」の今の値が {cur}（表の既定の値は {old}。{what}）。生成スクリプトの既定が変わったので、mat_fig_settings.py の FIG_VALID・FIG_FLOW を見直す")
        if k >= 0:
            width = k                                              # 元の「値＋空白」の幅（コメントの位置をそろえる）
            val = new.ljust(width) if len(new) < width else new + " "
            lines[hit[0]] = name + " = " + val + body[k:]
        else:
            lines[hit[0]] = name + " = " + new
    return "\n".join(lines)


def apply_fig_settings(cells):
    """ノート（json の cells のリスト）のセル14・16 に、表の値を入れる（その場で書き換える）。セルが 1 つに決まらなければ止まる"""
    for head, table, what in ((HEAD_VALID, FIG_VALID, "セル14"), (HEAD_FLOW, FIG_FLOW, "セル16")):
        hit = [c for c in cells if c["cell_type"] == "code" and "".join(c["source"]).startswith(head)]
        if len(hit) != 1:
            sys.exit(f"セル「{head}」が {len(hit)} 個（1 個のはず）")
        c = hit[0]
        c["source"] = _to_lines(set_values("".join(c["source"]), table, what))
